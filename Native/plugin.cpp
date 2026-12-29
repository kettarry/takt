#include "daily_channel.hpp"
#include "nvml.hpp"
#include "cpu.hpp"
#include "registry.hpp"
#include "disks.hpp"
#include "processes.hpp"
#include "page.hpp"
#include <array>
#include <new>

#ifdef TAKT_TEST_SLOW
static HANDLE entered{}, releaseSample{};
static LONG gpuCalls{},gadgetCalls{};
static LONG pageCalls{};
extern "C" __declspec(dllexport) LONG __cdecl TestPageCalls() noexcept {
    return InterlockedCompareExchange(&pageCalls,0,0);
}
static LONG processCalls{};
extern "C" __declspec(dllexport) LONG __cdecl TestProcessCalls() noexcept {
    return InterlockedCompareExchange(&processCalls,0,0);
}
static LONG diskCalls{};
extern "C" __declspec(dllexport) LONG __cdecl TestDiskCalls() noexcept {
    return InterlockedCompareExchange(&diskCalls,0,0);
}
extern "C" __declspec(dllexport) LONG __cdecl TestGpuCalls() noexcept {
    return InterlockedCompareExchange(&gpuCalls,0,0);
}
extern "C" __declspec(dllexport) void __cdecl TestBarrier(HANDLE begin,HANDLE end) noexcept {
    entered=begin;
    releaseSample=end;
}
#endif

namespace {
namespace disk=takt::disk;
namespace page=takt::page;
// Protected by pages.lock, including cooldown across quick resubscriptions.
constinit page::Frame published{};
ULONGLONG nextPage{};
struct DiskArgs {
    int letter=-1;
    disk::Field field=disk::Invalid;
    bool operator==(const DiskArgs&)const=default;
};
// Only accessed under disks.lock. A topology change invalidates in-flight queries.
constinit disk::Frame volumes{};
unsigned refs[26]{};
disk::Mask mask{};
// No dynamic globals or DllMain cleanup. Serialized callbacks per measure.
using Snapshot = std::array<wchar_t, 8192>;
struct Channel {
SRWLOCK lock = SRWLOCK_INIT;
CONDITION_VARIABLE changed = CONDITION_VARIABLE_INIT;
Snapshot latest{};
takt::Channel chip{};
ULONGLONG chipTick{};
takt::vsb::Cache sensors{};
unsigned users{};
ULONGLONG generation{};
bool running{};
LPTHREAD_START_ROUTINE entry;
explicit constexpr Channel(LPTHREAD_START_ROUTINE fn):entry(fn) {}

// Enter and leave with lock held. Driver startup, sampling and shutdown
// run unlocked. A quick unsubscribe/resubscribe invalidates in-flight work.
template<class Source> void session(ULONGLONG epoch) noexcept {
    ReleaseSRWLockExclusive(&lock);
#ifdef TAKT_TEST_SLOW
    struct SlowSource {
        std::string sample() const noexcept {
            if constexpr(std::is_same_v<Source,takt::Nvml>) InterlockedIncrement(&gpuCalls);
            if constexpr(std::is_same_v<Source,takt::vsb::Gadget>) InterlockedIncrement(&gadgetCalls);
            if constexpr(std::is_same_v<Source,page::Poll>) InterlockedIncrement(&pageCalls);
            if constexpr(std::is_same_v<Source,takt::proc::Poll>) InterlockedIncrement(&processCalls);
            if constexpr(std::is_same_v<Source,disk::Poll>) InterlockedIncrement(&diskCalls);
            SetEvent(entered);
            WaitForSingleObject(releaseSample,5000);
            return {};
        }
    } source;
#else
    Source source;
#endif
    AcquireSRWLockExclusive(&lock);
    while (users && generation==epoch) {
        constexpr bool paging=std::is_same_v<Source,page::Poll>;
        if constexpr(paging){
            auto now=GetTickCount64();
            if(now<nextPage){
                SleepConditionVariableSRW(&changed,&lock,static_cast<DWORD>(nextPage-now),0);
                continue;
            }
        }
        constexpr bool gadgetSource=std::is_same_v<Source,takt::vsb::Gadget>;
        auto started=GetTickCount64();
        auto due=started+(gadgetSource?takt::vsb::period:1000);
        takt::Channel temperature{};
        [[maybe_unused]] disk::Mask requested{};
        if constexpr(std::is_same_v<Source,disk::Poll>) requested=mask;
        ReleaseSRWLockExclusive(&lock);
        Snapshot next{};
        takt::vsb::Cache reading{};
        disk::Frame frame{};
        page::Frame pf{};
#ifndef TAKT_TEST_SLOW
        if constexpr(paging) pf=source.sample();
        else if constexpr(gadgetSource) reading=source.sample();
        else if constexpr(std::is_same_v<Source,disk::Poll>) frame=source.sample(requested);
        else
#endif
        {
            auto s=[&]{
#ifndef TAKT_TEST_SLOW
                if constexpr(std::is_same_v<Source,takt::Nvml>)return source.sample(&temperature);
                else
#endif
                return source.sample();
            }();
#ifdef TAKT_TEST_SLOW
            if constexpr(paging)pf={2,1,2,GetTickCount64()};
#endif
            if (s.size()<next.size()) std::copy(s.begin(),s.end(),next.begin());
        }
        AcquireSRWLockExclusive(&lock);
        if constexpr(paging) due=nextPage=GetTickCount64()+page::period;
        if (generation!=epoch) break;
        if constexpr(std::is_same_v<Source,takt::Nvml>){chip=temperature;chipTick=started;}
        if constexpr(paging) published=pf;
        if constexpr(std::is_same_v<Source,disk::Poll>)volumes=frame;
        latest=next;
        sensors=reading;
        while (generation==epoch) {
            auto now=GetTickCount64();
            if (now>=due) break;
            SleepConditionVariableSRW(&changed,&lock,static_cast<DWORD>(due-now),0);
        }
    }
    ReleaseSRWLockExclusive(&lock);
} // shutdown completes before the same worker can reopen NVML

template<class Source> void work() noexcept {
    AcquireSRWLockExclusive(&lock);
    while (users) {
        session<Source>(generation);
        AcquireSRWLockExclusive(&lock);
    }
    running=false;
    ReleaseSRWLockExclusive(&lock);
}

bool start() noexcept {
    HMODULE self{};
    if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,
                            reinterpret_cast<LPCWSTR>(&lock),&self)) return false;
    HANDLE thread=CreateThread(nullptr,0,entry,self,0,nullptr);
    if (!thread) { FreeLibrary(self); return false; }
    CloseHandle(thread);
    return true;
}
};
DWORD WINAPI gpuThread(void* module) noexcept;
DWORD WINAPI cpuThread(void* module) noexcept;
DWORD WINAPI gadgetThread(void* module) noexcept;
DWORD WINAPI diskThread(void* module) noexcept;
constinit Channel disks(diskThread);
DWORD WINAPI processThread(void*) noexcept;
constinit Channel processes(processThread);
DWORD WINAPI pageThread(void*) noexcept;
constinit Channel pages(pageThread);
DWORD WINAPI pageThread(void* module) noexcept {
    pages.work<page::Poll>();
    FreeLibraryAndExitThread(static_cast<HMODULE>(module),0);
}
DWORD WINAPI processThread(void* module) noexcept {
    processes.work<takt::proc::Poll>();
    FreeLibraryAndExitThread(static_cast<HMODULE>(module),0);
}
DWORD WINAPI diskThread(void* module) noexcept {
    disks.work<disk::Poll>();
    FreeLibraryAndExitThread(static_cast<HMODULE>(module),0);
}
constinit Channel gpu(gpuThread),cpu(cpuThread),gadget(gadgetThread);
DWORD WINAPI gadgetThread(void* module) noexcept {
    gadget.work<takt::vsb::Gadget>();
    FreeLibraryAndExitThread(static_cast<HMODULE>(module),0);
}
DWORD WINAPI gpuThread(void* module) noexcept {
    gpu.work<takt::Nvml>();
    FreeLibraryAndExitThread(static_cast<HMODULE>(module),0);
}
DWORD WINAPI cpuThread(void* module) noexcept {
    cpu.work<takt::Cpu>();
    FreeLibraryAndExitThread(static_cast<HMODULE>(module),0);
}
struct Measure {
    bool cooling{};
    daily::Listener network;
    Snapshot value{}; Channel* channel{}; bool watching{}; DiskArgs args{};
    page::Field field=page::Invalid;
    void* skin{};
    page::Frame latched{};
    Measure* next{};
};
Measure* listeners{};
// Rainmeter updates measures in file order. State starts the cycle, so even
// publication or expiration between the two numbers cannot split the frame.
double pageUpdate(Measure& m) noexcept {
    AcquireSRWLockExclusive(&pages.lock);
    if(m.field==page::State){
        auto f=published.current(GetTickCount64());
        for(auto p=listeners;p;p=p->next)if(p->skin==m.skin)p->latched=f;
    }
    auto f=m.latched;
    m.latched={}; // one consumption per measure per State update
    ReleaseSRWLockExclusive(&pages.lock);
    return m.field==page::State?f.state:m.field==page::Used?f.used:f.size;
}
void changeLetter(int letter) noexcept {
    mask^=1u<<letter;
    volumes.rows[letter]={};
    ++disks.generation;
    WakeConditionVariable(&disks.changed);
}
bool subscribe(Channel* c,int letter=-1) noexcept {
    AcquireSRWLockExclusive(&c->lock);
    if(!c->running) c->running=c->start();
    bool ok=c->running;
    if(ok) ++c->users;
    if(ok && c==&disks && !refs[letter]++) changeLetter(letter);
    ReleaseSRWLockExclusive(&c->lock);
    return ok;
}
void drop(Channel* c,int letter=-1) noexcept {
        AcquireSRWLockExclusive(&c->lock);
        if(c==&disks && !--refs[letter]) changeLetter(letter);
        if (!--c->users) {
            ++c->generation;
            c->latest={};
            c->chip.reset();
            c->sensors={};
            if(c==&pages)published={};
            WakeConditionVariable(&c->changed);
        }
        ReleaseSRWLockExclusive(&c->lock);
}
void unsubscribe(Measure& m) noexcept {
    m.network.detach();
    m.value[0]=0;
    if(auto c=m.channel) {
        if(c==&pages){
            AcquireSRWLockExclusive(&pages.lock);
            auto p=&listeners;
            while(*p!=&m)p=&(*p)->next;
            *p=m.next;
            m.latched={};
            ReleaseSRWLockExclusive(&pages.lock);
        }
        if(m.watching) drop(&gadget);
        m.watching=false;
        drop(c,m.args.letter);
        m.channel=nullptr;
        m.value={};
    }
}
Channel* selectSource(void* rm,DiskArgs& args,page::Field& pf,void*& skin,daily::Options& network,bool& cooling) noexcept {
    if(!rm) return &gpu; // legacy standalone QA host
    // Rainmeter Library/RainmeterAPI.h: RmReadString is stdcall, even on x86.
    using Read=LPCWSTR (WINAPI*)(void*,LPCWSTR,LPCWSTR,BOOL);
    auto host=GetModuleHandleW(L"Rainmeter.dll");
    if(!host) host=GetModuleHandleW(nullptr); // standalone SDK test host
    auto read=reinterpret_cast<Read>(GetProcAddress(host,"RmReadString"));
    if(!read) return nullptr;
    auto name=read(rm,L"Source",L"GPU",TRUE);
    if(name && !_wcsicmp(name,L"Cooling")){
        cooling=true;
        auto field=read(rm,L"Field",L"",TRUE);
        if(field && !_wcsicmp(field,L"CPU"))return &gadget;
        if(field && !_wcsicmp(field,L"GPU"))return &gpu;
        return nullptr;
    }
    if(name && !_wcsicmp(name,L"Daily")){
        auto field=read(rm,L"Field",L"",TRUE);
        constexpr LPCWSTR fields[]={L"DayState",L"DayGuid",L"LocalDate",L"InBytes",L"OutBytes"};
        for(int i=0;i<daily::None;i++)if(field && !_wcsicmp(field,fields[i]))network.field=static_cast<daily::Field>(i);
        network.parse(read(rm,L"Link",L"",FALSE));
        using Get=void* (WINAPI*)(void*,int);
        auto get=reinterpret_cast<Get>(GetProcAddress(host,"RmGet"));
        if(get)network.skin=get(rm,1);
        return nullptr;
    }
    if(name && !_wcsicmp(name,L"PageFile")){
        auto field=read(rm,L"Field",L"",TRUE);
        constexpr LPCWSTR fields[]={L"State",L"UsedMiB",L"SizeMiB"};
        for(int i=0;i<page::Invalid;++i)if(field && !_wcsicmp(field,fields[i]))pf=static_cast<page::Field>(i);
        using Get=void* (WINAPI*)(void*,int);
        auto get=reinterpret_cast<Get>(GetProcAddress(host,"RmGet"));
        if(get)skin=get(rm,1); // RMG_SKIN
        return pf==page::Invalid?nullptr:&pages;
    }
    if(name && !_wcsicmp(name,L"GPU")) return &gpu;
    if(name && !_wcsicmp(name,L"Processes")) return &processes;
    if(sizeof(void*)==8 && name && !_wcsicmp(name,L"CPU")) return &cpu;
    if(name && !_wcsicmp(name,L"Disks")) {
        auto field=read(rm,L"Field",L"",TRUE);
        constexpr LPCWSTR names[]={L"Idle",L"Read",L"Write",L"Verified",L"Thermal",L"SSD"};
        for(int j=0;j<disk::Invalid;j++)if(field && !_wcsicmp(field,names[j]))args.field=static_cast<disk::Field>(j);
        auto num=[&](LPCWSTR key,LPCWSTR def){
            auto s=read(rm,key,def,TRUE);
            return s && s[0]>=L'1' && s[0]<=L'3' && !s[1]?s[0]-L'0':0;
        };
        int slot=num(L"Slot",L"1");
        if(!slot || slot>num(L"Count",L"3") || args.field==disk::Invalid)return nullptr;
        auto drive=read(rm,L"Drive",L"",TRUE);
        if(!drive || drive[0]<L'A' || drive[0]>L'Z' || drive[1]!=L':' || drive[2])return nullptr;
        args.letter=drive[0]-L'A';
        return &disks;
    }
    return nullptr;
}
double coolingUpdate(Measure& m) noexcept {
    takt::Channel n{};
    if(m.channel==&gadget){
        AcquireSRWLockShared(&gadget.lock);
        auto cache=gadget.sensors;
        ReleaseSRWLockShared(&gadget.lock);
        n=cache.current(takt::vsb::wallTime(),GetTickCount64()).temperature(takt::vsb::Choice::Dts);
    }else if(m.channel==&gpu){
        AcquireSRWLockShared(&gpu.lock);
        if(GetTickCount64()-gpu.chipTick<3000)n=gpu.chip;
        ReleaseSRWLockShared(&gpu.lock);
    }
    if(!n){m.value[0]=L'—';m.value[1]=0;return -1;}
    // Both sources validate 0..200; round half up without an extra CRT import.
    auto tenths=static_cast<int>(*n*10+0.5);
    auto out=m.value.data();
    _itow(tenths/10,out,10);
    if(tenths%10){out+=wcslen(out);*out++=L',';*out++=wchar_t(L'0'+tenths%10);*out=0;}
    return *n;
}
double diskUpdate(Measure& m) noexcept {
    auto [letter,field]=m.args;
    m.value[0]=0;
    AcquireSRWLockShared(&disks.lock);
    auto row=volumes.rows[letter];auto tick=volumes.tick;
    disk::Inventory inventory;
    if(field==disk::Thermal)inventory=volumes.inventory;
    ReleaseSRWLockShared(&disks.lock);
    if(!tick || GetTickCount64()-tick>=3000)row={};
    double n=-1;
    if(field<disk::Verified)n=row.io[field];
    else if(field==disk::Verified){if(!row.verified())return 0;n=1;}
    else if(row.ssd){
        if(field==disk::SSD)n=1;
        else if(m.watching){
            AcquireSRWLockShared(&gadget.lock);
            auto cache=gadget.sensors;
            ReleaseSRWLockShared(&gadget.lock);
            n=row.thermal(cache,takt::vsb::wallTime(),GetTickCount64(),inventory);
        }
    }
    if(n>=0){m.value[0]=wchar_t(L'A'+letter);m.value[1]=L':';m.value[2]=0;}
    return n;
}
}

// Rainmeter SDK PLUGIN_EXPORT (not the __stdcall Rm* imports).
#define EXPORT extern "C" __declspec(dllexport)
EXPORT void __cdecl Initialize(void** data,void*) noexcept {
    *data=new(std::nothrow) Measure;
}
EXPORT void __cdecl Reload(void* data,void* rm,double* maxValue) noexcept {
    if (maxValue) *maxValue=1;
    auto m=static_cast<Measure*>(data);
    if(!m) return;
    DiskArgs args;
    page::Field field=page::Invalid;void* skin{};
    daily::Options network;
    bool cooling=false;
    auto c=selectSource(rm,args,field,skin,network,cooling);
    if(cooling && maxValue)*maxValue=200;
    if((c==&disks || c==&pages || network.field!=daily::None) && maxValue)*maxValue=0;
    if(cooling==m->cooling && c==m->channel && args==m->args && field==m->field && skin==m->skin && network==m->network.opt) return;
    unsubscribe(*m);
    m->cooling=cooling;
    m->network.opt=network;m->network.attach();
    m->field=field;m->skin=skin;
    m->args=args;
    if(!c || !subscribe(c,args.letter)) return;
    m->channel=c;
    if(c==&pages){
        AcquireSRWLockExclusive(&pages.lock);
        m->next=listeners;listeners=m;
        ReleaseSRWLockExclusive(&pages.lock);
    }
    if(c==&cpu || (c==&gpu && !cooling) || args.field==disk::Thermal) m->watching=subscribe(&gadget);
}
EXPORT double __cdecl Update(void* data) noexcept {
    auto m=static_cast<Measure*>(data);
    if(!m)return 0;
    if(m->cooling)return coolingUpdate(*m);
    if(m->network.opt.field!=daily::None)return m->network.update(m->value.data());
    if(m->channel==&pages)return pageUpdate(*m);
    if(m->field==page::Used || m->field==page::Size)return -1;
    if(!m->channel)return m->args.field!=disk::Invalid && m->args.field!=disk::Verified?-1:0;
    if(m->channel==&disks)return diskUpdate(*m);
    auto c=m->channel;
    AcquireSRWLockShared(&c->lock);
    m->value=c->latest;
    ReleaseSRWLockShared(&c->lock);
    if(m->watching && m->value[0]) {
        AcquireSRWLockShared(&gadget.lock);
        auto cache=gadget.sensors;
        ReleaseSRWLockShared(&gadget.lock);
        auto fields=cache.current(takt::vsb::wallTime(),GetTickCount64());
        if(c==&gpu)takt::vsb::mergeGpu(m->value,fields);
        else takt::vsb::merge(m->value,fields);
    }
    return m->value[0] ? 1 : 0;
}
EXPORT LPCWSTR __cdecl GetString(void* data) noexcept {
    return data ? static_cast<Measure*>(data)->value.data() : L"";
}
EXPORT void __cdecl Finalize(void* data) noexcept {
    auto m=static_cast<Measure*>(data);
    if(m) unsubscribe(*m);
    delete m;
}

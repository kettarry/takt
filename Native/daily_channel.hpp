#pragma once
#include "daily_store.hpp"
#include <array>
#include <new>
namespace daily {
enum Field {State,Guid,Date,In,Out,None};
struct Options {
    Field field=None;
    std::array<wchar_t,257> link{};
    void* skin{};
    bool operator==(const Options&)const=default;
    void parse(LPCWSTR s)noexcept{
        if(!s || !*s || !_wcsicmp(s,L"best") || wcslen(s)>=link.size())return;
        wchar_t* end{};wcstod(s,&end);if(!*end)return;
        wcscpy(link.data(),s);
    }
};
struct Frame {Day day{};wchar_t id[39]{};};
struct Reader {
    GUID id{};Store store;Day day{};U due{};
    void flush()noexcept{if(day.last.date)store.save(id,day);}
    ~Reader(){flush();}
    Frame poll(LPCWSTR link){
        MIB_IF_ROW2 row{};
        SYSTEMTIME s;GetLocalTime(&s);
        if(ConvertInterfaceAliasToLuid(link,&row.InterfaceLuid) || GetIfEntry2(&row) ||
            wcscmp(link,row.Alias) || row.OperStatus!=IfOperStatusUp || row.InterfaceGuid==GUID{}){
            day.gap();return {};
        }
        SYSTEMTIME e;GetLocalTime(&e);
        auto tick=GetTickCount64();
        if(s.wDay!=e.wDay || s.wMonth!=e.wMonth || s.wYear!=e.wYear){day.gap();return {};}
        unsigned date=e.wYear*10000u+e.wMonth*100u+e.wDay;
        unsigned ms=((e.wHour*60u+e.wMinute)*60+e.wSecond)*1000+e.wMilliseconds;
        return consume(row.InterfaceGuid,{date,ms,tick,row.InOctets,row.OutOctets});
    }
    Frame consume(GUID current,Point point){
        if(id!=current){
            flush();store.close();day={};id={};
            if(!store.open(current))return {};
            id=current;store.load(id,day);due=point.tick+60000;
        }
        day.accept(point);
        Frame f{day};StringFromGUID2(id,f.id,39);return f;
    }
};
struct Worker;
struct Listener {
    Options opt{};Frame latch{};Worker* owner{};Listener* next{};
    void attach()noexcept;
    void detach()noexcept;
    double update(wchar_t* text)noexcept;
};
inline SRWLOCK lock=SRWLOCK_INIT;
inline Worker* workers{};
struct Worker {
    std::array<wchar_t,257> link{};
    Listener* head{};Worker* next{};Frame latest{};
    HMODULE module{};HANDLE stop{};
    static DWORD WINAPI run(void* ptr)noexcept{
        auto w=static_cast<Worker*>(ptr);
        auto mod=w->module;
        {
            Reader reader;
            do{
                Frame f{};
                try{f=reader.poll(w->link.data());}catch(...){reader.day.gap();}
                AcquireSRWLockExclusive(&lock);w->latest=f;ReleaseSRWLockExclusive(&lock);
                auto now=GetTickCount64();
                if(now>=reader.due){reader.flush();reader.due=now+60000;}
            }while(WaitForSingleObject(w->stop,1000)==WAIT_TIMEOUT);
        } // final atomic save outside loader lock; worker owns module reference
        CloseHandle(w->stop);delete w;FreeLibraryAndExitThread(mod,0);
    }
    bool start()noexcept{
        if(!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS,reinterpret_cast<LPCWSTR>(&lock),&module))return false;
        stop=CreateEventW(nullptr,TRUE,FALSE,nullptr);
        if(stop){
            HANDLE thread=CreateThread(nullptr,0,run,this,0,nullptr);
            if(thread){CloseHandle(thread);return true;}
            CloseHandle(stop);
        }
        FreeLibrary(module);return false;
    }
};
inline void Listener::attach()noexcept{
    if(!opt.link[0] || opt.field==None)return;
    AcquireSRWLockExclusive(&lock);
    auto w=workers;
    while(w && w->link!=opt.link)w=w->next;
    if(!w){
        w=new(std::nothrow) Worker;
        if(w){
            w->link=opt.link;
            if(w->start()){w->next=workers;workers=w;}
            else {delete w;w=nullptr;}
        }
    }
    if(w){owner=w;next=w->head;w->head=this;}
    ReleaseSRWLockExclusive(&lock);
}
inline void Listener::detach()noexcept{
    if(!owner)return;
    AcquireSRWLockExclusive(&lock);
    auto p=&owner->head;while(*p!=this)p=&(*p)->next;
    *p=next;
    if(!owner->head){
        auto q=&workers;while(*q!=owner)q=&(*q)->next;
        *q=owner->next;SetEvent(owner->stop);
    }
    owner=nullptr;next=nullptr;latch={};
    ReleaseSRWLockExclusive(&lock);
}
inline double Listener::update(wchar_t* text)noexcept{
    AcquireSRWLockExclusive(&lock);
    if(owner && opt.field==State){
        auto f=owner->latest;
        if(GetTickCount64()-f.day.last.tick>=3000)f={};
        for(auto p=owner->head;p;p=p->next)if(p->opt.skin==opt.skin)p->latch=f;
    }
    auto f=latch;latch={};ReleaseSRWLockExclusive(&lock);
    text[0]=0;
    if(opt.field==Guid)wcscpy(text,f.id);
    if(opt.field==State)return f.day.state();
    if(opt.field==Date)return f.day.last.date;
    if(opt.field==Guid)return 0;
    return f.day.state()?static_cast<double>(opt.field==In?f.day.rx:f.day.tx):-1;
}
}

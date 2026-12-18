#pragma once
#include "nvml.hpp"
#include <bit>
#include <pdh.h>
#include <pdhmsg.h>
#include <map>
#include <vector>
#include <set>
#include <array>

namespace takt::proc {
using namespace std::string_literals;
using Text=std::wstring;
using std::to_wstring;
// SystemProcessInformation (class 5), Windows 10/11, native caller layout incl WOW64.
// Do not open processes or read command lines. WorkingSetPrivateSize is bytes.
struct Prefix {
    ULONG next,threads;
    LONGLONG ram;
    ULONG faults,watermark;
    ULONGLONG cycles;
    LONGLONG start,user,kernel;
    USHORT length,capacity;
    wchar_t* name;
    LONG priority;
    ULONG_PTR pid;
};
static_assert(offsetof(Prefix,start)==32 && offsetof(Prefix,pid)==(sizeof(void*)==8?80:68));
struct Row {
    LONGLONG start{},ticks{},ram=-1;
    Text name,key;
    double cpu=-1,gpu=-1;
    unsigned engine{};
};
using Rows=std::map<DWORD,Row>;
inline Text clean(std::wstring_view raw){
    Text s;
    for(size_t i=0;i<raw.size() && s.size()<255;i++){
        auto c=raw[i];
        if(IS_HIGH_SURROGATE(c) && i+1<raw.size() && IS_LOW_SURROGATE(raw[i+1])){
            if(s.size()>253)break;
            s+=c;s+=raw[++i];continue;
        }
        constexpr std::wstring_view reserved=L"|,[]#%\"";
        auto pos=reserved.find(c);
        if(pos!=reserved.npos)c=L"｜，［］＃％″"[pos];
        if(c<32 || (c>=127 && c<=159) || (c>=0xd800 && c<=0xdfff) ||
           (c>=0x2028 && c<=0x202e) || (c>=0x2066 && c<=0x2069))c=L'�';
        s+=c;
    }
    if(s.find_first_not_of(L' ')==s.npos || !_wcsicmp(s.c_str(),L"idle") || !_wcsicmp(s.c_str(),L"_total"))return {};
    return s;
}
inline Rows scan(){
    using Query=LONG(NTAPI*)(ULONG,void*,ULONG,ULONG*);
    auto query=reinterpret_cast<Query>(GetProcAddress(GetModuleHandleW(L"ntdll.dll"),"NtQuerySystemInformation"));
    if(!query)return {};
    std::vector<BYTE> data(1024*1024);
    ULONG used{};
    for(;;){
        auto status=query(5,data.data(),ULONG(data.size()),&used);
        if(!status)break;
        if(ULONG(status)!=0xc0000004 || used>64*1024*1024 || used<=data.size())return {};
        data.resize(used+65536);
    }
    Rows result;
    if(used>data.size())return {};
    for(ULONG off=0;;){
        if(used-off<sizeof(Prefix))return {};
        Prefix p;memcpy(&p,data.data()+off,sizeof p);
        auto address=reinterpret_cast<uintptr_t>(p.name),base=reinterpret_cast<uintptr_t>(data.data());
        if(p.pid && p.pid<=MAXDWORD && p.start>0 && p.length && !(p.length%2) &&
           p.length<=used && address>=base && address-base<=used-p.length){
            Row r;
            r.name=clean({p.name,p.length/2u});
            r.start=p.start;r.ram=p.ram;
            r.ticks=p.user>=0 && p.kernel>=0 && p.user<=LLONG_MAX-p.kernel?p.user+p.kernel:-1;
            r.key=to_wstring(p.pid)+L":"+to_wstring(p.start);
            if(!r.name.empty() && !result.emplace(DWORD(p.pid),std::move(r)).second)return {};
        }
        if(!p.next)break;
        if(p.next<sizeof p || p.next>used-off)return {};
        off+=p.next;
    }
    return result;
}
inline bool delta(Row& r,const Rows& previous,DWORD pid,ULONGLONG elapsed){
    auto it=previous.find(pid);
    if(!elapsed || elapsed>30000000 || it==previous.end() || it->second.start!=r.start)return false;
    auto ticks=it->second.ticks;
    if(ticks>=0 && r.ticks>=ticks)r.cpu=100.0*(r.ticks-ticks)/elapsed;
    return true;
}
inline Text decimal(double value){
    if(value<0 || !std::isfinite(value))return L"-";
    char buf[64];auto [end,err]=std::to_chars(buf,buf+sizeof buf,value,std::chars_format::fixed);
    return err==std::errc{}?Text(buf,end):L"-";
}
inline Text encode(const Rows& rows,time_t stamp,unsigned count,const Text& card){
    if(!count || stamp<=0)return {};
    std::set<DWORD> keep;
    auto top=[&](auto metric){
        std::vector<std::pair<double,DWORD>> rank;
        for(auto& [pid,r]:rows)if(auto v=metric(r);v>=0)rank.emplace_back(v,pid);
        size_t k=std::min<size_t>(6,rank.size());
        std::partial_sort(rank.begin(),rank.begin()+k,rank.end(),[&](auto a,auto b){
            return a.first!=b.first?a.first>b.first:rows.at(a.second).key<rows.at(b.second).key;
        });
        for(size_t i=0;i<k;i++)keep.insert(rank[i].second);
    };
    top([&](auto& r){return std::min(100.,r.cpu/count);});
    top([](auto& r){return double(r.ram);});
    if(card!=L"-")top([](auto& r){return r.gpu;});
    if(keep.empty())return {};
    Text s=to_wstring(stamp)+L"|"+to_wstring(count)+L"|"+card;
    for(auto pid:keep){
        auto& r=rows.at(pid);
        auto eng=r.gpu<0 || card==L"-"?L"-":card+L":"+to_wstring(r.engine)+L":"+decimal(r.gpu);
        s+=L"|"+to_wstring(pid)+L","+to_wstring(r.start)+L","+decimal(r.cpu)+L","+
           (r.ram<0?L"-":to_wstring(r.ram))+L","+eng+L","+r.name;
    }
    return s;
}
struct Card {
    ULONGLONG luid;
    unsigned phys;
    std::string uuid;
    bool operator==(const Card&) const=default;
    Text id() const {
        wchar_t buf[32]{};swprintf(buf,32,L"%016llX:%u",luid,phys);return buf;
    }
};
inline std::optional<Card> bindCard(ULONGLONG luid,unsigned mask){
    if(!luid || !std::has_single_bit(mask))return {};
    return Card{luid,unsigned(std::countr_zero(mask)),{}};
}
struct Engines {
    std::map<DWORD,std::pair<double,unsigned>> peaks;
    void add(const Card& card,std::wstring_view s,double v){
        if(!(v>=0 && v<=100))return;
        auto take=[&](std::wstring_view part){
            if(!s.starts_with(part))return false;
            s.remove_prefix(part.size());return true;
        };
        auto number=[&](unsigned& out,unsigned base=10){
            size_t n=0;out=0;
            while(!s.empty()){
                auto c=s.front();
                unsigned d=c>=L'0' && c<=L'9'?c-L'0':c>=L'a' && c<=L'f'?c-L'a'+10:c>=L'A' && c<=L'F'?c-L'A'+10:16;
                if(d>=base)break;
                if(out>(UINT_MAX-d)/base)return false;
                out=out*base+d;++n;s.remove_prefix(1);
            }
            return base==16?n==8:n>0;
        };
        unsigned pid,hi,lo,p,e;
        if(!take(L"pid_") || !number(pid) || !pid || !take(L"_luid_0x") || !number(hi,16) ||
           !take(L"_0x") || !number(lo,16) || !take(L"_phys_") || !number(p) ||
           !take(L"_eng_") || !number(e) || !take(L"_engtype_") || s.empty() ||
           ((ULONGLONG(hi)<<32)|lo)!=card.luid || p!=card.phys)return;
        auto [it,inserted]=peaks.emplace(pid,std::pair{v,e});
        if(!inserted && v>it->second.first)it->second={v,e};
    }
    void apply(DWORD pid,Row& row) const {
        if(auto i=peaks.find(pid);i!=peaks.end()){
            row.gpu=i->second.first;row.engine=i->second.second;
        }
    }
};
class Graphics {
    Nvml nv;
    PDH_HQUERY query{};
    PDH_HCOUNTER counter{};
    std::optional<Card> last;
    // NVML on Windows exposes UUID, not LUID. Join binary CUDA UUID to
    // NVML UUID, never adapter ordinals. No CUDA context or allocation.
    HMODULE cuda{};
    template<class... A> bool call(const char* name,A... args){
        auto fn=reinterpret_cast<int(WINAPI*)(A...)>(GetProcAddress(cuda,name));
        return fn && !fn(args...);
    }
    std::optional<Card> identify(){
        auto uuid=nv.identity();
        if(uuid.empty())return {};
        if(!cuda){
            cuda=LoadLibraryExW(L"nvcuda.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
            if(!cuda)return {};
            if(!call("cuInit",0u)){FreeLibrary(cuda);cuda=nullptr;return {};}
        }
        int count{};
        if(!call("cuDeviceGetCount",&count) || count!=1)return {};
        int device{};unsigned char bytes[16]{};
        if(!call("cuDeviceGet",&device,0) || !call("cuDeviceGetUuid_v2",bytes,device))return {};
        std::string hex;
        for(auto c:uuid.substr(4))if(c!='-')hex+=c;
        for(int i=0;i<16;i++){
            unsigned value{};
            if(std::from_chars(hex.data()+2*i,hex.data()+2*i+2,value,16).ec!=std::errc{} || value!=bytes[i])return {};
        }
        ULONGLONG luid{};unsigned mask{};
        if(!call("cuDeviceGetLuid",&luid,&mask,device))return {};
        auto card=bindCard(luid,mask);
        if(card)card->uuid=uuid;
        return card;
    }
    void reset(){
        if(query)PdhCloseQuery(query);
        query=nullptr;counter=nullptr;last.reset();
    }
public:
    ~Graphics(){reset();if(cuda)FreeLibrary(cuda);}
    Text sample(Engines& engines){
        auto card=identify();
        if(card!=last)reset();
        if(!card)return L"-";
        if(!query && (PdhOpenQueryW(nullptr,0,&query) ||
            PdhAddEnglishCounterW(query,L"\\GPU Engine(*)\\Utilization Percentage",0,&counter))){reset();return L"-";}
        if(PdhCollectQueryData(query) || identify()!=card){reset();return L"-";}
        if(!last){last=card;return L"-";}
        DWORD bytes{},count{};
        constexpr DWORD flags=PDH_FMT_DOUBLE|PDH_FMT_NOCAP100;
        if(PdhGetFormattedCounterArrayW(counter,flags,&bytes,&count,nullptr)!=PDH_STATUS(PDH_MORE_DATA) || !bytes || bytes>32*1024*1024)return L"-";
        std::vector<BYTE> buffer(bytes);
        auto items=reinterpret_cast<PDH_FMT_COUNTERVALUE_ITEM_W*>(buffer.data());
        if(PdhGetFormattedCounterArrayW(counter,flags,&bytes,&count,items) || count>buffer.size()/sizeof(*items))return L"-";
        for(DWORD i=0;i<count;i++){
            auto& item=items[i];
            if(item.szName && item.FmtValue.CStatus<=1)engines.add(*card,item.szName,item.FmtValue.doubleValue);
        }
        return card->id();
    }
};
class Poll {
    Rows previous;
    Graphics gpu;
    ULONGLONG then{};
public:
    Text sample() noexcept {
        try{
            auto stamp=std::time(nullptr);
            LARGE_INTEGER counter{},freq{};
            if(!QueryPerformanceCounter(&counter) || !QueryPerformanceFrequency(&freq))return {};
            auto now=ULONGLONG(counter.QuadPart*(10000000.0/freq.QuadPart));
            auto rows=scan();
            Engines engines;
            auto card=gpu.sample(engines);
            // Each interval starts AFTER the previous scan. Verify the same birth
            // after PDH collection as well, including exits/reuse during collection.
            auto end=card!=L"-"?scan():Rows{};
            for(auto& [pid,r]:rows){
                if(!delta(r,previous,pid,now-then))continue;
                auto i=end.find(pid);
                if(i!=end.end() && i->second.start==r.start)engines.apply(pid,r);
            }
            then=now;previous=std::move(rows);
            return encode(previous,stamp,GetActiveProcessorCount(ALL_PROCESSOR_GROUPS),card);
        }catch(...){previous.clear();return {};}
    }
};
}

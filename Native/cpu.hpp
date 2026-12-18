#pragma once
#include <windows.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <cpuid.h>
#include <algorithm>
#include <array>
#include <ctime>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace takt {
struct Core { std::vector<unsigned> slots; unsigned efficiency; bool operator==(const Core&) const=default; };
using Cores=std::vector<Core>;
using Values=std::map<unsigned,double>;

inline bool normalize(Cores& cores,unsigned active) {
    if (cores.empty() || cores.size()>128) return false;
    std::set<unsigned> seen;
    for(auto& c:cores) {
        if(c.slots.empty()) return false;
        std::sort(c.slots.begin(),c.slots.end());
        for(auto id:c.slots) if(!seen.insert(id).second) return false;
    }
    std::sort(cores.begin(),cores.end(),[](auto& a,auto& b){return a.slots.front()<b.slots.front();});
    return seen.size()==active;
}
inline Cores topology() {
    DWORD bytes=0;
    GetLogicalProcessorInformationEx(RelationProcessorCore,nullptr,&bytes);
    if(!bytes || bytes>1024*1024) return {};
    std::vector<BYTE> buf(bytes);
    using Record=SYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX;
    if(!GetLogicalProcessorInformationEx(RelationProcessorCore,reinterpret_cast<Record*>(buf.data()),&bytes)) return {};
    Cores cores;
    for(DWORD pos=0;pos<bytes;) {
        auto r=reinterpret_cast<const Record*>(buf.data()+pos);
        constexpr size_t offset=offsetof(Record,Processor.GroupMask);
        if(bytes-pos<offset || r->Size<offset || r->Size>bytes-pos || r->Relationship!=RelationProcessorCore) return {};
        auto& p=r->Processor;
        if(!p.GroupCount || p.GroupCount>(r->Size-offset)/sizeof(GROUP_AFFINITY)) return {};
        // EfficiencyClass follows Flags, including SDKs naming it Reserved[0].
        Core c{{},reinterpret_cast<const BYTE*>(&p)[1]};
        auto masks=reinterpret_cast<const GROUP_AFFINITY*>(buf.data()+pos+offset);
        for(unsigned j=0;j<p.GroupCount;++j) {
            auto& m=masks[j];
            if(!m.Mask || m.Group>=GetActiveProcessorGroupCount()) return {};
            for(unsigned bit=0;bit<sizeof(m.Mask)*8;++bit)
                if(m.Mask&(KAFFINITY{1}<<bit)) c.slots.push_back(64u*m.Group+bit);
        }
        cores.push_back(std::move(c));pos+=r->Size;
    }
    if(!normalize(cores,GetActiveProcessorCount(ALL_PROCESSOR_GROUPS))) return {};
    return cores;
}
inline bool intelHybrid() {
    unsigned a,b,c,d;
    __cpuid(0,a,b,c,d);
    // GenuineIntel (EBX, EDX, ECX), Intel SDM CPUID.07H.0:EDX[15] HYBRID.
    if(a<7 || b!=0x756e6547 || d!=0x49656e69 || c!=0x6c65746e) return false;
    __cpuid_count(7,0,a,b,c,d);
    return (d & (1u<<15))!=0;
}
inline int performanceClass(const Cores& cores) {
    // Windows ranks faster cores higher. A third class is ambiguous.
    std::set<unsigned> classes;
    for(auto& c:cores) classes.insert(c.efficiency);
    return classes.size()==2 ? static_cast<int>(*classes.rbegin()) : -1;
}
inline int slotId(LPCWSTR name) {
    if(!name) return -1;
    auto number=[&](unsigned& n) {
        auto first=name;
        while(*name>=L'0' && *name<=L'9') {
            n=n*10+(*name++-L'0');if(n>65535) return false;
        }
        return name!=first;
    };
    unsigned group=0,bit=0;
    if(!number(group) || *name++!=L',' || !number(bit) || *name || bit>=64) return -1;
    return static_cast<int>(group*64+bit);
}
inline void add(Values& values,LPCWSTR name,DWORD status,double value) {
    int id=slotId(name);
    if(id<0) return;
    auto [it,unique]=values.emplace(id,value);
    if(!unique || status>1 || !(value>=0 && value<=100)) it->second=-1;
}
using RawRows=std::map<unsigned,PDH_RAW_COUNTER>;
inline void addRaw(RawRows& rows,LPCWSTR name,const PDH_RAW_COUNTER& v) {
    int id=slotId(name);
    if(id<0) return;
    auto [it,unique]=rows.emplace(id,v);
    if(!unique) it->second.CStatus=PDH_CSTATUS_INVALID_DATA;
}

class Window {
    struct History { std::array<PDH_RAW_COUNTER,3> samples{}; unsigned count{}; };
    std::map<unsigned,History> history;
    Cores previous;
    ULONGLONG last{};
public:
    Values push(const Cores& cores,ULONGLONG tick,const RawRows& rows,PDH_HCOUNTER counter,
                decltype(&PdhCalculateCounterFromRawValue) calculate) {
        // Check both worker cadence and actual PDH 100 ns boundaries.
        auto step=tick-last;
        if(cores!=previous || step<750 || step>1250) {
            history.clear();previous=cores;
        }
        last=tick;
        Values values;
        for(auto& core:cores) for(auto id:core.slots) {
            auto it=rows.find(id);
            if(it==rows.end() || it->second.CStatus>1 || it->second.MultiCount!=1 ||
               it->second.FirstValue<0 || it->second.SecondValue<=0) {
                history.erase(id);continue;
            }
            auto current=it->second;
            auto& h=history[id];
            auto& s=h.samples;
            if(h.count) {
                auto& prior=s[h.count-1];
                auto dt=current.SecondValue-prior.SecondValue;
                if(dt<7500000 || dt>12500000 || current.FirstValue<prior.FirstValue) h.count=0;
            }
            if(h.count==3) {
                auto old=s[0],end=current;
                auto span=end.SecondValue-old.SecondValue;
                PDH_FMT_COUNTERVALUE v{};
                v.CStatus=PDH_CSTATUS_INVALID_DATA;
                // A failed interval isn't a corrupted raw sample: skip just this result.
                if(span>=27500000 && span<=32500000 &&
                   !calculate(counter,PDH_FMT_DOUBLE|PDH_FMT_NOCAP100,&end,&old,&v) &&
                   v.CStatus<=1 && v.doubleValue>=0 && v.doubleValue<=100)
                    values.emplace(id,v.doubleValue);
                s[0]=s[1];s[1]=s[2];--h.count;
            }
            s[h.count++]=current;
        }
        return values;
    }
};
inline double physical(const Core& c,const Values& values) {
    double sum=0;
    for(auto slot:c.slots) {
        auto it=values.find(slot);
        if(it==values.end() || it->second<0) return -1;
        sum+=it->second;
    }
    return sum/c.slots.size();
}
inline std::string frame(std::time_t ts,const Cores& cores,const Values& values,bool known) {
    std::string result=std::to_string(ts)+"|-|-|-|"+std::to_string(cores.size())+"|";
    int high=known ? performanceClass(cores) : -1;
    for(auto& c:cores) {
        if(result.back()!='|') result+=',';
        result+=high<0?"N:":(static_cast<int>(c.efficiency)==high?"P:":"E:");
        double load=physical(c,values);
        if(load<0) result+='-';
        else {
            unsigned tenths=static_cast<unsigned>(load*10+.5);
            result+=std::to_string(tenths/10)+'.'+std::to_string(tenths%10);
        }
    }
    return result;
}

class Cpu {
    HMODULE lib=LoadLibraryExW(L"pdh.dll",nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
    template<class T> T proc(const char* name) {return lib?reinterpret_cast<T>(GetProcAddress(lib,name)):nullptr;}
    decltype(&PdhOpenQueryW) open=proc<decltype(open)>("PdhOpenQueryW");
    decltype(&PdhCloseQuery) close=proc<decltype(close)>("PdhCloseQuery");
    decltype(&PdhAddEnglishCounterW) attach=proc<decltype(attach)>("PdhAddEnglishCounterW");
    decltype(&PdhCollectQueryData) collect=proc<decltype(collect)>("PdhCollectQueryData");
    decltype(&PdhGetRawCounterArrayW) read=proc<decltype(read)>("PdhGetRawCounterArrayW");
    decltype(&PdhCalculateCounterFromRawValue) calculate=proc<decltype(calculate)>("PdhCalculateCounterFromRawValue");
    Window window;
    PDH_HQUERY query{};
    PDH_HCOUNTER counter{};
    Cores cores;
    bool known=false;
    void reset() noexcept {
        window=Window{};
        if(query) close(query);
        query=nullptr;counter=nullptr;
    }
public:
    Cpu()=default;
    Cpu(const Cpu&)=delete;
    Cpu& operator=(const Cpu&)=delete;
    ~Cpu() {reset();if(lib) FreeLibrary(lib);}
    std::string sample() noexcept try {
        auto current=topology();
        if(current.empty()) {reset();return {};}
        if(current!=cores) {reset();cores=std::move(current);known=intelHybrid();}
        auto empty=[&] {reset();return frame(std::time(nullptr),cores,{},known);};
        if(!open || !close || !attach || !collect || !read || !calculate) return empty();
        if(!query) {
            if(open(nullptr,0,&query) || attach(query,L"\\Processor Information(*)\\% Processor Time",0,&counter)) return empty();
        }
        if(collect(query)) return empty();
        auto tick=GetTickCount64();
        auto ts=std::time(nullptr);
        for(int i=0;i<3;++i) {
            DWORD bytes=0,count=0;
            if(read(counter,&bytes,&count,nullptr)!=static_cast<PDH_STATUS>(PDH_MORE_DATA) || !bytes || bytes>4194304) break;
            std::vector<BYTE> buf(bytes);
            auto rows=reinterpret_cast<PDH_RAW_COUNTER_ITEM_W*>(buf.data());
            auto status=read(counter,&bytes,&count,rows);
            if(status==static_cast<PDH_STATUS>(PDH_MORE_DATA)) continue;
            if(status || count>buf.size()/sizeof(*rows)) break;
            RawRows raw;
            for(DWORD j=0;j<count;++j) addRaw(raw,rows[j].szName,rows[j].RawValue);
            return frame(ts,cores,window.push(cores,tick,raw,counter,calculate),known);
        }
        return empty();
    } catch(...) {reset();return {};}
};
}

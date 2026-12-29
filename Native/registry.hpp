#pragma once
#include "export.hpp"
#include <array>
#include <cstring>
namespace takt::vsb {
inline Time ticks(FILETIME t) noexcept {return (Time(t.dwHighDateTime)<<32)|t.dwLowDateTime;}
inline Time wallTime() noexcept {FILETIME t;GetSystemTimeAsFileTime(&t);return ticks(t);}
struct Key {
    HKEY handle{};
    Key()=default;
    Key(const Key&)=delete;
    Key& operator=(const Key&)=delete;
    ~Key(){if(handle) RegCloseKey(handle);}
    Stamp info() const {
        DWORD count{};FILETIME time{};
        if(RegQueryInfoKeyW(handle,nullptr,nullptr,nullptr,nullptr,nullptr,nullptr,&count,nullptr,nullptr,nullptr,&time)) return {};
        return {ticks(time),count};
    }
    std::wstring get(const std::wstring& name) const {
        wchar_t buf[512];DWORD size=sizeof(buf),type{};
        auto status=RegQueryValueExW(handle,name.c_str(),nullptr,&type,reinterpret_cast<BYTE*>(buf),&size);
        if(status==ERROR_FILE_NOT_FOUND) return {};
        if(status || type!=REG_SZ || size%sizeof(wchar_t)) return L"?";
        Text v(buf,size/sizeof(wchar_t));
        if(v.ends_with(L'\0')) v.remove_suffix(1);
        if(v.find(L'\0')!=Text::npos) return L"?";
        return std::wstring(v);
    }
    Export scan() const {
        auto before=info();
        if(!before.count || before.count>8192) return {};
        Rows rows;
        for(DWORD i=0;i<before.count;++i){
            wchar_t name[128];DWORD len=128;
            if(RegEnumValueW(handle,i,name,&len,nullptr,nullptr,nullptr,nullptr)) return {};
            if(len<=6 || _wcsnicmp(name,L"Sensor",6)) continue;
            std::wstring id(name+6,len-6);
            if(id.find_first_not_of(L"0123456789")!=Text::npos) continue;
            auto sensor=get(name);
            auto group=trim(sensor);
            if(!group.starts_with(L"CPU [#0]: ") && !group.starts_with(L"ЦП [#0]: ") &&
               !group.starts_with(smart) && gpuName(group).empty()) continue;
            rows[id]={std::move(sensor),get(L"Label"+id),get(L"ValueRaw"+id),get(L"Value"+id),get(L"Unit"+id)};
        }
        return consistent(before,info(),rows);
    }
};
class Gadget {
    Tracker tracker;
public:
    Cache sample() noexcept try {
        Key key;
        Export e;
        if(!RegOpenKeyExW(HKEY_CURRENT_USER,L"SOFTWARE\\HWiNFO64\\VSB",0,KEY_QUERY_VALUE|KEY_WOW64_64KEY,&key.handle)){
            for(int i=0;i<3 && !e.write;++i) e=key.scan();
        }
        return tracker.observe(e,wallTime(),GetTickCount64());
    } catch(...) {tracker={};return {};}
};
template<size_t N> void replaceFields(std::array<wchar_t,N>& frame,wchar_t* start,
                                    std::initializer_list<Reading> values) noexcept {
    wchar_t replacement[100];auto out=replacement;
    for(auto n:values){
        if(out-replacement>67)return;
        *out++=L'|';
        char buf[32];
        if(!n){*out++=L'-';continue;}
        auto p=std::to_chars(buf,buf+sizeof(buf),*n,std::chars_format::fixed);
        if(p.ec!=std::errc{}) {*out++=L'-';continue;}
        for(auto it=buf;it!=p.ptr;++it) *out++=*it;
    }
    auto tail=start+2*values.size();
    auto count=wcslen(tail)+1;
    auto length=out-replacement;
    if((start-frame.data())+length+count>N) return;
    std::memmove(start+length,tail,count*sizeof(wchar_t));
    std::copy(replacement,out,start);
}
// CPU profile: DTS only. Never substitute Enhanced temperature, even alone.
template<size_t N> void merge(std::array<wchar_t,N>& frame,const Fields& f) noexcept {
    if(auto start=wcsstr(frame.data(),L"|-|-|-|"))
        replaceFields(frame,start,{f.temperature(Choice::Dts),f.clock,f.power});
}
template<size_t N> void mergeGpu(std::array<wchar_t,N>& frame,const Fields& f) noexcept {
    Text line(frame.data());
    if(!f.gpuModel || !line.ends_with(L"|-|-"))return;
    auto model=line;
    for(int i=0;i<2;++i){
        auto end=model.find(L'|');
        if(end==Text::npos)return;
        model.remove_prefix(end+1);
    }
    if(normalize(model.substr(0,model.find(L'|')))!=f.gpuModel)return;
    replaceFields(frame,frame.data()+line.size()-4,{f.hotSpot,f.meanRpm});
}
}

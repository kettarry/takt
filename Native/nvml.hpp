#pragma once
#include "gpu.hpp"
#include <cstddef>
#include <ctime>
#include <algorithm>
#include <iterator>
#include <windows.h>

namespace takt {
// Minimal Windows C ABI: NVIDIA go-nvml/pkg/nvml/nvml.h 13.5.79.
// DECLDIR has no stdcall; enum slots are 32-bit. No legacy memory API.
struct Util { unsigned gpu, memory; };
struct Memory {
    unsigned version;
    alignas(8) std::uint64_t total, reserved, free, used;
};
static_assert(sizeof(Util)==8 && sizeof(Memory)==40 && offsetof(Memory,total)==8 &&
              offsetof(Memory,reserved)==16 && offsetof(Memory,used)==32);
struct Api {
    int (__cdecl *count)(unsigned*){};
    int (__cdecl *handle)(unsigned,void**){};
    int (__cdecl *uuid)(void*,char*,unsigned){};
    int (__cdecl *name)(void*,char*,unsigned){};
    int (__cdecl *util)(void*,Util*){};
    int (__cdecl *temp)(void*,unsigned,unsigned*){};
    int (__cdecl *clock)(void*,unsigned,unsigned*){};
    int (__cdecl *power)(void*,unsigned*){};
    int (__cdecl *memory)(void*,Memory*){};
};
inline bool physicalId(std::string_view s) {
    if (s.size()!=40 || !s.starts_with("GPU-")) return false;
    for (size_t i=4; i<s.size(); ++i) {
        bool dash=i==12 || i==17 || i==22 || i==27;
        if (dash ? s[i]!='-' : std::string_view("0123456789abcdefABCDEF").find(s[i])==s.npos) return false;
    }
    return true;
}
inline std::string poll(const Api& a, std::int64_t ts, Channel* chip=nullptr) {
    if(chip)chip->reset();
    unsigned n=0;
    void* h=nullptr;
    if (!a.count || !a.handle || !a.uuid || a.count(&n) || n!=1 || a.handle(0,&h) || !h) return {};
    auto text=[h](auto fn) -> std::string {
        char buf[128]{};
        if (!fn || fn(h,buf,sizeof buf)) return {};
        auto end=std::find(buf,buf+sizeof buf,'\0');
        if (end==buf+sizeof buf) return {};
        return {buf,end};
    };
    Frame f{};
    f.ts=ts; f.key=text(a.uuid);
    if (!physicalId(f.key)) return {};
    f.model=text(a.name);
    if (!safeModel(f.model)) f.model="-";
    Util u{};
    if (a.util && !a.util(h,&u)) f.load=u.gpu;
    unsigned v=0;
    if (a.temp && !a.temp(h,0,&v)) f.temp=v; // NVML_TEMPERATURE_GPU
    if (a.clock && !a.clock(h,0,&v)) f.clock=v; // NVML_CLOCK_GRAPHICS
    if (a.power && !a.power(h,&v)) f.watts=v/1000.0;
    Memory m{};
    m.version=sizeof(Memory)|(2u<<24);
    if (a.memory && !a.memory(h,&m) && m.total && m.used<=m.total) {
        f.used=m.used/1048576.0; f.total=m.total/1048576.0;
    }
    if (a.count(&n) || n!=1 || text(a.uuid)!=f.key) return {};
    auto frame=serialize(f);
    if(chip && !frame.empty() && f.temp && *f.temp<=200)*chip=f.temp;
    return frame;
}

// One owner on the future sampler thread, never construct/destroy in DllMain.
// Keep the returned snapshot in memory only. Do not log the adapter key.
class Nvml final {
    HMODULE module{};
    Api api{};
    using Lifecycle=int (__cdecl *)();
    Lifecycle shutdown{};
    template<class T> void bind(T& dest, const char* symbol) const noexcept {
        dest=reinterpret_cast<T>(GetProcAddress(module,symbol));
    }
public:
    Nvml(const Nvml&)=delete;
    Nvml& operator=(const Nvml&)=delete;
    Nvml() noexcept {
        wchar_t path[MAX_PATH]{};
        constexpr wchar_t suffix[]=L"\\nvml.dll";
        UINT n=GetSystemDirectoryW(path,MAX_PATH);
        if (!n || n>MAX_PATH-std::size(suffix)) return;
        std::copy_n(suffix,std::size(suffix),path+n);
        module=LoadLibraryExW(path,nullptr,LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!module) return;
        Lifecycle init{}, stop{};
        bind(init,"nvmlInit_v2"); bind(stop,"nvmlShutdown");
        if (!init || !stop || init()!=0) return;
        shutdown=stop;
        bind(api.count,"nvmlDeviceGetCount_v2");
        bind(api.handle,"nvmlDeviceGetHandleByIndex_v2");
        bind(api.uuid,"nvmlDeviceGetUUID");
        bind(api.name,"nvmlDeviceGetName");
        bind(api.util,"nvmlDeviceGetUtilizationRates");
        bind(api.temp,"nvmlDeviceGetTemperature");
        bind(api.clock,"nvmlDeviceGetClockInfo");
        bind(api.power,"nvmlDeviceGetPowerUsage");
        bind(api.memory,"nvmlDeviceGetMemoryInfo_v2");
    }
    // Match poll(): exactly one accessible physical UUID; no DXGI ordinal fallback.
    std::string identity() const {
        if(!shutdown || !api.count || !api.handle || !api.uuid)return {};
        unsigned n{};void* h{};char uuid[128]{};
        if(api.count(&n) || n!=1 || api.handle(0,&h) || !h ||
           api.uuid(h,uuid,sizeof uuid) || uuid[40] || !physicalId(uuid))return {};
        return uuid;
    }
    ~Nvml() {
        if (shutdown) shutdown();
        if (module) FreeLibrary(module);
    }
    [[nodiscard]] std::string sample(Channel* chip=nullptr) const noexcept {
        try { return poll(api,std::time(nullptr),chip); }
        catch (...) { return {}; }
    }
};
}

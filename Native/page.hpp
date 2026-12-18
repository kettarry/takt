#pragma once
#include <windows.h>
#include <psapi.h>
#include <cstdint>

namespace takt::page {
constexpr ULONGLONG period=5000, ttl=2*period;
enum Field { State, Used, Size, Invalid };
struct Frame {
    int state=0;
    double used=-1,size=-1;
    ULONGLONG tick=0;
    Frame current(ULONGLONG now) const noexcept {
        return now-tick<ttl ? *this : Frame{};
    }
};
struct Sum {
    uint64_t used{},size{};
    bool valid=true;
    static BOOL CALLBACK add(void* context,PENUM_PAGE_FILE_INFORMATION row,LPCWSTR) noexcept {
        auto& s=*static_cast<Sum*>(context);
        if(!row || row->cb<sizeof(*row) || !row->TotalSize || row->TotalInUse>row->TotalSize ||
           row->TotalSize>UINT64_MAX-s.size){
            s.valid=false;
            return FALSE;
        }
        s.used+=row->TotalInUse;
        s.size+=row->TotalSize;
        return TRUE;
    }
    Frame finish(bool ok,DWORD bytes,ULONGLONG tick) const noexcept {
        if(!ok || !valid || !bytes)return {};
        if(!size)return {1,-1,-1,tick};
        const double mib=bytes/1048576.0;
        return {2,used*mib,size*mib,tick};
    }
};
struct Poll {
    Frame sample() const noexcept {
        SYSTEM_INFO info{};GetSystemInfo(&info);
        Sum sum;
        auto tick=GetTickCount64();
        BOOL ok=EnumPageFilesW(Sum::add,&sum);
        return sum.finish(ok,info.dwPageSize,tick);
    }
};
}

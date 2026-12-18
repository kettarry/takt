#pragma once
#include <winsock2.h>
#include <windows.h>
#include <ws2tcpip.h>
#include <iphlpapi.h>
#include <netioapi.h>
#include <objbase.h>
#include <string>
#include <cstddef>
#include "daily.hpp"
namespace daily {
inline GUID bootId()noexcept{
    using Query=LONG(WINAPI*)(ULONG,void*,ULONG,ULONG*);
    auto q=reinterpret_cast<Query>(GetProcAddress(GetModuleHandleW(L"ntdll.dll"),"NtQuerySystemInformation"));
    struct {GUID id;ULONG type;U flags;} info{};
    return q && q(90,&info,sizeof info,nullptr)>=0?info.id:GUID{};
}
struct Record {
    GUID id,boot;
    Point base;
    U rx,tx;
    unsigned full,check;
    unsigned checksum()const noexcept{
        unsigned h=2166136261u;
        auto bytes=reinterpret_cast<const unsigned char*>(this);
        for(size_t i=0;i<offsetof(Record,check);i++)h=(h^bytes[i])*16777619u;
        return h;
    }
};
static_assert(sizeof(Record)==88);
struct Store {
    HANDLE lease=INVALID_HANDLE_VALUE;
    std::wstring file,tmp;
    GUID boot=bootId();
    Store()=default;
    Store(const Store&)=delete;
    ~Store(){close();}
    void close()noexcept{if(lease!=INVALID_HANDLE_VALUE)CloseHandle(lease);lease=INVALID_HANDLE_VALUE;}
    bool open(GUID id){
        wchar_t root[MAX_PATH],name[39];
        auto n=GetEnvironmentVariableW(L"LOCALAPPDATA",root,MAX_PATH);
        if(n<3 || n>=MAX_PATH || root[1]!=L':' || root[2]!=L'\\' || GetDriveTypeW(std::wstring(root,3).c_str())!=DRIVE_FIXED || StringFromGUID2(id,name,39)!=39)return false;
        std::wstring dir=std::wstring(root)+L"\\Takt";
        if(!CreateDirectoryW(dir.c_str(),nullptr) && GetLastError()!=ERROR_ALREADY_EXISTS)return false;
        if(GetFileAttributesW(dir.c_str())&FILE_ATTRIBUTE_REPARSE_POINT)return false;
        file=dir+L"\\daily-v1-"+name+L".bin";tmp=file+L".tmp";
        lease=CreateFileW((file+L".lock").c_str(),GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_FLAG_DELETE_ON_CLOSE|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        return lease!=INVALID_HANDLE_VALUE;
    }
    bool load(GUID id,Day& d)const noexcept{
        HANDLE f=CreateFileW(file.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
        if(f==INVALID_HANDLE_VALUE)return false;
        Record r{};DWORD n;LARGE_INTEGER size;
        bool ok=GetFileSizeEx(f,&size) && size.QuadPart==sizeof r && ReadFile(f,&r,sizeof r,&n,nullptr) && n==sizeof r;
        CloseHandle(f);
        if(!ok || r.check!=r.checksum() || r.id!=id || r.full>1 || r.base.ms>=86400000)return false;
        // Even on the same boot an unobserved disconnect/reset may have
        // recovered past the old counters. Restore totals, never bridge it.
        d={r.base,r.rx,r.tx,false,false};return true;
    }
    bool save(GUID id,const Day& d)const noexcept{
        if(lease==INVALID_HANDLE_VALUE || !d.last.date)return false;
        Record r{id,boot,d.last,d.rx,d.tx,d.full,0};r.check=r.checksum();
        DeleteFileW(tmp.c_str());
        HANDLE f=CreateFileW(tmp.c_str(),GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
        if(f==INVALID_HANDLE_VALUE)return false;
        DWORD n;bool ok=WriteFile(f,&r,sizeof r,&n,nullptr) && n==sizeof r && FlushFileBuffers(f);
        CloseHandle(f);
        if(ok && MoveFileExW(tmp.c_str(),file.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))return true;
        DeleteFileW(tmp.c_str());return false;
    }
};
}

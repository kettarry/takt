#pragma once
#include "registry.hpp"
#include <winioctl.h>
#include <pdh.h>
#include <pdhmsg.h>
#include <array>
#include <cstring>
namespace takt::disk {
inline double checked(PDH_STATUS rc,DWORD status,double n,bool idle) noexcept {
    // Sanity ceiling: 1 TiB/s per logical volume. Idle, NOT activity.
    return !rc && (status==PDH_CSTATUS_VALID_DATA || status==PDH_CSTATUS_NEW_DATA)
        && n>=0 && n<=(idle?100.:1099511627776.) ? n : -1;
}
struct Device {
    HANDLE h;
    explicit Device(LPCWSTR path):h(CreateFileW(path,0,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_EXISTING,0,nullptr)){}
    Device(const Device&)=delete;
    ~Device(){if(h!=INVALID_HANDLE_VALUE) CloseHandle(h);}
    template<class T> bool property(STORAGE_PROPERTY_ID id,T& out) const {
        STORAGE_PROPERTY_QUERY q{};q.PropertyId=id;
        DWORD n{};
        return DeviceIoControl(h,IOCTL_STORAGE_QUERY_PROPERTY,&q,sizeof(q),&out,sizeof(out),&n,nullptr)
            && n>=sizeof(STORAGE_DESCRIPTOR_HEADER) && out.Size<=n && out.Size>=sizeof(T);
    }
};
inline DWORD physical(int letter){
    wchar_t path[]=L"\\\\.\\C:";path[4]=wchar_t('A'+letter);
    wchar_t root[]={path[4],L':',L'\\',0};
    if(GetDriveTypeW(root)!=DRIVE_FIXED)return MAXDWORD;
    Device volume(path);
    VOLUME_DISK_EXTENTS e{};DWORD n{};
    if(!DeviceIoControl(volume.h,IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS,nullptr,0,&e,sizeof(e),&n,nullptr)
       || n<sizeof(e) || e.NumberOfDiskExtents!=1 || e.Extents[0].ExtentLength.QuadPart<=0)return MAXDWORD;
    return e.Extents[0].DiskNumber;
}
struct Identity {
    DWORD number=MAXDWORD;vsb::Product product{};bool ssd=false;
    bool operator==(const Identity&)const=default;
};
inline Identity describe(LPCWSTR name){
    wchar_t path[64];
    if(swprintf(path,64,L"\\\\.\\%ls",name)<0)return {};
    Device drive(path);
    STORAGE_DEVICE_NUMBER id{};DWORD n{};
    if(!DeviceIoControl(drive.h,IOCTL_STORAGE_GET_DEVICE_NUMBER,nullptr,0,&id,sizeof(id),&n,nullptr)
       || n<sizeof(id) || id.DeviceType!=FILE_DEVICE_DISK)return {};
    STORAGE_PROPERTY_QUERY q{};q.PropertyId=StorageDeviceProperty;
    struct { STORAGE_DEVICE_DESCRIPTOR d; BYTE extra[4096]; } buf{};
    auto& d=buf.d;
    if(!DeviceIoControl(drive.h,IOCTL_STORAGE_QUERY_PROPERTY,&q,sizeof(q),&buf,sizeof(buf),&n,nullptr)
        || n<sizeof(d) || d.Size>n || d.Size<sizeof(d))return {};
    Identity result{id.DeviceNumber};
    if(d.ProductIdOffset>=offsetof(STORAGE_DEVICE_DESCRIPTOR,RawDeviceProperties) && d.ProductIdOffset<d.Size){
        auto p=reinterpret_cast<const char*>(&buf)+d.ProductIdOffset;
        auto end=static_cast<const char*>(std::memchr(p,0,d.Size-d.ProductIdOffset));
        if(end)result.product=vsb::normalize(std::wstring(p,end));
    }
    DEVICE_SEEK_PENALTY_DESCRIPTOR seek{};
    DEVICE_TRIM_DESCRIPTOR trim{};
    result.ssd=d.BusType==BusTypeNvme && !d.RemovableMedia && drive.property(StorageDeviceSeekPenaltyProperty,seek)
        && !seek.IncursSeekPenalty && drive.property(StorageDeviceTrimProperty,trim) && trim.TrimEnabled;
    return result;
}
// Device links include the NT disk object (DRn), not just the recyclable number.
using Topology=std::map<DWORD,std::wstring>;
inline Topology topology(){
        Topology links;
        std::wstring names(65536,0);
        while(!QueryDosDeviceW(nullptr,names.data(),static_cast<DWORD>(names.size()))){
            if(GetLastError()!=ERROR_INSUFFICIENT_BUFFER || names.size()>=524288)return {};
            names.resize(names.size()*2);
        }
        for(auto p=names.data();*p;p+=wcslen(p)+1){
            if(_wcsnicmp(p,L"PhysicalDrive",13) || !p[13] || wcsspn(p+13,L"0123456789")!=wcslen(p+13))continue;
            auto number=wcstoul(p+13,nullptr,10);
            wchar_t target[512]{};
            if(number==MAXDWORD || links.size()>=64 || !QueryDosDeviceW(p,target,512) || !*target ||
               !links.emplace(number,target).second)return {};
        }
        return links;
}
struct Inventory {
    std::array<Identity,64> disks{};unsigned count{};bool complete=true;
    bool operator==(const Inventory&)const=default;
    static Inventory scan(const Topology& links){
        Inventory inv;
        for(auto& [number,target]:links){
            wchar_t name[40];swprintf(name,40,L"PhysicalDrive%lu",number);
            auto d=describe(name);
            if(d.number!=number){inv.complete=false;continue;}
            inv.disks[inv.count++]=d;
        }
        return inv;
    }
    bool contains(const vsb::Product& product) const {
        for(unsigned i=0;i<count;i++)if(disks[i].product==product)return true;
        return false;
    }
    Identity match(DWORD number) const {
        if(number==MAXDWORD)return {};
        Identity result;
        for(unsigned i=0;i<count;i++)if(disks[i].number==number){
            if(result.number!=MAXDWORD)return {};
            result=disks[i];
        }
        if(!complete || !result.ssd)result.product={};
        for(unsigned i=0;i<count;i++)if(!disks[i].product ||
            (disks[i].number!=number && disks[i].product==result.product))result.product={};
        return result;
    }
};
class InventoryCache {
    Topology previous;
    Inventory inventory;
    ULONGLONG start{};
public:
    bool changed{};
    template<class Scan> const Inventory& get(const Topology& links,ULONGLONG tick,Scan scan){
        changed=links!=previous;
        if(changed || tick-start>=30000){
            auto next=links.empty()?Inventory{}:scan(links);
            changed=changed || next!=inventory;
            previous=links;inventory=next;start=tick;
        }
        return inventory;
    }
};
enum Field {Idle,Read,Write,Verified,Thermal,SSD,Invalid};
struct Row {
    double io[3]{-1,-1,-1};bool ssd{};vsb::Product product{};vsb::Time after{};
    double thermal(const vsb::Cache& cache,vsb::Time wall,vsb::Time tick,const Inventory& inventory)const {
        if(!product || cache.write<=after)return -1;
        return cache.current(wall,tick).drive(product,inventory).value_or(-1);
    }
    bool verified()const{return io[0]>=0 && io[1]>=0 && io[2]>=0;}
};
struct Frame {std::array<Row,26> rows{};ULONGLONG tick{};Inventory inventory{};};
using Mask=unsigned;
inline bool covers(const Topology& links,const std::array<DWORD,26>& ids,Mask mask){
    for(unsigned i=0;i<ids.size();++i)
        if((mask&(1u<<i)) && ids[i]!=MAXDWORD && !links.contains(ids[i]))return false;
    return true;
}
class Poll {
    PDH_HQUERY query{};
    PDH_HCOUNTER counters[26][3]{};
    DWORD previous[26]{};
    InventoryCache inventory;
    vsb::Time after[26]{};
    ULONGLONG last{};
public:
    Poll()=default;Poll(const Poll&)=delete;
    ~Poll(){if(query)PdhCloseQuery(query);}
    Frame sample(Mask mask) noexcept try {
        Frame frame;frame.tick=GetTickCount64();
        auto links=topology();
        auto& inv=inventory.get(links,frame.tick,Inventory::scan);
        frame.inventory=inv;
        if(!query && PdhOpenQueryW(nullptr,0,&query))query=nullptr;
        constexpr LPCWSTR names[]={L"% Idle Time",L"Disk Read Bytes/sec",L"Disk Write Bytes/sec"};
        std::array<DWORD,26> ids{};
        for(int i=0;i<26;i++)if(mask&(1u<<i)){
            ids[i]=physical(i);
            auto d=inv.match(ids[i]);
            auto& row=frame.rows[i];
            if(inventory.changed || ids[i]!=previous[i])after[i]=vsb::wallTime();
            row.after=after[i];row.ssd=d.ssd;row.product=d.product;
            if(!query || ids[i]==MAXDWORD)continue;
            for(int j=0;j<3;j++)if(!counters[i][j]){
                wchar_t path[128];swprintf(path,128,L"\\LogicalDisk(%lc:)\\%ls",L'A'+i,names[j]);
                PDH_HCOUNTER h{};
                if(!PdhAddEnglishCounterW(query,path,0,&h))counters[i][j]=h;
            }
        }
        bool ok=query && !PdhCollectQueryData(query);
        if(links!=topology()){inventory={};last=0;return {};}
        if(!covers(links,ids,mask)){
            auto barrier=vsb::wallTime();
            for(int i=0;i<26;++i){frame.rows[i].product={};after[i]=barrier;}
        }
        for(int i=0;i<26;i++)if(mask&(1u<<i)){
            if(ok && last && !inventory.changed && frame.tick-last<3000 && ids[i]!=MAXDWORD && ids[i]==previous[i]){
                for(int j=0;j<3;j++)if(auto h=counters[i][j]){
                    PDH_FMT_COUNTERVALUE v{};
                    auto rc=PdhGetFormattedCounterValue(h,PDH_FMT_DOUBLE,nullptr,&v);
                    frame.rows[i].io[j]=checked(rc,v.CStatus,v.doubleValue,j==0);
                }
            }
            previous[i]=ids[i];
        }
        last=ok?frame.tick:0;
        return frame;
    } catch(...){inventory={};last=0;return {};}
};
}

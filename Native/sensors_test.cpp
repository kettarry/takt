#include "plugin.cpp"
#include <cassert>
using namespace takt::vsb;

static void checkDisks(){
    const auto product=normalize(L"Demo NVMe 1TB");
    Rows rows{{L"0",{L"S.M.A.R.T.: Demo NVMe 1TB (TEST0001) [C:]",L"Drive Temperature",L"42",L"42 °C",L""}},
              {L"10",{L"S.M.A.R.T.: Demo NVMe 2TB (TEST0002) [D:]",L"Drive Temperature",L"49",L"49 °C",L""}}};
    takt::disk::Inventory inv;
    assert(bindRows(rows).drive(product,inv)==42);
    inv.disks[0]={0,product,true};
    inv.disks[1]={1,normalize(L"Demo NVMe 1TB (HEATSINK)"),true};
    inv.count=2;
    auto check=[&](unsigned i,const Rows& input){
        auto disk=inv.match(i);
        assert(disk.ssd);
        takt::disk::Row row{};
        row.product=disk.product;
        return row.thermal(Cache{bindRows(input),10,20},10,12,inv);
    };
    Rows pair{{L"1",{L"S.M.A.R.T.: Demo NVMe 1TB (HEATSINK) [D:]",L"Drive Temperature",L"49",L"49 °C",L""}}};
    assert(check(1,pair)==49 && check(0,pair)==-1);
    pair[L"0"]=rows.at(L"0");
    assert(check(0,pair)==42 && check(1,pair)==49);
    inv.disks[1].product=normalize(L"Demo NVMe 1TB (Pro)");
    pair[L"1"].sensor=L"S.M.A.R.T.: Demo NVMe 1TB (Pro) [D:]";
    assert(check(0,pair)==42 && check(1,pair)==49);
    inv.disks[1].product=product;
    assert(check(0,pair)==-1 && check(1,pair)==-1);
    inv.disks[1].product=normalize(L"Demo NVMe 1TB Plus");
    assert(inv.match(0).product==product);
    assert(bindRows(rows).drive(normalize(L"Demo NVMe 2TB"),inv)==49);
    rows[L"3"]=rows.at(L"0");
    rows[L"3"].sensor=L"S.M.A.R.T.: Demo NVMe 1TB (TEST0003) [F:]";
    assert(!bindRows(rows).drive(product,inv));
    rows.erase(L"3");
    for(auto suffix:{L"",L" (C:)",L" (TEST0001)",L" [C:]"}){
        rows[L"0"].sensor=std::wstring(L"S.M.A.R.T.: Demo NVMe 1TB")+suffix;
        assert(bindRows(rows).drive(product,inv)==42);
    }
    for(auto suffix:{L" Plus [C:]",L" (Pro) [C:]",L" [C:] extra",L" [C]",L" [0:]"}){
        rows[L"0"].sensor=std::wstring(L"S.M.A.R.T.: Demo NVMe 1TB")+suffix;
        assert(!bindRows(rows).drive(product,inv));
    }
}
// Exercise the real Update path without starting driver or registry workers.
static std::wstring render(const Rows& rows,bool fresh=true){
    Measure m{};
    m.channel=&gpu;
    m.watching=true;
    wcscpy(gpu.latest.data(),L"1|id|NVIDIA Demo|25|50|800|60|900|1500|-|-");
    gadget.sensors={bindRows(rows),wallTime(),GetTickCount64()+(fresh?6000:0)};
    assert(Update(&m)==1);
    return GetString(&m);
}
static void graphics(){
    const auto group=L"dGPU [#0]: NVIDIA Demo: Vendor edition";
    Rows rows{{L"2",{group,L"GPU Hot Spot Temperature",L"63,5",L"63,5 °C",L""}},
              {L"10",{group,L"GPU Fan1",L"0",L"0 RPM",L""}},
              {L"1",{group,L"GPU Fan2",L"1100",L"1,100 RPM",L""}},
              {L"3",{group,L"GPU Fan1",L"70",L"70 %",L""}}};
    const std::wstring p=L"1|id|NVIDIA Demo|25|50|800|60|900|1500|";
    assert(render(rows)==p+L"63.5|550");
    rows[L"3"].raw=L"?";
    rows[L"3"].unit=L"%";
    assert(render(rows)==p+L"63.5|550");
    for(auto invalid:{L"GPU Fan0",L"GPU Fan10",L"GPU Fan #"}){
        rows[L"99"]={group,invalid,L"1200",L"1200 RPM",L""};
        assert(render(rows)==p+L"63.5|-");
        rows.erase(L"99");
    }
    assert(render(rows,false)==p+L"-|-");
    rows[L"4"]=rows.at(L"2");
    assert(render(rows)==p+L"-|550");
    rows.erase(L"4");
    rows[L"1"].raw=L"?";
    assert(render(rows)==p+L"63.5|-");
    rows.erase(L"1");
    assert(render(rows)==p+L"63.5|0");
    rows[L"4"]=rows.at(L"10");
    assert(render(rows)==p+L"63.5|-");
    rows[L"4"].sensor=L"dGPU [#1]: NVIDIA Demo: Vendor edition";
    assert(render(rows)==p+L"-|-");
    rows.erase(L"4");
    for(auto& [id,r]:rows)r.sensor=L"GPU [#0]: NVIDIA Demo Plus";
    assert(render(rows)==p+L"-|-");
    rows.clear();rows[L"0"]={group,L"GPU Fan",L"25",L"25 %",L""};
    assert(render(rows)==p+L"-|-");
    rows[L"1"]={group,L"GPU Fan 2",L"444",L"444 RPM",L""};
    assert(render(rows)==p+L"-|-");
    rows[L"2"]={group,L"GPU Fan 1",L"888",L"888 RPM",L""};
    assert(render(rows)==p+L"-|666");
    rows.erase(L"1");
    rows[L"2"].label=L"GPU Fan #";
    assert(render(rows)==p+L"-|-");
    rows[L"2"].label=L"GPU Fan #1";
    assert(render(rows)==p+L"-|888");
}
static void processor(){
    const auto group=L"CPU [#0]: Demo";
    Rows rows{{L"7",{group,L"Core Ratios",L"42",L"42 x",L""}},
              {L"2",{L"CPU [#0]: Demo: DTS",L"CPU Package",L"51",L"51 °C",L""}},
              {L"4",{L"CPU [#0]: Demo: Enhanced",L"CPU Package Power",L"64.2",L"64.2 W",L""}}};
    auto frame=[&]{
        std::array<wchar_t,128> value{};
        wcscpy(value.data(),L"1|-|-|-|2|P:0,E:5");
        merge(value,bindRows(rows));
        return std::wstring(value.data());
    };
    assert(frame()==L"1|51|-|64.2|2|P:0,E:5");
    rows[L"3"]={group,L"Average Effective Clock",L"1450.6",L"1,450.6 MHz",L""};
    assert(frame()==L"1|51|1450.6|64.2|2|P:0,E:5");
}
int main(){checkDisks();graphics();processor();}

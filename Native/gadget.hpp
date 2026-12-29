#pragma once
#include <windows.h>
#include <charconv>
#include <map>
#include <optional>
#include <string>
#include <string_view>

namespace takt::vsb {
using Text=std::wstring_view;
using Reading=std::optional<double>;
struct Row { std::wstring sensor,label,raw,value,unit; };
using Rows=std::map<std::wstring,Row>;
enum class Choice { Auto,Dts,Enhanced,None };
inline constexpr Text smart=L"S.M.A.R.T.: ";
// Plain, bounded snapshots: copying under the plugin lock must not allocate.
struct Product {
    char key[96]{};
    bool operator==(const Product&) const=default;
    explicit operator bool() const {return key[0]!=0;}
};
inline Product normalize(Text s){
    Product out;size_t n=0;bool space=false;
    for(auto c:s){
        if(c==L' ' || c==L'\t' || c==0xa0 || c==0x202f){space=n!=0;continue;}
        if(c<33 || c>126 || n+space>=sizeof(out.key)-1)return {};
        if(space)out.key[n++]=' ';
        space=false;
        out.key[n++]=char(c>=L'a' && c<=L'z'?c-32:c);
    }
    return out;
}
struct Fields {
    struct Drive { Product full,product; Reading value; } drives[64]{};
    unsigned count{};
    template<class Inventory> Reading drive(const Product& product,const Inventory& inventory) const {
        if(!product)return {};
        const Drive* found=nullptr;
        for(unsigned i=0;i<count;++i){
            const auto& d=drives[i];
            // A parenthesized suffix may be part of a Windows SKU, not a token.
            if(d.full!=product && (d.product!=product || inventory.contains(d.full)))continue;
            if(found)return {};
            found=&d;
        }
        return found?found->value:Reading{};
    }
    Reading dts,enhanced,power,clock;
    Product gpuModel{};
    Reading hotSpot,meanRpm;
    unsigned nd{},ne{},np{},nc{};
    Reading temperature(Choice which=Choice::Auto) const {
        if(which==Choice::Auto && nd+ne==1) which=nd?Choice::Dts:Choice::Enhanced;
        if(which==Choice::Dts) return dts;
        if(which==Choice::Enhanced) return enhanced;
        return {};
    }
};
inline Text trim(Text s){
    constexpr Text spaces=L" \t\u00a0\u202f";
    auto first=s.find_first_not_of(spaces);
    return first==Text::npos?Text{}:s.substr(first,s.find_last_not_of(spaces)-first+1);
}
inline Reading parse(const Row& r,Text expected,double limit){
    auto unit=trim(r.unit),display=trim(r.value),raw=trim(r.raw);
    if(!display.empty()) {
        auto split=display.find_first_not_of(L"+0123456789., \t\u00a0\u202f");
        if(split==0 || display.find_first_of(L"0123456789")==Text::npos) return {};
        if(split!=Text::npos){
            auto suffix=display.substr(split);
            if(!unit.empty() && suffix!=unit) return {};
            unit=suffix;
        }
    }
    if(unit!=expected || raw.empty()) return {};
    if(raw.front()==L'+') raw.remove_prefix(1);
    if(raw.empty() || raw.size()>32 || raw.find_first_not_of(L"0123456789.,")!=Text::npos ||
       raw.front()<L'0' || raw.back()<L'0') return {};
    char buf[32];
    for(size_t i=0;i<raw.size();++i) buf[i]=raw[i]==L','?'.':static_cast<char>(raw[i]);
    double n{};
    auto end=buf+raw.size();
    auto p=std::from_chars(buf,end,n,std::chars_format::fixed);
    if(p.ec!=std::errc{} || p.ptr!=end || n>limit) return {};
    return n;
}
inline Text gpuName(Text group){
    if(group.starts_with(L"dGPU [#"))group.remove_prefix(1);
    if(!group.starts_with(L"GPU [#"))return {};
    group.remove_prefix(6);
    auto end=group.find_first_not_of(L"0123456789");
    if(!end || end==Text::npos || !group.substr(end).starts_with(L"]: NVIDIA "))return {};
    group.remove_prefix(end+3);
    return group.substr(0,group.find(L": "));
}
// Only one exported NVIDIA group can augment the single NVML adapter.
// Fan percentages can share an RPM label, but are never tachometers.
inline void bindGraphics(const Rows& rows,Fields& f){
    Text selected;
    Reading hot;
    unsigned hotCount=0,mask=0,count=0;
    bool invalid=false;
    double sum=0;
    for(auto& [id,r]:rows){
        auto group=trim(r.sensor);
        if(gpuName(group).empty())continue;
        if(!selected.empty() && group!=selected)return;
        selected=group;
        auto label=trim(r.label);
        if(label==L"GPU Hot Spot Temperature"){
            ++hotCount;
            hot=parse(r,L"°C",200);
        }
        if(!label.starts_with(L"GPU Fan"))continue;
        auto unit=trim(r.unit);
        if(unit==L"%" || (unit.empty() && trim(r.value).ends_with(L'%')))continue;
        auto suffix=trim(label.substr(7));
        if(!suffix.empty()){
            if(suffix.starts_with(L'#'))suffix.remove_prefix(1);
            if(suffix.size()!=1 || suffix.front()<L'1' || suffix.front()>L'9'){
                invalid=true;continue;
            }
        }
        auto rpm=parse(r,L"RPM",99999);
        unsigned bit=1u<<(suffix.empty()?0:suffix.front()-L'1');
        if(!rpm || (mask&bit)){invalid=true;continue;}
        mask|=bit;
        ++count;
        sum+=*rpm;
    }
    f.gpuModel=normalize(gpuName(selected));
    if(hotCount==1)f.hotSpot=hot;
    if(count && !invalid && mask==(1u<<count)-1)f.meanRpm=sum/count;
}
inline Fields bindRows(const Rows& rows){
    Fields f;
    bindGraphics(rows,f);
    Text groups[64]{};bool seen[64]{},overflow=false;
    for(auto& [index,r]:rows){
        Text group=trim(r.sensor),label=trim(r.label);
        if(group.starts_with(smart)) {
            group.remove_prefix(smart.size());
            auto name=group;
            // Gadget can append both an opaque token and a volume tag.
            // Windows extents, not this presentation suffix, select the disk.
            if(name.size()>5 && name.ends_with(L":]") && name.substr(name.size()-5,2)==L" [" &&
               name[name.size()-3]>=L'A' && name[name.size()-3]<=L'Z')
                name.remove_suffix(5);
            auto full=normalize(name);
            auto pos=name.rfind(L" (");
            if(pos!=Text::npos && name.ends_with(L')')){
                auto tail=name.substr(pos+2,name.size()-pos-3);
                // Only a terminal mount tag or opaque device token; never use it as identity.
                if((tail.size()==2 && tail[0]>=L'A' && tail[0]<=L'Z' && tail[1]==L':') ||
                   (tail.size()>=8 && tail.find_first_not_of(L"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_")==Text::npos))
                    name=name.substr(0,pos);
            }
            auto product=normalize(name);
            if(!product)continue;
            unsigned i=0;
            while(i<f.count && groups[i]!=group)++i;
            if(i==64){overflow=true;continue;}
            auto& d=f.drives[i];
            if(i==f.count){++f.count;groups[i]=group;d.full=full;d.product=product;}
            if(label==L"Drive Temperature"){
                d.value=seen[i]?Reading{}:parse(r,L"°C",150);
                seen[i]=true;
            }
            continue;
        }
        if(!group.starts_with(L"CPU [#0]: ") && !group.starts_with(L"ЦП [#0]: ")) continue;
        group.remove_prefix(group.find(L": ")+2);
        auto pos=group.find(L": ");
        if(group.empty() || !pos) continue;
        auto kind=pos==Text::npos?Text{}:group.substr(pos+2);
        auto once=[&](Reading& field,unsigned& count,Text unit,Text alt,double limit){
            // Count identities before validating raw: a broken twin is still ambiguous.
            if(++count!=1) {field.reset();return;}
            field=parse(r,unit,limit);
            if(!field && unit!=alt) field=parse(r,alt,limit);
        };
        if(label==L"CPU Package" || label==L"Пакет ЦП" || label==L"ЦП пакет") {
            if(kind==L"DTS") once(f.dts,f.nd,L"°C",L"°С",200);
            if(kind==L"Enhanced" || kind==L"Расширенный") once(f.enhanced,f.ne,L"°C",L"°С",200);
        }
        if((kind==L"Enhanced" || kind==L"Расширенный") &&
           (label==L"CPU Package Power" || label==L"Мощность пакета ЦП" || label==L"Энергопотребление пакета ЦП"))
            once(f.power,f.np,L"W",L"Вт",99999);
        if(pos==Text::npos && (label==L"Average Effective Clock" || label==L"Средняя эффективная частота"))
            once(f.clock,f.nc,L"MHz",L"МГц",99999);
    }
    if(overflow)f.count=0;
    return f;
}
}

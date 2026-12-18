#pragma once
#include "gadget.hpp"
namespace takt::vsb {
using Time=ULONGLONG;
constexpr Time period=2000, ttl=3*period, ms=10000;
struct Stamp { Time write{}; DWORD count{}; bool operator==(const Stamp&) const=default; };
struct Export { Time write{}; Fields fields{}; };
inline Export consistent(Stamp a,Stamp b,const Rows& rows){
    if(!a.count || !a.write || a!=b) return {};
    return {a.write,bindRows(rows)};
}
struct Cache {
    Fields fields{};
    Time write{},expires{};
    Fields current(Time wall,Time tick) const noexcept {
        return tick<expires && wall>=write && wall-write<ttl*ms ? fields : Fields{};
    }
};
class Tracker {
    Time previous{},expires{};
public:
    Cache observe(Export e,Time wall,Time tick) noexcept {
        if(!e.write || wall<e.write || wall-e.write>=ttl*ms){previous=expires=0;return {};}
        // First observation is only a baseline, including after disappearance.
        if(!previous || e.write<previous) expires=0;
        else if(e.write>previous) expires=tick+ttl-(wall-e.write+ms-1)/ms;
        previous=e.write;
        if(tick>=expires) return {};
        return {e.fields,e.write,expires};
    }
};
}

#pragma once
#include <charconv>
#include <cmath>
#include <cstdint>
#include <limits>
#include <optional>
#include <string>
#include <string_view>

namespace takt {
using Channel = std::optional<double>;
struct Frame {
    std::int64_t ts{}; // UTC Unix seconds at poll, never at render
    std::string key, model;
    Channel load, temp, clock, watts, used, total;
};
inline bool safeModel(std::string_view s) {
    if (s.empty() || s.size()>127 || s.find_first_of("|[]#%")!=s.npos) return false;
    for (unsigned char c : s) if (c<32 || c>126) return false;
    return true;
}
inline std::string serialize(const Frame& f) {
    constexpr std::string_view first="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_";
    if (f.ts<0 || f.ts>9007199254740991LL || f.key.empty() || f.key.size()>96 ||
        first.find(f.key.front())==first.npos || !safeModel(f.model)) return {};
    for (char c : f.key) if (first.find(c)==first.npos && c!='.' && c!='-' && c!=':') return {};
    std::string s=std::to_string(f.ts)+"|"+f.key+"|"+f.model;
    auto append=[&](Channel n, double max) {
        s+='|';
        if (!n || !std::isfinite(*n) || *n<0 || *n>max) { s+='-'; return; }
        char buf[352];
        auto r=std::to_chars(buf,buf+sizeof buf,*n==0 ? 0.0 : *n,std::chars_format::fixed);
        if (r.ec==std::errc{}) s.append(buf,r.ptr); else s+='-';
    };
    append(f.load,100); append(f.temp,200); append(f.clock,99999); append(f.watts,99999);
    if (f.used && f.total && *f.total>0 && *f.total<=16777216 && *f.used>=0 && *f.used<=*f.total) {
        append(f.used,16777216); append(f.total,16777216);
    } else s+="|-|-";
    return s+"|-|-"; // Optional Gadget channels join at Update, not in NVML.
}
}

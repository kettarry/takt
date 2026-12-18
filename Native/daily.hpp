#pragma once
#include <cstdint>
namespace daily {
using U=std::uint64_t;
struct Point {
    unsigned date,ms;
    U tick,in,out;
};
constexpr unsigned tomorrow(unsigned date)noexcept{
    constexpr unsigned days[]={0,31,28,31,30,31,30,31,31,30,31,30,31};
    unsigned y=date/10000,m=date/100%100,d=date%100;
    if(!m || m>12)return 0;
    unsigned limit=days[m]+(m==2 && y%4==0 && (y%100!=0 || y%400==0));
    return d<limit?date+1:m==12?(y+1)*10000+101:y*10000+(m+1)*100+1;
}
struct Day {
    Point last{};
    U rx{},tx{};
    bool active{},full{};
    unsigned state()const noexcept{return active?(full?1:2):0;}
    void gap()noexcept{active=full=false;}
    void accept(Point p)noexcept{
        if(p.date!=last.date){
            // Never distribute a crossing delta. Only a boundary sample or
            // provably zero traffic across a continuous rollover covers it.
            bool continuous=active && p.date==tomorrow(last.date) && p.tick-last.tick<3000 &&
                86400000-last.ms+p.ms<3000 && p.in==last.in && p.out==last.out;
            full=(!p.ms && !last.date) || continuous;
            rx=tx=0;
        }else if(active){
            U a=p.in-last.in,b=p.out-last.out;
            if(p.ms<last.ms || p.ms-last.ms>=3000 || p.tick-last.tick>=3000 ||
               p.in<last.in || p.out<last.out || a>UINT64_MAX-rx || b>UINT64_MAX-tx)full=false;
            else {rx+=a;tx+=b;}
        }
        active=true;last=p;
    }
};
}

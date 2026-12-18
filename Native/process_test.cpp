#include "processes.hpp"
#include <cassert>
using namespace takt::proc;
int main(){
    Rows old;
    old[1].start=10;old[1].ticks=50;
    Row r;r.start=11;r.ticks=150;
    assert(!delta(r,old,1,100) && r.cpu<0);
    r.start=10;assert(!delta(r,old,1,30000001));
    assert(delta(r,old,1,100) && r.cpu==100);
    r.ticks=50;assert(delta(r,old,1,100) && r.cpu==0);
    assert(clean(L"Тест|,[]#%\"(1)\n")==L"Тест｜，［］＃％″(1)�");
    Rows rows;
    for(int i=1;i<=200;i++){
        auto& a=rows[i];a.name=clean(Text(300,L'Я'));a.start=10;
        a.key=to_wstring(i)+L":10";a.ram=i<=6?1:0;
        a.cpu=i>6 && i<=12?240:0;
        a.gpu=i>12 && i<=18?50:-1;
    }
    auto s=encode(rows,100,24,L"A:1");
    assert(s.size()<8192 && std::count(s.begin(),s.end(),L'|')==20);
    for(int i=1;i<=18;i++)assert(s.find(L"|"+to_wstring(i)+L",10,")!=s.npos);
    assert(encode(rows,100,24,L"-").find(L"|13,")==s.npos);
    auto one=bindCard(10,2);
    assert(!bindCard(0,1) && !bindCard(10,3) && !bindCard(10,0));
    assert(one && one->phys==1);
    Engines e;
    e.add(*one,L"pid_1_luid_0x00000000_0x0000000A_phys_1_eng_2_engtype_Copy",20);
    e.add(*one,L"pid_1_luid_0x00000000_0x0000000a_phys_1_eng_3_engtype_3D",30);
    e.add(*one,L"pid_1_luid_0x00000000_0x0000000a_phys_0_eng_4_engtype_3D",97);
    e.add(*one,L"pid_1_luid_0x00000001_0x0000000a_phys_1_eng_4_engtype_3D",98);
    e.add(*one,L"pid_1_luid_0x00000000_0x0000000a_phys_11_eng_4_engtype_3D",99);
    e.apply(1,r);assert(r.gpu==30 && r.engine==3);
    Row z;e.apply(2,z);assert(z.gpu<0);
    e.add(*one,L"pid_2_luid_0x00000000_0x0000000a_phys_1_eng_3_engtype_3D",0);
    e.apply(2,z);assert(z.gpu==0);
}

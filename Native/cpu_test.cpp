#include "cpu.hpp"
#include <cassert>
#include <cmath>
using namespace takt;
int main() {
    Cores cores{{{64},0},{{0,1},1}};
    assert(normalize(cores,3) && cores.front().slots.front()==0);
    assert(!normalize(cores,4));
    auto bad=cores;bad[1].slots={1};assert(!normalize(bad,3));
    Values values;
    add(values,L"0,0",0,0);add(values,L"0,1",1,75);add(values,L"1,0",0,100);
    add(values,L"0,_Total",0,100);add(values,L"0,64",0,99);
    assert(frame(1,cores,values,false)=="1|-|-|-|2|N:37.5,N:100.0");
    assert(frame(1,cores,values,true)=="1|-|-|-|2|P:37.5,E:100.0");
    Cores other;
    for(unsigned i=0;i<14;++i) other.push_back({{i},i<8?2u:7u});
    assert(normalize(other,14));
    auto hybrid=frame(1,other,{},true);
    assert(std::count(hybrid.begin(),hybrid.end(),'P')==6 && std::count(hybrid.begin(),hybrid.end(),'E')==8);
    auto unknown=frame(1,other,{},false);
    assert(std::count(unknown.begin(),unknown.end(),'N')==14);
    other.front().efficiency=4;
    assert(frame(1,other,{},true)==unknown);
    for(auto& c:other) c.efficiency=1;
    assert(frame(1,other,{},true)==unknown);
    add(values,L"0,0",0,0);assert(frame(2,cores,values,false)=="2|-|-|-|2|N:-,N:100.0");
    values.clear();add(values,L"0,0",0,50);add(values,L"1,0",2,12);
    assert(frame(3,cores,values,false)=="3|-|-|-|2|N:-,N:-");
    for(double n:{-1.,101.,double(NAN),double(INFINITY)}) {
        values.clear();add(values,L"1,0",0,n);assert(frame(3,cores,values,false)=="3|-|-|-|2|N:-,N:-");
    }
    puts("CPU groups, SMT, missing, duplicate, status, range OK");
}

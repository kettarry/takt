// Deterministic interleaving of publication and the actual Update entry point.
#include "plugin.cpp"
#include <cassert>
int main(){
    page::Sum sum;
    auto sample=[&](DWORD bytes=4096){return sum.finish(true,bytes,500);};
    assert(sample().state==1 && sample().used==-1 && sample().size==-1);
    assert(sum.finish(false,4096,500).state==0);
    ENUM_PAGE_FILE_INFORMATION row{};row.cb=sizeof(row);row.TotalSize=256;row.PeakUsage=200;
    assert(sum.add(&sum,&row,nullptr));
    assert(sample().state==2 && sample().used==0 && sample().size==1);
    row.TotalSize=512;row.TotalInUse=129;
    assert(sum.add(&sum,&row,nullptr));
    assert(sample().size==3 && sample().used==129./256);
    assert(sample(65536).size==48 && sample(65536).used==129./16);
    assert(sample(0).state==0 && sum.finish(false,4096,500).used==-1);
    assert(sample().current(10499).state==2 && !sample().current(10500).state);
    row.TotalInUse=513;assert(!sum.add(&sum,&row,nullptr) && !sample().state);
    sum={};row.TotalSize=0;row.TotalInUse=0;
    assert(!sum.add(&sum,&row,nullptr) && !sample().state);
    sum={};row.TotalSize=0xffffffffu;
    for(int i=0;i<2;i++)assert(sum.add(&sum,&row,nullptr));
    assert(sample().size==8589934590./256);
    Measure a[6];
    for(int i=0;i<6;i++){
        a[i].channel=&pages;a[i].field=page::Field(i%3);a[i].skin=&a[i/3];
        a[i].next=listeners;listeners=&a[i];
    }
    auto value=[&](int i){return Update(&a[i]);};
    published={2,0,10,GetTickCount64()};assert(value(0)==2);
    published={2,11,20,GetTickCount64()};assert(value(3)==2 && value(1)==0);
    published={};assert(value(2)==10 && value(4)==11 && value(5)==20);
    assert(value(0)==0 && value(1)==-1 && value(2)==-1);
    published={2,8,90,GetTickCount64()-page::ttl};
    assert(value(0)==0 && value(1)==-1 && value(2)==-1);
    published={2,8,90,GetTickCount64()};
    assert(value(0)==2 && value(1)==8 && value(2)==90);
    // Without another State update the old numbers must not be replayed.
    assert(value(1)==-1 && value(2)==-1);
    puts("PageFile sums, faults, TTL, recovery, split publication, skins OK");
}

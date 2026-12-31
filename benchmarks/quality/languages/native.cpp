#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <vector>
using U=std::uint64_t;
using W=std::uint32_t;
static W value(U i,U n,U mode){
    if(mode==1)return W(i%16);
    if(mode==2)return W(i);
    if(mode==3)return W(n-i);
    return W((i*2654435761ULL)^((i+17)*2246822519ULL));
}
static U ns(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
static volatile U sink;
__attribute__((noinline)) static void rows(const std::vector<W>&a,std::vector<U>&y,size_t n){
    if(!n||a.size()%n||y.size()!=a.size()/n)std::abort();
    for(size_t i=0;i<y.size();++i)y[i]=std::accumulate(a.begin()+i*n,a.begin()+(i+1)*n,U(0));
}
template<class T>static void print(const char* op,U n,U mode,U time,const std::vector<T>&a){
    std::cout<<op<<','<<n<<','<<mode<<','<<time;
    for(auto v:a)std::cout<<','<<v;
    std::cout<<'\n';
}
int main(){
    std::ios::sync_with_stdio(false);
    for(U n:{4,8,16,64,256,4096}){
        std::vector<W>a(65536);std::vector<U>y(65536/n);U elapsed=0;
        for(U i=0;i<a.size();++i)a[i]=value(i,a.size(),0);
        for(U r=0;r<9;++r){a[0]=value(0,a.size(),0)^W(r);auto t=ns();rows(a,y,n);elapsed+=ns()-t;sink=y[r%y.size()];}
        print("row",n,0,elapsed,y);
    }
    for(U n:{256,16384})for(U mode=0;mode<4;mode++){
        std::vector<W>input(n),a;U elapsed=0;
        for(U i=0;i<n;++i)input[i]=value(i,n,mode);
        for(U r=0;r<9;++r){a=input;auto t=ns();std::sort(a.begin(),a.end());elapsed+=ns()-t;sink=a[r%n];}
        print("sort",n,mode,elapsed,a);
    }
}

/* Optimized C comparator: same full-range unsigned data, exact checked shape
   and prefix bound, stable radix sort with an already-sorted fast path and an optional adaptive descending/skipped-lane path.
   The timed region includes algorithm scratch allocation, excludes input copies. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <stdbool.h>
static uint64_t ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec;
}
static uint32_t value(uint64_t i,uint64_t n,uint64_t mode) {
    if(mode==1)return (uint32_t)(i%16);
    if(mode==2)return (uint32_t)i;
    if(mode==3)return (uint32_t)(n-i);
    return (uint32_t)((i*UINT64_C(2654435761))^((i+17)*UINT64_C(2246822519)));
}
__attribute__((noinline))
static bool rows(size_t m,size_t n,const uint32_t *restrict a,size_t len,uint64_t *restrict y,size_t count) {
    if (n>UINT64_C(4294967297)||m>count||(n&&m>len/n))return false;
    for(size_t i=0;i<m;i++){
        uint64_t sum=0;
        for(size_t j=0;j<n;j++)sum+=a[i*n+j];
        y[i]=sum;
    }
    return true;
}
__attribute__((noinline))
static void radix(uint32_t *a,size_t n) {
    size_t i=1;
#ifdef ADAPTIVE_RADIX
    if(n<2)return;
    while(i<n&&a[i-1]==a[i])i++;
    if(i==n)return;
    bool ascending=a[i-1]<a[i];
    for(i++;i<n;i++){
        if(ascending ? a[i-1]>a[i] : a[i-1]<a[i])break;
    }
    if(i==n){
        if(!ascending)for(i=0;i<n/2;i++){uint32_t x=a[i];a[i]=a[n-1-i];a[n-1-i]=x;}
        return;
    }
    uint32_t varies=0;
    for(i=1;i<n;i++)varies|=a[i]^a[0];
#else
    while(i<n&&a[i-1]<=a[i])i++;
    if(i==n||n<2)return;
#endif
    if(n>SIZE_MAX/sizeof(*a))abort();
    uint32_t *tmp=malloc(n*sizeof(*tmp));if(!tmp)abort();
    uint32_t *src=a,*dst=tmp;
    for(unsigned shift=0;shift<32;shift+=8){
#ifdef ADAPTIVE_RADIX
        if(((varies>>shift)&255)==0)continue;
#endif
        size_t count[256]={0},offset[256];
        for(i=0;i<n;i++)count[(src[i]>>shift)&255]++;
        size_t p=0;
        for(i=0;i<256;i++){offset[i]=p;p+=count[i];}
        for(i=0;i<n;i++){uint32_t v=src[i];dst[offset[(v>>shift)&255]++]=v;}
        uint32_t *swap=src;src=dst;dst=swap;
    }
    /* Four passes leave the result in a; skipped lanes may not. */
#ifdef ADAPTIVE_RADIX
    if(src!=a)memcpy(a,src,n*sizeof(*a));
#endif
    free(tmp);
}
static volatile uint64_t result_sink;
int main(void) {
    const size_t total=65536, widths[]={4,8,16,64,256,4096},sizes[]={256,16384};
    for(size_t k=0;k<sizeof(widths)/sizeof(*widths);k++){
        size_t n=widths[k],m=total/n;uint64_t elapsed=0;
        uint32_t *a=malloc(total*sizeof(*a));uint64_t *y=malloc(m*sizeof(*y));
        if(!a||!y)abort();
        for(size_t i=0;i<total;i++)a[i]=value(i,total,0);
        for(uint32_t r=0;r<9;r++){
            a[0]=value(0,total,0)^r;
            uint64_t t=ns();if(!rows(m,n,a,total,y,m))abort();elapsed+=ns()-t;result_sink=y[r%m];
        }
        printf("row,%zu,0,%" PRIu64,n,elapsed);
        for(size_t i=0;i<m;i++)printf(",%" PRIu64,y[i]);
        puts("");free(y);free(a);
    }
    for(size_t k=0;k<sizeof(sizes)/sizeof(*sizes);k++)for(uint64_t mode=0;mode<4;mode++){
        size_t n=sizes[k];uint64_t elapsed=0;
        uint32_t *input=malloc(n*sizeof(*input)),*a=malloc(n*sizeof(*a));
        if(!input||!a)abort();
        for(size_t i=0;i<n;i++)input[i]=value(i,n,mode);
        for(size_t r=0;r<9;r++){
            memcpy(a,input,n*sizeof(*a));uint64_t t=ns();radix(a,n);elapsed+=ns()-t;result_sink=a[r%n];
        }
        printf("sort,%zu,%" PRIu64 ",%" PRIu64,n,mode,elapsed);
        for(size_t i=0;i<n;i++)printf(",%" PRIu32,a[i]);
        puts("");free(input);free(a);
    }
    return 0;
}

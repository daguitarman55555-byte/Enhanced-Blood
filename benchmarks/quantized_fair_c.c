/* Equivalent C baseline: exact int8 products and i32 accumulation for the tested n<=4096. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <assert.h>
#include <omp.h>
static uint64_t ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC,&ts)) abort();
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + ts.tv_nsec;
}
__attribute__((noinline))
static void gemv_par(size_t m,size_t n,const int8_t *restrict a,const int8_t *restrict x,int64_t *restrict y) {
#pragma omp parallel for schedule(static)
    for(size_t i=0;i<m;i++){
        int32_t sum=0;
        for(size_t j=0;j<n;j++) sum+=(int32_t)a[i*n+j]*(int32_t)x[j];
        y[i]=sum;
    }
}
__attribute__((noinline))
static void gemv(size_t m,size_t n,const int8_t *restrict a,const int8_t *restrict x,int64_t *restrict y) {
    for(size_t i=0;i<m;i++){
        int32_t sum=0;
        for(size_t j=0;j<n;j++) sum+=(int32_t)a[i*n+j]*(int32_t)x[j];
        y[i]=sum;
    }
}
int main(void) {
    const size_t shapes[][2]={{128,512},{1024,4096},{4096,4096}};
    for(size_t s=0;s<3;s++){
        size_t m=shapes[s][0],n=shapes[s][1];
        int8_t *a=malloc(m*n),*x=malloc(n);
        int64_t *y=malloc(m*sizeof *y), *yp=malloc(m*sizeof *yp);
        assert(a&&x&&y&&yp);
        for(size_t i=0;i<m*n;i++)a[i]=(int8_t)((int)((i*19+i/256*37+i/65536*53)%256)-128);
        for(size_t i=0;i<n;i++)x[i]=(int8_t)((int)((i*71+i/256*23)%256)-128);
        uint64_t best[2]={UINT64_MAX,UINT64_MAX};
        for(size_t r=0;r<9;r++) for(int p=0;p<2;p++){
            uint64_t t=ns();if(p)gemv_par(m,n,a,x,yp);else gemv(m,n,a,x,y);
            __asm__ volatile("" : : "r"(y), "r"(yp) : "memory");
            uint64_t el=ns()-t;if(el<best[p])best[p]=el;
        }
        int64_t checksum=0;
        for(size_t i=0;i<m;i++){
            int64_t ref=0;for(size_t j=0;j<n;j++)ref+=(int64_t)a[i*n+j]*x[j];
            assert(ref==y[i] && ref==yp[i]);checksum+=y[i];
        }
        printf("%zu,%zu,%" PRIu64 ",%" PRIu64 ",%d,%" PRId64 "\n",m,n,best[0],best[1],omp_get_max_threads(),checksum);
        free(a);free(x);free(y);free(yp);
    }
}

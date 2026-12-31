/* Exact same valid-input workload as loop_ranges.blood. No fast-math, no FMA contraction.
   C is not bounds checked; this comparison is for valid input only. */
#include <stdint.h>
#include <inttypes.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <assert.h>
static uint64_t ns(void){struct timespec t;assert(clock_gettime(CLOCK_MONOTONIC,&t)==0);return (uint64_t)t.tv_sec*1000000000u+t.tv_nsec;}
static double *wave(size_t n){double *a=malloc(n*sizeof *a);assert(a);for(size_t i=0;i<n;i++)a[i]=(double)(i*37%101)*0.01;return a;}
static uint64_t mark(const double *a,size_t n){uint64_t h=UINT64_C(14695981039346656037);for(size_t i=0;i<n;i++){uint64_t bits;memcpy(&bits,a+i,sizeof bits);h=(h^bits)*UINT64_C(1099511628211);}return h;}
__attribute__((noinline)) static void heat(const double *restrict a,double *restrict b,size_t w,size_t h,double k){
    for(size_t y=1;y<h-1;y++)for(size_t x=1;x<w-1;x++){
        size_t i=y*w+x;double v=a[i];b[i]=v+k*(a[i-1]+a[i+1]+a[(y-1)*w+x]+a[(y+1)*w+x]-4.0*v);
    }
}
__attribute__((noinline)) static void butterflies(double *restrict re,double *restrict im,const double *restrict wr,const double *restrict wi,size_t n,size_t half){
    for(size_t at=0;at<n;at+=2*half)for(size_t j=0;j<half;j++){
        double xr=re[at+half+j],xi=im[at+half+j],tr=xr*wr[j]-xi*wi[j],ti=xr*wi[j]+xi*wr[j],ur=re[at+j],ui=im[at+j];
        re[at+j]=0.5*(ur+tr);im[at+j]=0.5*(ui+ti);re[at+half+j]=0.5*(ur-tr);im[at+half+j]=0.5*(ui-ti);
    }
}
__attribute__((noinline)) static void row_sums(const uint32_t *restrict m,uint64_t *restrict y,size_t w,size_t h){
    for(size_t i=0;i<h;i++){uint64_t s=0;for(size_t j=0;j<w;j++)s+=m[i*w+j];y[i]=s;}
}
static void update(uint64_t *best,uint64_t t,size_t total){uint64_t dt=(ns()-t)*1000/(8*total);if(dt<*best)*best=dt;}
int main(void){const size_t total=65536,shapes[]={4,8,16,32,64,256,4096};
    for(size_t s=0;s<sizeof(shapes)/sizeof(*shapes);s++){
        size_t n=shapes[s],w=n+2,h=total/n+2;
        uint64_t best[]={UINT64_MAX,UINT64_MAX,UINT64_MAX},fingerprint=0;
        for(int r=0;r<15;r++){
            double *a=wave(w*h),*b=wave(w*h);uint64_t t=ns();
            for(int i=0;i<4;i++){heat(a,b,w,h,0.1);heat(b,a,w,h,0.1);__asm__ volatile(""::"r"(a),"r"(b):"memory");}
            update(best,t,total);uint64_t m0=mark(a,w*h);free(a);free(b);
            double *re=wave(2*total),*im=wave(2*total),*wr=wave(n),*wi=wave(n);t=ns();
            for(int i=0;i<8;i++){butterflies(re,im,wr,wi,2*total,n);__asm__ volatile(""::"r"(re),"r"(im):"memory");}
            update(best+1,t,total);uint64_t m1=mark(re,2*total)^mark(im,2*total);free(re);free(im);free(wr);free(wi);
            uint32_t *m=malloc(total*sizeof *m);uint64_t *sums=malloc((total/n)*sizeof *sums);assert(m&&sums);
            for(size_t i=0;i<total;i++)m[i]=(uint32_t)((i*UINT64_C(2654435761)>>7)&65535);
            t=ns();for(int i=0;i<8;i++){row_sums(m,sums,n,total/n);__asm__ volatile(""::"r"(sums):"memory");}
            update(best+2,t,total);uint64_t m2=0;for(size_t i=0;i<total/n;i++)m2=(m2^sums[i])*UINT64_C(1099511628211);free(m);free(sums);
            if(r) { assert(fingerprint==(m0^m1^m2)); }
            fingerprint=m0^m1^m2;
        }
        printf("%zu heat %" PRIu64 " fft %" PRIu64 " sums %" PRIu64 " ps/step %" PRIu64 "\n",n,best[0],best[1],best[2],fingerprint);
    }
}

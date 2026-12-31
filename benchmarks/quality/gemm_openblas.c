/* Equivalent contractions; each product and every binary64 intermediate
 * integer sum is exactly representable for these k values (k*16384 < 2^53).
 * Conversion measured separately, not silently counted as zero. */
#define _POSIX_C_SOURCE 200809L
#include <cblas.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))abort();return (uint64_t)t.tv_sec*1000000000+(uint64_t)t.tv_nsec;}
static volatile int64_t sink;
int main(void){
    const int shapes[][3]={{1,512,1024},{8,128,1024},{32,128,512},{1,4096,1024},{64,128,1024},{128,256,512}};
    for(int s=0;s<(int)(sizeof(shapes)/sizeof(shapes[0]));s++){
        int m=shapes[s][0],n=shapes[s][1],k=shapes[s][2];
        int8_t *a=malloc((size_t)m*k),*b=malloc((size_t)n*k);
        double *ad=malloc((size_t)m*k*sizeof(double)),*bd=malloc((size_t)n*k*sizeof(double)),*c=malloc((size_t)m*n*sizeof(double));
        if(!a||!b||!ad||!bd||!c)abort();
        for(int i=0;i<m*k;i++)a[i]=(int8_t)((i*19%256)-128);
        for(int i=0;i<n*k;i++)b[i]=(int8_t)((i*71%256)-128);
        uint64_t elapsed=0,conversion=0;
        for(int r=0;r<3;r++){
            a[0]=(int8_t)(-128+r);uint64_t t=ns();
            for(int i=0;i<m*k;i++)ad[i]=a[i];
            for(int i=0;i<n*k;i++)bd[i]=b[i];
            conversion+=ns()-t;t=ns();
            cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasTrans,m,n,k,1.0,ad,k,bd,k,0.0,c,n);
            elapsed+=ns()-t;sink=(int64_t)c[r%(m*n)];
        }
        printf("%d,%d,%d,2,%" PRIu64 ",%" PRIu64,m,n,k,elapsed,conversion);
        for(int i=0;i<m*n;i++){int64_t v=(int64_t)c[i];if((double)v!=c[i])abort();printf(",%" PRId64,v);}
        puts("");free(a);free(b);free(ad);free(bd);free(c);
    }
}

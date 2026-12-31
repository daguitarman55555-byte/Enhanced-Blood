// Exact signed INT8 batched contraction C=A*B^T, with row-major padded rows.
// Host must validate all spans, k <= INT64_MAX/16384, and launch rounded
// global sizes with local size (8,8). Padded lanes participate in every barrier.
#define TILE 8
__attribute__((reqd_work_group_size(TILE,TILE,1)))
__kernel void gemm_exact_bt(__global const char *a, __global const char *b,
                           __global long *c, ulong m, ulong n, ulong k,
                           ulong lda, ulong ldb, ulong ldc) {
    const size_t x=get_local_id(0), y=get_local_id(1);
    const ulong row=(ulong)get_group_id(1)*TILE+y;
    const ulong col=(ulong)get_group_id(0)*TILE+x;
    const ulong b_row=(ulong)get_group_id(0)*TILE+y;
    __local char ta[TILE][TILE];
    __local char tb[TILE][TILE];
    long acc=0;
    for(ulong base=0;base<k;base+=TILE) {
        const ulong q=base+x;
        ta[y][x]=(row<m && q<k)?a[row*lda+q]:0;
        tb[y][x]=(b_row<n && q<k)?b[b_row*ldb+q]:0;
        barrier(CLK_LOCAL_MEM_FENCE);
        for(uint j=0;j<TILE;++j)acc+=(long)ta[y][j]*(long)tb[x][j];
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if(row<m && col<n)c[row*ldc+col]=acc;
}

// Exact signed INT8 GEMV. A workgroup owns one output row.
// No floating point, saturation, or cross-row atomics.
// The host validates n <= floor(INT64_MAX/16384), positive lda >= n,
// input/output spans, and a power-of-two local size.
__kernel void gemv_exact(__global const char *a, __global const char *x,
                         __global long *y, ulong n, ulong lda,
                         __local long *partial) {
    const size_t row=get_group_id(0);
    const size_t lane=get_local_id(0);
    const size_t width=get_local_size(0);
    long acc=0;
    for (ulong j=(ulong)lane;j<n;j+=(ulong)width)
        acc+=(long)a[(ulong)row*lda+j]*(long)x[j];
    partial[lane]=acc;
    barrier(CLK_LOCAL_MEM_FENCE);
    for (size_t stride=width/2;stride>0;stride/=2) {
        if(lane<stride)partial[lane]+=partial[lane+stride];
        barrier(CLK_LOCAL_MEM_FENCE);
    }
    if(lane==0)y[row]=partial[0];
}

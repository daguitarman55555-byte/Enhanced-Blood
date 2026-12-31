"""Physical OpenCL GPU versus exact-on-bounded-input CPU BLAS. No emulation.
Run with OPENBLAS_NUM_THREADS=2 python3 benchmarks/quality/gpu_scorecard.py --out result.json.
Requires NumPy, PyOpenCL, and the native GPU vendor's OpenCL runtime."""
import argparse,json,os,statistics,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--samples",type=int,default=7);a=p.parse_args()
    if a.samples<5:p.error("at least five samples")
    import numpy as np
    import pyopencl as cl
    devices=[]
    for platform in cl.get_platforms():
        try:found=platform.get_devices(device_type=cl.device_type.GPU)
        except cl.LogicError as exc:
            if exc.code==cl.status_code.DEVICE_NOT_FOUND:continue
            raise
        for d in found:
            name=(platform.name+" "+d.name+" "+d.vendor).lower()
            if d.type & cl.device_type.GPU and not any(x in name for x in ("llvmpipe","softpipe","swiftshader","pocl","software rasterizer")):devices.append(d)
    if not devices:raise RuntimeError("No physical OpenCL GPU: no result reported")
    records=[]
    for d in devices:
        if d.max_work_group_size<64 or min(d.max_work_item_sizes[:2])<8:raise RuntimeError("device lacks required 8x8 tile")
        ctx=cl.Context([d]);queue=cl.CommandQueue(ctx,properties=cl.command_queue_properties.PROFILING_ENABLE)
        kernel=cl.Kernel(cl.Program(ctx,(ROOT/"gpu/gemm_exact_bt.cl").read_text()).build(options=["-cl-std=CL1.2"]),"gemm_exact_bt")
        mf=cl.mem_flags
        for m,n,k in ((1,4096,1024),(64,128,1024),(128,256,512),(257,193,1025)):
            # int64 matmul is an independent exact reference (sum bound is <2^53).
            rng=np.random.default_rng(718);x=rng.integers(-128,128,(m,k),dtype=np.int8);y=rng.integers(-128,128,(n,k),dtype=np.int8)
            expected=x.astype(np.int64)@y.astype(np.int64).T
            ad=x.astype(np.float64);bd=y.astype(np.float64)
            assert np.array_equal(ad@bd.T,expected)
            out=np.empty((m,n),dtype=np.int64)
            xb=cl.Buffer(ctx,mf.READ_ONLY|mf.COPY_HOST_PTR,hostbuf=x)
            yb=cl.Buffer(ctx,mf.READ_ONLY|mf.COPY_HOST_PTR,hostbuf=y)
            ob=cl.Buffer(ctx,mf.WRITE_ONLY,out.nbytes)
            args=tuple(map(np.uint64,(m,n,k,k,k,n)))
            grid=((n+7)//8*8,(m+7)//8*8)
            gpu=[];transfer=[];cpu=[];convert=[]
            for trial in range(a.samples+1):
                t=time.perf_counter_ns();ad=x.astype(np.float64);bd=y.astype(np.float64);conv=time.perf_counter_ns()-t
                t=time.perf_counter_ns();z=ad@bd.T;ct=time.perf_counter_ns()-t
                assert np.array_equal(z,expected)
                queue.finish();t=time.perf_counter_ns()
                cl.enqueue_copy(queue,xb,x,is_blocking=False);cl.enqueue_copy(queue,yb,y,is_blocking=False)
                ev=kernel(queue,grid,(8,8),xb,yb,ob,*args)
                cl.enqueue_copy(queue,out,ob,is_blocking=True);wall=time.perf_counter_ns()-t
                assert np.array_equal(out,expected)
                if trial:gpu.append(ev.profile.end-ev.profile.start);transfer.append(wall);cpu.append(ct);convert.append(conv)
            records.append(dict(device=d.name,vendor=d.vendor,driver=d.driver_version,shape=[m,n,k],values_checked=m*n,
                gpu_kernel_ns=statistics.median(gpu),gpu_transfer_kernel_ns=statistics.median(transfer),
                cpu_blas_kernel_ns=statistics.median(cpu),cpu_conversion_ns=statistics.median(convert),
                all_outputs_exact=True,raw_ns=dict(gpu=gpu,transfer=transfer,cpu=cpu,conversion=convert)))
    report=dict(schema="blood-physical-gpu/1",device_count=len(devices),numpy_version=np.__version__,threads_requested=os.environ.get("OPENBLAS_NUM_THREADS"),cases=records,
      note="CPU binary64 exact for bounded integer sums only; NumPy BLAS provider depends on installation. GPU allocation and build excluded, transfers and kernel reported separately.")
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+"\n")
    print(f"PASS: physical GPU {len(records)} device/shape pairs, all full outputs equal")
if __name__=="__main__":main()

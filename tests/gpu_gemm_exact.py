"""Independent tiled-GPU model and optional real GPU proof.
CPU model results are not physical GPU validation."""
import argparse
import json
from pathlib import Path
import random
import subprocess
import time

TILE=8
MAX_K=(2**63-1)//16384
ROOT=Path(__file__).resolve().parents[1]

def span(rows,cols,stride):
    if min(rows,cols,stride)<0 or stride<cols:raise ValueError("invalid shape")
    return 0 if rows==0 or cols==0 else (rows-1)*stride+cols

def validate(m,n,k,lda,ldb,ldc,a,b,c):
    if k>MAX_K:raise ValueError("contraction may overflow")
    for shape,buf in [((m,k,lda),a),((n,k,ldb),b),((m,n,ldc),c)]:
        if span(*shape)>len(buf):raise ValueError("short buffer")

def reference(m,n,k,lda,ldb,ldc,a,b,c):
    result=c.copy()
    for i in range(m):
        for j in range(n):result[i*ldc+j]=sum(a[i*lda+q]*b[j*ldb+q] for q in range(k))
    return result

def model(m,n,k,lda,ldb,ldc,a,b,c):
    validate(m,n,k,lda,ldb,ldc,a,b,c)
    out=c.copy()
    for it in range(0,m,TILE):
        for jt in range(0,n,TILE):
            acc=[[0]*TILE for _ in range(TILE)]
            for base in range(0,k,TILE):
                ta=[[a[(it+y)*lda+base+x] if it+y<m and base+x<k else 0 for x in range(TILE)] for y in range(TILE)]
                tb=[[b[(jt+y)*ldb+base+x] if jt+y<n and base+x<k else 0 for x in range(TILE)] for y in range(TILE)]
                for y in range(TILE):
                    for x in range(TILE):
                        acc[y][x]+=sum(ta[y][q]*tb[x][q] for q in range(TILE))
            for y in range(min(TILE,m-it)):
                for x in range(min(TILE,n-jt)):out[(it+y)*ldc+jt+x]=acc[y][x]
    return out

def fixtures():
    rng=random.Random(4131)
    shapes=[(0,0,0),(0,5,7),(3,0,8),(1,1,0),(1,1,1),(7,8,9),(8,9,7),(9,7,8),(17,19,33),(3,2,65537)]
    shapes += [tuple(rng.randrange(1,23) for _ in range(3)) for _ in range(32)]
    for z,(m,n,k) in enumerate(shapes):
        lda,ldb,ldc=k+3,k+5,n+2
        a=[rng.randrange(-128,128) for _ in range(m*lda)]
        b=[rng.randrange(-128,128) for _ in range(n*ldb)]
        if z<10:
            a=[(i*19+i//256*37)%256-128 for i in range(m*lda)]
            b=[(i*71+i//256*23)%256-128 for i in range(n*ldb)]
        if z==9:a=[-128]*len(a);b=[-128]*len(b)
        c=[99]*(m*ldc)
        yield m,n,k,lda,ldb,ldc,a,b,c

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model-only",action="store_true")
    p.add_argument("--blood",type=Path,help="native Blood reference executable")
    args=p.parse_args()
    cases=[]
    for case in fixtures():
        want=reference(*case)
        assert model(*case)==want,case[:6]
        cases.append((case,want))
    print(f"PASS: {len(cases)} CPU tiled model cases; physical GPU not yet validated",flush=True)
    if args.blood:
        rows={}
        raw=subprocess.check_output([str(args.blood.resolve(strict=True))],text=True,timeout=120)
        for line in raw.splitlines():
            m,n,k,i,v=map(int,line.split(","))
            key=(m,n,k,i)
            if key in rows:raise ValueError("duplicate native output")
            rows[key]=v
        expected={(c[0],c[1],c[2],i):v for c,want in cases[:10] for i,v in enumerate(want)}
        if rows!=expected:raise AssertionError("native Blood GEMM differs from independent reference")
        print(f"PASS: native Blood exact GEMM, all {len(expected)} output/padding values",flush=True)
    if args.model_only:return
    if not args.blood:p.error("real GPU validation requires --blood reference executable")
    import numpy as np
    import pyopencl as cl
    devices=[]
    for platform in cl.get_platforms():
        try:found=platform.get_devices(device_type=cl.device_type.GPU)
        except cl.LogicError as e:
            if e.code==cl.status_code.DEVICE_NOT_FOUND:continue
            raise
        for d in found:
            name=(platform.name+" "+d.name+" "+d.vendor).lower()
            if d.type & cl.device_type.GPU and not any(s in name for s in ("llvmpipe","softpipe","swiftshader","pocl","software rasterizer")):devices.append(d)
    if not devices:raise RuntimeError("No physical OpenCL GPU")
    for d in devices:
        ctx=cl.Context([d]);q=cl.CommandQueue(ctx,properties=cl.command_queue_properties.PROFILING_ENABLE)
        kernel=cl.Kernel(cl.Program(ctx,(ROOT/"gpu/gemm_exact_bt.cl").read_text()).build(options=["-cl-std=CL1.2"]),"gemm_exact_bt")
        if d.max_work_group_size<64 or min(d.max_work_item_sizes[:2])<8:raise RuntimeError("device lacks required 8x8 tile")
        for case,want in cases:
            m,n,k,lda,ldb,ldc,a,b,c=case
            validate(*case)
            if not m or not n:continue
            a=np.asarray(a or [0],dtype=np.int8);b=np.asarray(b or [0],dtype=np.int8);c=np.asarray(c,dtype=np.int64)
            start=time.perf_counter_ns();mf=cl.mem_flags
            ab=cl.Buffer(ctx,mf.READ_ONLY|mf.COPY_HOST_PTR,hostbuf=a)
            bb=cl.Buffer(ctx,mf.READ_ONLY|mf.COPY_HOST_PTR,hostbuf=b)
            cb=cl.Buffer(ctx,mf.READ_WRITE|mf.COPY_HOST_PTR,hostbuf=c)
            ev=kernel(q,((n+7)//8*8,(m+7)//8*8),(8,8),ab,bb,cb,*map(np.uint64,(m,n,k,lda,ldb,ldc)))
            cl.enqueue_copy(q,c,cb,is_blocking=True);wall=time.perf_counter_ns()-start
            assert c.tolist()==want,(d.name,case[:6])
            print(json.dumps({"device":d.name,"shape":[m,n,k],"kernel_ns":ev.profile.end-ev.profile.start,"transfer_allocation_kernel_ns":wall}))
        print("PASS: physical GPU exact full output and padding",d.name)
if __name__=="__main__":main()

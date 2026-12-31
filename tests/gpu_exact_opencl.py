"""Hardware-only OpenCL proof for exact INT8 GEMV.
Requires numpy + pyopencl + a real GPU ICD. --model-only checks the reduction
partition on CPU and is explicitly NOT a GPU pass. No CPU OpenCL fallback.
"""
import argparse,json,pathlib,subprocess,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
CASES=[(1,0,1,0),(3,1,4,0),(4,63,67,0),(5,64,67,0),(9,65,69,0),
       (71,4097,4100,0),(5,65535,65538,1),(5,65536,65539,1),
       (5,65537,65540,2),(3,196613,196616,1)]
MAX_N=(2**63-1)//16384
def data(m,n,lda,mode):
    assert 0<=n<=MAX_N and lda>=max(1,n) and m>=1
    if mode==1:return [-128]*(m*lda),[-128]*n
    if mode==2:return [-128]*(m*lda),[127]*n
    return [((i*19+i//256*37+i//65536*53)%256)-128 for i in range(m*lda)], [((i*71+i//256*23)%256)-128 for i in range(n)]
def expected(m,n,lda,a,x):
    return [sum(a[i*lda+j]*x[j] for j in range(n)) for i in range(m)]
def model(m,n,lda,a,x,width):
    result=[]
    for i in range(m):
        p=[sum(a[i*lda+j]*x[j] for j in range(lane,n,width)) for lane in range(width)]
        stride=width//2
        while stride:
            for j in range(stride):p[j]+=p[j+stride]
            stride//=2
        result.append(p[0])
    return result
def blood_rows(path):
    raw=subprocess.check_output([str(path)],text=True,timeout=120)
    rows={}
    for line in raw.splitlines():
        m,n,lda,mode,i,val=map(int,line.split(','))
        key=(m,n,lda,mode,i);assert key not in rows;rows[key]=val
    assert len(rows)==sum(c[0] for c in CASES)
    return rows
def main():
    p=argparse.ArgumentParser();p.add_argument('--model-only',action='store_true');p.add_argument('--blood',type=pathlib.Path);args=p.parse_args()
    fixtures=[]
    for m,n,lda,mode in CASES:
        a,x=data(m,n,lda,mode);want=expected(m,n,lda,a,x)
        for width in (1,32,64,128):assert model(m,n,lda,a,x,width)==want,(m,n,width)
        fixtures.append((m,n,lda,mode,a,x,want))
    if args.model_only:
        if args.blood:
            rows=blood_rows(args.blood.resolve())
            for m,n,lda,mode,a,x,want in fixtures:
                assert [rows[(m,n,lda,mode,i)] for i in range(m)]==want
            print('PASS: native Blood probe matches independent Python integers')
        print('PASS CPU model: 40 workgroup cases; GPU NOT VALIDATED')
        return
    if not args.blood:p.error('--blood path to compiled Blood probe is required for real GPU validation')
    oracle=blood_rows(args.blood.resolve())
    import numpy as np
    import pyopencl as cl
    devices=[]
    for plat in cl.get_platforms():
        try: found=plat.get_devices(device_type=cl.device_type.GPU)
        except cl.LogicError as e:
            if e.code==cl.status_code.DEVICE_NOT_FOUND:continue
            raise
        for d in found:
            text=(d.vendor+' '+d.name+' '+plat.name).lower()
            if any(x in text for x in ('llvmpipe','softpipe','swiftshader','pocl','software rasterizer')):continue
            if d.type & cl.device_type.GPU: devices.append(d)
    if not devices:raise RuntimeError('No actual OpenCL GPU available; cannot certify GPU correctness')
    source=(ROOT/'gpu'/'gemv_exact.cl').read_text()
    for dev in devices:
        ctx=cl.Context([dev])
        queue=cl.CommandQueue(ctx,properties=cl.command_queue_properties.PROFILING_ENABLE)
        prg=cl.Program(ctx,source).build(options=['-cl-std=CL1.2'])
        kern=cl.Kernel(prg,'gemv_exact')
        limit=min(dev.max_work_group_size,dev.max_work_item_sizes[0],kern.get_work_group_info(cl.kernel_work_group_info.WORK_GROUP_SIZE,dev),dev.local_mem_size//8,128)
        assert limit>0
        width=1<<(int(limit).bit_length()-1)
        print(json.dumps({'device':dev.name,'vendor':dev.vendor,'driver':dev.driver_version,'platform':dev.platform.name,'workgroup':width}),flush=True)
        for m,n,lda,mode,a,x,want in fixtures:
            assert [oracle[(m,n,lda,mode,i)] for i in range(m)]==want
            af=np.asarray(a or [0],dtype=np.int8);xf=np.asarray(x or [0],dtype=np.int8)
            got=np.empty(m,dtype=np.int64)
            start=time.perf_counter_ns()
            mf=cl.mem_flags
            ab=cl.Buffer(ctx,mf.READ_ONLY|mf.COPY_HOST_PTR,hostbuf=af)
            xb=cl.Buffer(ctx,mf.READ_ONLY|mf.COPY_HOST_PTR,hostbuf=xf)
            yb=cl.Buffer(ctx,mf.WRITE_ONLY,got.nbytes)
            event=kern(queue,(m*width,),(width,),ab,xb,yb,np.uint64(n),np.uint64(lda),cl.LocalMemory(width*8))
            cl.enqueue_copy(queue,got,yb,is_blocking=True)
            end=time.perf_counter_ns()
            assert got.tolist()==want,(dev.name,m,n,mode,got.tolist(),want)
            print(json.dumps({'shape':[m,n,lda],'mode':mode,'kernel_ns':event.profile.end-event.profile.start,'transfer_allocation_kernel_ns':end-start,'status':'PASS'}),flush=True)
        print('PASS: actual GPU equals independent Python integers AND native Blood, all 10 shapes',dev.name,flush=True)
if __name__=='__main__':main()

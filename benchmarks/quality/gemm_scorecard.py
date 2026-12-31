"""Equivalent integer-valued Blood serial/parallel and OpenBLAS DGEMM.
The floating-point comparator is exact on the deliberately bounded fixtures."""
import argparse,json,os
from pathlib import Path
import statistics
from native_scorecard import measured
SHAPES=[(1,512,1024),(8,128,1024),(32,128,512),(1,4096,1024),(64,128,1024),(128,256,512)]
def oracle():
    want={}
    for m,n,k in SHAPES:
        a=[(i*19%256)-128 for i in range(m*k)];a[0]=-126
        b=[(i*71%256)-128 for i in range(n*k)]
        want[m,n,k]=[sum(x*y for x,y in zip(a[i*k:(i+1)*k],b[j*k:(j+1)*k])) for i in range(m) for j in range(n)]
    return want
def verify(raw,want,modes):
    got={}
    for line in raw.decode().splitlines():
        m,n,k,mode,elapsed,conversion,*values=map(int,line.split(","))
        key=(m,n,k,mode)
        if key in got or mode not in modes or (m,n,k) not in want:raise ValueError("unexpected case")
        if values!=want[m,n,k] or elapsed<=0 or conversion<0:raise ValueError(f"incorrect {key}")
        got[key]=(elapsed/3,conversion/3)
    if set(got)!={(m,n,k,x) for m,n,k in want for x in modes}:raise ValueError("incomplete")
    return got
def main():
    p=argparse.ArgumentParser();p.add_argument("--blood",type=Path,required=True);p.add_argument("--openblas",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--threads",type=int,default=2);a=p.parse_args()
    if a.threads<1:p.error("positive thread count required")
    want=oracle();samples={};env=os.environ.copy();env["OPENBLAS_NUM_THREADS"]=str(a.threads);env["BLOOD_THREADS"]=str(a.threads)
    cmds=[(a.blood,[0,1]),(a.openblas,[2])]
    for r in range(5):
        for exe,modes in (cmds if r%2==0 else list(reversed(cmds))):
            raw,_=measured([str(exe.resolve(strict=True))],env=env)
            for key,val in verify(raw,want,modes).items():samples.setdefault(key,[]).append(val)
    labels=["blood-serial","blood-parallel","openblas-f64"]
    cases=[]
    for m,n,k in SHAPES:
        rates={labels[mode]:statistics.median(t for t,_ in samples[m,n,k,mode]) for mode in range(3)}
        conv=statistics.median(t for _,t in samples[m,n,k,2])
        cases.append({"shape":[m,n,k],"median_kernel_ns":rates,"openblas_conversion_ns":conv,"blood_parallel_speedup":rates[labels[0]]/rates[labels[1]],"parallel_vs_openblas_kernel":rates[labels[2]]/rates[labels[1]],"serial_vs_openblas_kernel":rates[labels[2]]/rates[labels[0]],"parallel_vs_openblas_with_conversion":(rates[labels[2]]+conv)/rates[labels[1]],"all_outputs_exact":True})
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps({"schema":"blood-gemm/1","threads_requested":a.threads,"cases":cases,"note":"OpenBLAS gets pre-converted binary64; conversion is included as a separate comparison. This is exact only for bounded integer test shapes, not general floating-point GEMM."},indent=2)+"\n")
    print(f"PASS: {len(cases)} shapes, {sum(map(len,want.values()))} values per implementation; see {a.out}")
if __name__=="__main__":main()

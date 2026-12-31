"""Same shape, same input and exact outputs; equal worker budget for parallel kernels."""
import csv,os,statistics,subprocess,sys
def run(binary,env=None):
    return {tuple(map(int,r[:2])):tuple(map(int,r[2:])) for r in csv.reader(subprocess.check_output([binary],text=True,env=env).splitlines())}
initial=run(sys.argv[1])
widths={r[-2] for r in initial.values()}
assert len(widths)==1 and min(widths)>0,widths
width=widths.pop()
env=dict(os.environ,OMP_NUM_THREADS=str(width),OMP_DYNAMIC="FALSE")
samples=[[],[]]
for i in range(7):
    for k in ([0,1] if i%2==0 else [1,0]):samples[k].append(run(sys.argv[1+k],env))
for shape in initial:
    all_rows=[r[shape] for source in samples for r in source]
    assert len({r[-1] for r in all_rows})==1 and {r[-2] for r in all_rows}=={width},(shape,all_rows)
    ref,ser,par,fused=[statistics.median(r[shape][j] for r in samples[0]) for j in range(4)]
    cser,cpar=[statistics.median(r[shape][j] for r in samples[1]) for j in range(2)]
    print(f"{shape} workers={width} checked={ref}ns serial={ser}ns fused={fused}ns parallel={par}ns Cserial={cser}ns Cparallel={cpar}ns serial/C={cser/ser:.3f}x parallel/C={cpar/par:.3f}x fused/old={ser/fused:.3f}x")

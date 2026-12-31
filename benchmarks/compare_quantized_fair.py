"""Same shape, input and exact output; equal worker budget and strongest measured C baseline."""
import csv,os,statistics,subprocess,sys
def run(binary,env=None):
    return {tuple(map(int,r[:2])):tuple(map(int,r[2:])) for r in csv.reader(subprocess.check_output([binary],text=True,env=env).splitlines())}
bins=sys.argv[1:]
initial=run(bins[0])
widths={r[-2] for r in initial.values()}
assert len(widths)==1 and min(widths)>0,widths
width=widths.pop()
env=dict(os.environ,OMP_NUM_THREADS=str(width),OMP_DYNAMIC="FALSE")
samples=[[] for _ in bins]
for i in range(7):
    for k in (range(len(bins)) if i%2==0 else reversed(range(len(bins)))):samples[k].append(run(bins[k],env))
for shape in initial:
    all_rows=[r[shape] for source in samples for r in source]
    assert len({r[-1] for r in all_rows})==1 and {r[-2] for r in all_rows}=={width},(shape,all_rows)
    ref,ser,par,fused,fused_par=[statistics.median(r[shape][j] for r in samples[0]) for j in range(5)]
    c=[(statistics.median(r[shape][0] for r in s),statistics.median(r[shape][1] for r in s)) for s in samples[1:]]
    cser=min(v[0] for v in c);cpar=min(v[1] for v in c)
    print(f"{shape} workers={width} checked={ref}ns serial={ser}ns fused={fused}ns parallel={par}ns fused-par={fused_par}ns Cserial={cser}ns Cparallel={cpar}ns C candidates={c} fused/C={cser/fused:.3f}x fused-par/C={cpar/fused_par:.3f}x fused/old={ser/fused:.3f}x fused-par/old={par/fused_par:.3f}x")

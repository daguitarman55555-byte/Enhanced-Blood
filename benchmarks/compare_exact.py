"""Time complete, verified solver tasks on the same host; reject different outputs."""
import json,random,statistics,subprocess,sys,time
rng=random.Random(12711)
groups={}
for n in (4,8,12):
    for rational in (False,True):
        items=[]
        for _ in range(5):
            a=[str(rng.randint(-19,19))+(f"/{rng.randint(1,13)}" if rational else "") for i in range(n*n)]
            items.append(["matrix",str(n),*a])
        groups[f"matrix-{n}-{'rational' if rational else 'integer'}"]=items
for n in (4,8,12):
    groups[f"resultant-{n}"]=[["resultant",str(n+1),*[str(rng.randint(-11,11)) for i in range(n)],"1",*[str(rng.randint(-11,11)) for i in range(n)],"2"] for _ in range(5)]
for label,cases in groups.items():
    raw="".join("\t".join(["--json",*case])+"\n" for case in cases)
    times=[[],[]];reference=None
    for i in range(5):
        for j in (0,1) if i%2==0 else (1,0):
            t=time.perf_counter_ns()
            p=subprocess.run([sys.argv[1+j],"--batch"],input=raw,text=True,capture_output=True,check=True,timeout=120)
            times[j].append(time.perf_counter_ns()-t)
            rows=[json.loads(x) for x in p.stdout.splitlines()]
            assert len(rows)==len(cases) and all(r["status"]=="EXACT" for r in rows),(label,rows)
            if reference is None:reference=rows
            assert rows==reference,(label,"different output")
    old,new=map(statistics.median,times)
    print(f"{label}: previous={old/1e6:.3f}ms candidate={new/1e6:.3f}ms speedup={old/new:.3f}x",flush=True)

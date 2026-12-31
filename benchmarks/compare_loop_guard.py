"""Paired loop speed comparisons with stable result fingerprints."""
import statistics,subprocess,sys
def run(exe):
    out={}
    for line in subprocess.check_output([exe],text=True).splitlines():
        n,_,heat,_,fft,_,sums,_,mark=line.split()
        out[int(n)]=(int(heat),int(fft),int(sums),mark)
    return out
samples=[[],[]]
for i in range(7):
    for j in (0,1) if i%2==0 else (1,0):samples[j].append(run(sys.argv[1+j]))
for n in samples[0][0]:
    assert len({d[n][3] for rows in samples for d in rows})==1
    for i,name in enumerate(("heat","fft","sums")):
        a,b=[statistics.median(d[n][i] for d in rows) for rows in samples]
        print(f"{n} {name}: {a} -> {b} ps/step, speedup {a/b:.3f}x")
print("All loop fingerprints equal")

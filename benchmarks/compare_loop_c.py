"""Compare optimized C and Blood on the same valid-input numerical loop suite.
Check per-shape fingerprints before accepting timing. No C bounds-check parity implied."""
import statistics,subprocess,sys
def run(exe):
    out={}
    for line in subprocess.check_output([exe],text=True).splitlines():
        n,_,heat,_,fft,_,sums,_,mark=line.split()
        out[int(n)]=(int(heat),int(fft),int(sums),mark)
    return out
bins=sys.argv[1:]
samples=[[] for _ in bins]
for i in range(7):
    for j in (range(len(bins)) if i%2==0 else reversed(range(len(bins)))):samples[j].append(run(bins[j]))
for n in samples[0][0]:
    marks={x[n][3] for rows in samples for x in rows}
    assert len(marks)==1,(n,marks)
    for i,name in enumerate(("heat","fft","sums")):
        med=[statistics.median(x[n][i] for x in rows) for rows in samples]
        c=min(med[1:]);b=med[0];speedup=c/b
        print(f"{n} {name}: Blood={b}ps Cbest={c}ps speedup={speedup:.3f}x target10x={'PASS' if speedup>=10 else 'MISS'} C candidates={med[1:]}")
print("Matched all fingerprints; timings are for valid inputs, not equivalent error-path semantics.")

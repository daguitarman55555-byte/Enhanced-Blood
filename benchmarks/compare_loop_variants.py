"""Paired, interleaved same-host benchmark. Never promote a slower variant."""
import statistics,subprocess,sys
def run(exe):
    out={}
    for line in subprocess.check_output([exe],text=True).splitlines():
        n,_,heat,_,fft,_,sums,_,mark=line.split()
        out[int(n)]=(int(heat),int(fft),int(sums),mark)
    assert set(out)=={4,8,16,32,64,256,4096}
    return out
bins=sys.argv[1:]; assert len(bins)==5
samples=[[] for _ in bins]
for i in range(7):
    for j in (range(len(bins)) if i%2==0 else reversed(range(len(bins)))):samples[j].append(run(bins[j]))
for n in samples[0][0]:
    assert len({x[n][3] for s in samples for x in s})==1,n
    for i,name in enumerate(('heat','fft','sums')):
        baseline,rows,sliced,gcc,clang=[statistics.median(x[n][i] for x in s) for s in samples]
        c=min(gcc,clang); best=min(baseline,rows,sliced)
        print(f"{n} {name}: baseline={baseline} rowproof={rows} sliced={sliced} Cbest={c} ps; row/base={baseline/rows:.3f}x slice/base={baseline/sliced:.3f}x best/C={c/best:.3f}x")
print("All 21 valid-input result fingerprints matched in every process")

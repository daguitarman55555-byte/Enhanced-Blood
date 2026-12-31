import csv,pathlib,statistics,subprocess,sys
root=pathlib.Path(sys.argv[1])
def run(name):
    return {(r[0],int(r[1])):int(r[2]) for r in csv.reader(subprocess.check_output([str(root/name),'par','256,512,1024,2048'],text=True).splitlines())}
samples={k:[] for k in ('blas-base','blas-new')}
for i in range(5):
    for name in (('blas-base','blas-new') if i%2==0 else ('blas-new','blas-base')):
        samples[name].append(run(name))
for key in samples['blas-base'][0]:
    a,b=[statistics.median(r[key] for r in samples[name]) for name in ('blas-base','blas-new')]
    print(key,a,b,'speedup',round(a/b,3))

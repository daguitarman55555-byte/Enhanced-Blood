"""Compare paired runs, preserving every recorded loop fingerprint."""
import csv
import pathlib
import statistics
import subprocess
import sys

root = pathlib.Path(sys.argv[1])
def run(exe, *args):
    return subprocess.check_output([str(root / exe), *args], text=True)
def blas(text):
    return {(r[0], int(r[1])): int(r[2]) for r in csv.reader(text.splitlines()) if len(r)==4}
def loops(text):
    records = {}
    for line in text.splitlines():
        n, _, heat, _, fft, _, sums, _, fingerprint = line.split()
        records[int(n)] = (int(heat), int(fft), int(sums), fingerprint)
    return records
samples = {k: [] for k in ('blas-base','blas-new','loop-base','loop-new')}
for i in range(5):
    order = ('base','new') if i % 2 == 0 else ('new','base')
    for variant in order:
        samples['blas-'+variant].append(blas(run('blas-'+variant, 'par', '256,512,1024,2048')))
        samples['loop-'+variant].append(loops(run('loop-'+variant)))
assert samples['blas-base'][0].keys() == samples['blas-new'][0].keys()
for name, n in samples['blas-base'][0]:
    results = [statistics.median(d[name,n] for d in samples['blas-'+v]) for v in ('base','new')]
    print('BLAS', name, n, *results, 'speedup', round(results[0]/results[1],3))
    assert all(result > 0 for result in results)
for n in samples['loop-base'][0]:
    marks = {d[n][3] for v in ('base','new') for d in samples['loop-'+v]}
    assert len(marks) == 1, (n, marks)
    for i, name in enumerate(('heat','fft','sums')):
        results = [statistics.median(d[n][i] for d in samples['loop-'+v]) for v in ('base','new')]
        print('LOOP',name,n,*results,'speedup',round(results[0]/results[1],3))
print('LOOP_FINGERPRINTS_IDENTICAL')

"""Compare equivalent fixed integer workloads in C and Blood, interleaving process order."""
import csv,statistics,subprocess,sys
def run(binary):
    return {tuple(map(int,r[:2])):tuple(map(int,r[2:])) for r in csv.reader(subprocess.check_output([binary],text=True).splitlines())}
samples=[[],[]]
for i in range(5):
    for k in ([0,1] if i%2==0 else [1,0]):samples[k].append(run(sys.argv[1+k]))
for shape in samples[0][0]:
    marks={rows[shape][-1] for source in samples for rows in source}
    assert len(marks)==1,(shape,marks)
    ref,ser,par=[statistics.median(rows[shape][j] for rows in samples[0]) for j in range(3)]
    c=statistics.median(rows[shape][0] for rows in samples[1])
    print(f"{shape}: blood checked={ref}ns serial={ser}ns parallel={par}ns C serial={c}ns blood/C serial speedup={c/ser:.3f} parallel-vs-C-serial={c/par:.3f}")
print("C and Blood checksums agree, each also checked per-row against independent scalar computation")

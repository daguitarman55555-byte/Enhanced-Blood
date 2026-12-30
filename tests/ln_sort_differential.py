#!/usr/bin/env python3
"""Check every integer width of `sort` against a comparison sort, and `f64.ln` against 50-digit decimal logarithms.

usage: ln_sort_differential.py PROBE [seed] [ln count]
"""
import concurrent.futures, decimal, math, os, pathlib, random, struct, subprocess, sys, tempfile
decimal.getcontext().prec = 50
probe = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 4242
count = int(sys.argv[3]) if len(sys.argv) > 3 else 40000
LIMIT = 0.51  # units in the last place; 0.5 is the least possible

def bits(x): return struct.unpack("<Q", struct.pack("<d", x))[0]
def real(b): return struct.unpack("<d", struct.pack("<Q", b))[0]

def errors(chunk):
    worst = (0.0, 0)
    for b, got in chunk:
        exact = decimal.Decimal(real(b)).ln()
        have = real(got)
        ulp = decimal.Decimal(math.ulp(float(exact)))
        e = float(abs(decimal.Decimal(have) - exact) / ulp) if math.isfinite(have) else math.inf
        worst = max(worst, (e, b))
    return worst

if __name__ == "__main__":
    for s in range(seed, seed + 4):
        run = subprocess.run([probe, "sort", str(s)], capture_output=True, text=True, timeout=120)
        if run.returncode or run.stdout.strip() != "0": sys.exit(f"sort differs (seed {s}): {run.stdout[:200]}{run.stderr[-400:]}")
    rng = random.Random(seed)
    one, inf = bits(1.0), bits(math.inf)
    cases = [1, 2, 2**52 - 1, 2**52, 2**52 + 1, inf - 1, one - 1, one + 1, bits(2.0), bits(0.5), bits(math.e)]
    # Both sides of every place where the leading fraction bits change.
    cases += [bits(2.0**k) + (j << 45) + d for k in (-1, 0, 5, -1022) for j in range(128) for d in (-1, 0, 1)]
    while len(cases) < count:
        cases += [rng.randrange(1, inf), bits(rng.uniform(.5, 2)), one + rng.randrange(-2**rng.randrange(1, 50), 2**rng.randrange(1, 50)), rng.randrange(1, 2**rng.randrange(1, 53))]
    special = {0: -math.inf, 2**63: -math.inf, inf: math.inf, bits(-1.0): math.nan, bits(math.nan): math.nan, one: 0.0}
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "x"
        f.write_text("".join(f"{b:x}\n" for b in [*special, *cases]))
        run = subprocess.run([probe, "ln", str(f)], capture_output=True, text=True, timeout=120)
    if run.returncode: sys.exit(f"probe failed: {run.stderr[-600:]}")
    got = [int(v) for v in run.stdout.split()]
    if len(got) != len(special) + len(cases): sys.exit("wrong number of results")
    for (b, want), g in zip(special.items(), got):
        if real(g) != want and not (math.isnan(want) and math.isnan(real(g))): sys.exit(f"ln({real(b)}) gave {real(g)}")
    pairs = list(zip(cases, got[len(special):]))
    with concurrent.futures.ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        worst, at = max(pool.map(errors, [pairs[i::32] for i in range(32)]))
    if worst > LIMIT: sys.exit(f"ln({real(at)!r}) is {worst:.4f} ulp off")
    print(f"PASS: 4752 sorts of nine integer types; {len(pairs)} logarithms, worst error {worst:.4f} ulp (seed {seed})")

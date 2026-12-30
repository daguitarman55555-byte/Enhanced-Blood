#!/usr/bin/env python3
"""Compare BigInt gcd, Bezout coefficients, one-word updates and u64 modular arithmetic with Python integers.

usage: number_theory_differential.py PROBE [seed] [rounds]
"""
import math, pathlib, random, subprocess, sys, tempfile
probe = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 71993
rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 40
rng = random.Random(seed)
EDGE = (0, 1, 2, 2**31, 2**32 - 1, 2**32, 2**63 - 1, 2**63, 2**63 + 1, 2**64 - 2, 2**64 - 1)

def word():
    return rng.choice(EDGE) if rng.random() < .4 else rng.getrandbits(rng.randrange(1, 65))

def number(n):
    """About n limbs: dense, edge words, sparse, or next to a power of two."""
    k = rng.randrange(4)
    if n == 0: return 0
    if k == 0: return rng.getrandbits(64 * n) | 1 << (64 * n - 1 - rng.randrange(64))
    if k == 1:
        v = 0
        for _ in range(n): v = v << 64 | rng.choice(EDGE)
        return v
    if k == 2: return sum(1 << rng.randrange(64 * n) for _ in range(4))
    return (1 << (64 * n - rng.randrange(64))) + rng.randrange(-2**64, 2**64)

def sign(v): return -v if rng.random() < .3 else v

def euclid(n):
    """Two operands of about n limbs built from chosen quotients: small ones, or some near 2^64."""
    a, b = rng.randrange(1, 2**64), 0
    big = rng.choice((0, 0, .02, .3))
    while a.bit_length() < 64 * n:
        q = rng.choice((2**62, 2**63, 2**64 - 1, 2**64, 2**65 + 1, 2**130)) if rng.random() < big else rng.choice((1, 1, 1, 2, 3))
        a, b = q * a + b, a
    return a, b

cases = []
small = [0, 1, 1, 2, 2, 3, 4, 5, 8, 9, 16, 63, 64, 65, 66, 100]
for _ in range(rounds):
    for n in small:
        a, b = number(n), number(rng.choice(small))
        g = number(rng.choice((0, 1, 2, 7))) or 1
        for p, q in ((a, b), (a * g, b * g), (a * g, g), euclid(max(n, 1))):
            if rng.random() < .5: p, q = q, p
            cases += [("gcd", sign(p), sign(q)), ("ext", sign(p), sign(q))]
        w = word()
        cases.append(("word", sign(a), word() or 1))
        cases.append(("acc", sign(a), sign(b), w))
        # The accumulator cancels to zero or changes sign.
        cases.append(("acc", sign(b * w + rng.choice((-1, 0, 0, 1))), sign(b), w))
        for _ in range(6): cases.append(("mod", word(), word(), word() or 1))
# Around the sizes where the algorithm changes (800 and 3000 limbs).
for n in (799, 800, 801, 1600, 2999, 3000, 3001, 3400, 6100):
    a, b = euclid(n)
    g = number(rng.choice((1, 40, 700)))
    pairs = [(a, b), (number(n), number(n)), (number(n) * (g or 1), number(max(n - 60, 1)) * (g or 1)), (number(n), number(n // 2))]
    for p, q in pairs: cases += [("gcd", sign(p), sign(q)), ("ext", sign(q), sign(p))]

def hx(v): return ("-" if v < 0 else "") + format(abs(v), "x")
with tempfile.TemporaryDirectory() as d:
    f = pathlib.Path(d) / "cases"
    f.write_text("".join(" ".join([c[0], *map(hx, c[1:])]) + "\n" for c in cases))
    run = subprocess.run([probe, str(f)], capture_output=True, text=True, timeout=300)
if run.returncode: sys.exit(f"probe failed ({run.returncode}): {run.stderr[-800:]}")
lines = run.stdout.splitlines()
if len(lines) != len(cases): sys.exit(f"{len(lines)} results for {len(cases)} cases")

def right(c, got):
    op, a, b = c[:3]
    if op == "gcd": return int(got[0], 16) == math.gcd(a, b)
    if op == "ext":
        g, x, y = (int(v, 16) for v in got)
        if g != math.gcd(a, b) or a * x + b * y != g: return False
        return 0 <= x < abs(b) // g if b else (x, y) == ((a > 0) - (a < 0), 0)
    if op == "word": return int(got[0]) == math.gcd(a, b) and int(got[1]) == math.gcd(a % 2**64, b) and int(got[2], 16) == a * b
    if op == "acc": return int(got[0], 16) == a + b * c[3] and int(got[1], 16) == a - b * c[3]
    return int(got[0]) == a * b % c[3] and int(got[1]) == pow(a, b, c[3])

for c, line in zip(cases, lines):
    if not right(c, line.split()): sys.exit(f"wrong result: {[c[0], *map(hx, c[1:])]}"[:1500] + f"\ngot {line[:500]}")
print(f"PASS: {len(cases)} gcd, Bezout, one-word and modular results (seed {seed})")

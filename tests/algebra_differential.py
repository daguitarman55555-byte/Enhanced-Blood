#!/usr/bin/env python3
"""External exact oracle and certificate verifier, independent of Blood implementation."""
from fractions import Fraction as F
import random
import re
import subprocess
import sys
from math import prod

binary = sys.argv[1]
rng = random.Random(94773)

def run(*args):
    p = subprocess.run([binary, *map(str, args)], text=True, capture_output=True, timeout=8)
    assert p.returncode == 0, (args, p)
    return p.stdout.strip()

def fractions(text):
    return list(map(F, text.split(","))) if text else []

def rational():
    return F(rng.randrange(-100, 101), rng.randrange(1, 20))

for _ in range(200):
    coeffs = [rational() for _ in range(rng.randrange(1, 14))]
    order = rng.randrange(0, 13)
    expected = [a * prod(range(i-order+1, i+1)) for i,a in enumerate(coeffs) if i>=order] or [F(0)]
    got = run("poly-diff", order, *coeffs)
    assert got == "EXACT COEFFS [" + ",".join(map(str,expected)) + "]", got
    expected = [F(0)]*order+[a/prod(range(i+1,i+order+1)) for i,a in enumerate(coeffs)]
    got = run("poly-integrate", order, *coeffs)
    assert got == "EXACT COEFFS [" + ",".join(map(str,expected)) + "]", got
    x = rational()
    expected = sum((a*x**i for i,a in enumerate(coeffs)),F(0))
    assert run("poly-at", x, *coeffs) == f"EXACT {expected}"

counts = {"UNIQUE": 0, "AFFINE": 0, "UNSAT": 0}
def dot(x,y): return sum((a*b for a,b in zip(x,y)),F(0))
def rank(matrix):
    """Independent forward elimination with row pivots."""
    m = [list(row) for row in matrix]
    r = 0
    for c in range(len(m[0])):
        p = next((i for i in range(r,len(m)) if m[i][c]),None)
        if p is None: continue
        m[r],m[p] = m[p],m[r]
        for i in range(r+1,len(m)):
            t = m[i][c]/m[r][c]
            m[i] = [a-t*b for a,b in zip(m[i],m[r])]
        r += 1
        if r == len(m): break
    return r

for i in range(300):
    rows,cols = rng.randrange(1,9),rng.randrange(1,9)
    # Low rank products plus arbitrary systems, with both consistent and inconsistent RHS.
    k = rng.randrange(0,min(rows,cols)+1)
    left = [[rational() for _ in range(k)] for _ in range(rows)]
    right = [[rational() for _ in range(cols)] for _ in range(k)]
    A = [[dot(left[r],[right[t][c] for t in range(k)]) for c in range(cols)] for r in range(rows)]
    x = [rational() for _ in range(cols)]
    b = [dot(row,x) for row in A] if i%2==0 else [rational() for _ in range(rows)]
    aug = [row+[y] for row,y in zip(A,b)]
    got = run("linear",rows,cols,*(v for row in aug for v in row))
    r = rank(A)
    if rank(aug)>r:
        m = re.fullmatch(r"PROVEN_UNSAT witness=\[([^]]*)\]",got)
        assert m, (aug,got)
        w = fractions(m[1])
        assert len(w)==rows and dot(w,b)==1
        assert all(dot(w,col)==0 for col in zip(*A))
        counts["UNSAT"]+=1
    else:
        m = re.fullmatch(r"EXACT (UNIQUE|AFFINE) particular=\[([^]]*)\] basis=\[([^]]*)\] pivots=\[([^]]*)\] witness=\[([^]]*)\]",got)
        assert m,(aug,got)
        kind,part,basis,pivots,w = m.groups()
        p,v,w = fractions(part),fractions(basis),fractions(w)
        pivots = list(map(int,pivots.split(","))) if pivots else []
        assert kind==("UNIQUE" if r==cols else "AFFINE")
        assert len(p)==cols and len(v)==(cols-r)*cols and len(w)==r*rows
        assert len(pivots)==r and pivots==sorted(set(pivots)) and all(0<=x<cols for x in pivots)
        assert all(dot(row,p)==y for row,y in zip(A,b))
        free = [i for i in range(cols) if i not in pivots]
        for i in range(cols-r):
            z=v[i*cols:(i+1)*cols]
            assert all(dot(row,z)==0 for row in A)
            assert [z[c] for c in free]==[int(i==j) for j in range(cols-r)]
        for i in range(r):
            wi=w[i*rows:(i+1)*rows]
            assert [dot(wi,[row[c] for row in A]) for c in pivots]==[int(i==j) for j in range(r)]
        counts[kind]+=1
print(f"PASS: 600 polynomial results, 300 linear-system certificates; classes {counts}")

#!/usr/bin/env python3
"""Independently verify complete complex root sets through exact coefficient identities."""
import json
import math
import random
import subprocess
import sys
from fractions import Fraction as F

def run(a,b,c):
    p=subprocess.run([sys.argv[1],"--json","quadratic",str(a),str(b),str(c)],text=True,capture_output=True,check=True,timeout=15)
    return json.loads(p.stdout)

rng=random.Random(50825)
cases=[(0,0,0),(0,0,1),(0,2,-3),(1,0,-2),(1,0,1),(1,-2,1),(-1,0,2),
       (1,0,-(2**500+1)**2),(F(1,7),F(2,9),F(-5,13))]
for _ in range(160):
    a=F(rng.randrange(-12,13),rng.randrange(1,10))
    b=F(rng.randrange(-12,13),rng.randrange(1,10))
    c=F(rng.randrange(-12,13),rng.randrange(1,10))
    cases.append((a,b,c))
for _ in range(60):
    a=F(rng.randrange(1,20),rng.randrange(1,15))
    p=F(rng.randrange(-30,31),rng.randrange(1,15))
    q=F(rng.randrange(-30,31),rng.randrange(1,15))
    cases.append((a,-a*(p+q),a*p*q))
for a,b,c in cases:
    a,b,c=map(F,(a,b,c))
    # CLI caps individual numeric literals at 256 digits; use a product expression for the large test.
    args=[str(a),str(b),str(c)]
    if len(args[2])>256:args[2]="-(2^500+1)^2"
    p=subprocess.run([sys.argv[1],"--json","quadratic",*args],text=True,capture_output=True,check=True,timeout=15)
    out=json.loads(p.stdout)
    if not a:
        if not b:
            assert out["solution"]==("ALL_COMPLEX" if not c else "NONE"),out
            assert out["status"]==("EXACT" if not c else "PROVEN_UNSAT"),out
        else:
            assert out["status"]=="EXACT" and list(map(F,out["roots"]))==[-c/b],out
        continue
    assert out["status"]=="EXACT",out
    z,d=F(out["center"]),F(out["radicand"])
    assert z==-b/(2*a) and d==(b*b-4*a*c)/(4*a*a),out
    assert -2*a*z==b and a*(z*z-d)==c
    roots=list(map(F,out["rational_roots"]))
    n=math.isqrt(abs(d.numerator));m=math.isqrt(d.denominator)
    if d>=0 and n*n==d.numerator and m*m==d.denominator:
        k=F(n,m)
        assert out["solution"]=="RATIONAL" and roots==([z] if not k else [z-k,z+k]),out
    else:
        assert not roots and out["solution"]==("COMPLEX_RADICAL" if d<0 else "REAL_RADICAL"),out
print(f"PASS: {len(cases)} independent quadratic root-set certificates")

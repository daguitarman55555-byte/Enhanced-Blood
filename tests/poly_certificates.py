#!/usr/bin/env python3
"""Independent Fraction polynomial oracle, including forged-certificate checks via native tests."""
import json
import random
import subprocess
import sys
from fractions import Fraction as F

def trim(p):
    p=list(map(F,p))
    while len(p)>1 and not p[-1]:p.pop()
    return p or [F(0)]

def add(a,b,sign=1):
    return trim([(a[i] if i<len(a) else 0)+sign*(b[i] if i<len(b) else 0) for i in range(max(len(a),len(b)))])

def mul(a,b):
    out=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):out[i+j]+=x*y
    return trim(out)

def divmod_poly(a,b):
    r=trim(a);b=trim(b)
    if b==[0]:raise ZeroDivisionError
    q=[F(0)]*max(1,len(r)-len(b)+1)
    while r!=[0] and len(r)>=len(b):
        k=len(r)-len(b);v=r[-1]/b[-1];q[k]=v
        r=add(r,[F(0)]*k+[v*x for x in b],-1)
    return trim(q),r

def gcd(a,b):
    a,b=trim(a),trim(b)
    while b!=[0]:_,r=divmod_poly(a,b);a,b=b,r
    return trim([x/a[-1] for x in a]) if a!=[0] else a

def cli(cmd,a,b):
    p=subprocess.run([sys.argv[1],"--json",cmd,str(len(a)),*map(str,a),*map(str,b)],text=True,capture_output=True,check=True,timeout=15)
    return json.loads(p.stdout)

rng=random.Random(19277)
cases=[([F(0)],[F(0)]),([F(0)],[F(7)]),([F(1)],[F(0)]),([F(2),F(0),F(0)],[F(2),F(0)])]
for _ in range(180):
    factor=trim([F(rng.randrange(-4,5),rng.randrange(1,6)) for _ in range(rng.randrange(1,5))])
    a=mul(factor,trim([F(rng.randrange(-8,9),rng.randrange(1,8)) for _ in range(rng.randrange(1,8))]))
    b=mul(factor,trim([F(rng.randrange(-8,9),rng.randrange(1,8)) for _ in range(rng.randrange(1,8))]))
    cases.append((a,b))
for a,b in cases:
    div=cli("poly-div",a,b)
    if trim(b)==[0]:assert div["status"]=="UNDEFINED",div
    else:
        assert div["status"]=="EXACT",div
        q,r=divmod_poly(a,b)
        assert trim(div["quotient"])==q and trim(div["remainder"])==r,(a,b,div)
    result=cli("poly-gcd",a,b)
    assert result["status"]=="EXACT",result
    d,sa,sb,ca,cb=[trim(result[k]) for k in ("gcd","bezout_a","bezout_b","cofactor_a","cofactor_b")]
    assert d==gcd(a,b),(a,b,result)
    assert mul(d,ca)==trim(a) and mul(d,cb)==trim(b)
    assert add(mul(sa,trim(a)),mul(sb,trim(b)))==d
    reduced=cli("rational-simplify",a,b)
    if trim(b)==[0]:
        assert reduced["status"]=="UNDEFINED",reduced
    else:
        assert reduced["status"]=="EXACT",reduced
        n,d,ex=[trim(reduced[k]) for k in ("numerator","denominator","excluded_zeros")]
        assert ex==trim(b) and d[-1]==1 and gcd(n,d)==[1],reduced
        assert mul(n,trim(b))==mul(d,trim(a)),reduced
        rg,rs,rt,ra,rb=[trim(reduced[k]) for k in ("gcd","bezout_a","bezout_b","cofactor_a","cofactor_b")]
        assert mul(rg,ra)==trim(a) and mul(rg,rb)==trim(b)
        assert add(mul(rs,trim(a)),mul(rt,trim(b)))==rg
print(f"PASS: {3*len(cases)} independent polynomial and rational-function results and certificates")

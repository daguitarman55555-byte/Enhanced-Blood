#!/usr/bin/env python3
"""Verify Sturm identities over independent Fraction arithmetic and known root sets."""
import json, random, subprocess, sys
from fractions import Fraction as F

def trim(p):
    p=list(map(F,p))
    while len(p)>1 and p[-1]==0:p.pop()
    return p or [F(0)]

def add(a,b):
    return trim([(a[i] if i<len(a) else 0)+(b[i] if i<len(b) else 0) for i in range(max(len(a),len(b)))])

def mul(a,b):
    c=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return trim(c)

def derivative(p):
    return trim([i*p[i] for i in range(1,len(p))])

def remainder(a,b):
    a,b=trim(a),trim(b)
    while a!=[0] and len(a)>=len(b):
        j=len(a)-len(b); q=a[-1]/b[-1]
        a=add(a,[0]*j+[-q*x for x in b])
    return a

def at(p,x):
    y=F(0)
    for c in reversed(p):y=y*x+c
    return y

def variations(chain,x):
    signs=[(v>0)-(v<0) for p in chain if (v:=at(p,x))]
    return sum(a!=b for a,b in zip(signs,signs[1:]))

def compare(x,root):
    # Compare rational x with exact rational or signed sqrt(k).
    sign,k=root
    if sign==0:return (x>k)-(x<k)
    if sign<0:return -compare(-x,(1,k))
    if x<0:return -1
    return (x*x>k)-(x*x<k)

def cli(p):
    r=subprocess.run([sys.argv[1],"--json","real-roots",*map(str,p)],text=True,capture_output=True,check=True,timeout=20)
    return json.loads(r.stdout)

rng=random.Random(491827)
cases=[([F(0)],None),([F(-7)],set()),([F(0),F(1)],{(0,F(0))}),([F(-2),0,1],{(-1,2),(1,2)}),
       ([F(1),0,1],set()),([F(0),F(0),F(1)],{(0,F(0))})]
# Extremely close rational roots, plus one precisely on a bisection boundary.
for exponent in (12,32,64,100):
    r=F(1,2**exponent)
    cases.append((mul(mul([0,1],[-r,1]),[-2*r,1]),{(0,F(0)),(0,r),(0,2*r)}))
for _ in range(200):
    p=[F(rng.choice((-3,-1,1,2)),rng.randrange(1,5))]
    roots=set()
    for j in range(rng.randrange(1,6)):
        nature=rng.randrange(3)
        if nature==0:
            r=F(rng.randrange(-8,9),rng.randrange(1,6))
            f=[-r,1];roots.add((0,r))
        elif nature==1:
            k=rng.choice((2,3,5,7));f=[-k,0,1];roots|={(-1,k),(1,k)}
        else:
            r=F(rng.randrange(-4,5),rng.randrange(1,6));f=[r*r+rng.randrange(1,5),-2*r,1]
        for i in range(rng.randrange(1,3)):p=mul(p,f)
    cases.append((p+[0]*rng.randrange(3),roots))

for p,roots in cases:
    result=cli(p)
    assert result["status"]=="EXACT",(p,result)
    if roots is None:
        assert result["solution"]=="ALL_REAL";continue
    p=trim(p); dp=derivative(p)
    sf,g,sa,sb,ca,cb=[trim(result[k]) for k in ("squarefree","gcd","bezout_a","bezout_b","cofactor_a","cofactor_b")]
    assert g[-1]==1 and sf==ca
    assert mul(g,ca)==p and mul(g,cb)==dp and add(mul(sa,p),mul(sb,dp))==g
    chain=[trim(x) for x in result["sturm_chain"]]
    assert chain[0]==sf and len(chain[-1])==1 and chain[-1][0]
    if len(sf)>1:assert chain[1]==derivative(sf)
    else:assert len(chain)==1
    for a,b,c in zip(chain,chain[1:],chain[2:]):
        # Later entries are positive multiples of the negated remainder.
        e=[-v for v in remainder(a,b)];k=c[-1]/e[-1]
        assert len(c)==len(e)<len(b) and k>0 and c==[k*v for v in e]
    bound=F(result["bound"])
    # |a_(n-i)/a_n| <= (B/2)^i for i >= 1 puts every root strictly inside (-B, B).
    n=len(sf)-1
    assert bound>0 and all(abs(sf[n-i]/sf[-1])<=(bound/2)**i for i in range(1,n+1))
    intervals=[tuple(map(F,i)) for i in result["intervals"]]
    assert len(intervals)==len(roots)==variations(chain,-bound)-variations(chain,bound),(p,result,roots)
    found=set();prev=-bound
    for a,b in intervals:
        assert prev<=a<b<=bound and variations(chain,a)-variations(chain,b)==1
        matches={r for r in roots if compare(a,r)<0 and compare(b,r)>=0}
        assert len(matches)==1 and not matches&found,(intervals,roots)
        found|=matches;prev=b
    assert found==roots
assert cli([1]*66)["status"]=="RESOURCE_LIMIT"
print(f"PASS: {len(cases)+1} independently verified real-root sets, Sturm certificates and limit case")

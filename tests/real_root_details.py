#!/usr/bin/env python3
"""Independent exact factor reconstruction, root labels and interval width checks."""
import json, random, subprocess, sys
from fractions import Fraction as F

def trim(p):
    p=list(map(F,p))
    while len(p)>1 and p[-1]==0:p.pop()
    return p or [F(0)]

def mul(a,b):
    c=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return trim(c)

def divmod_poly(a,b):
    r,b=trim(a),trim(b)
    assert b!=[0]
    q=[F(0)]*max(1,len(r)-len(b)+1)
    while r!=[0] and len(r)>=len(b):
        k=len(r)-len(b);v=r[-1]/b[-1];q[k]=v
        for j,y in enumerate(b):r[k+j]-=v*y
        r=trim(r)
    return trim(q),r

def gcd(a,b):
    while b!=[0]:a,b=b,divmod_poly(a,b)[1]
    return [x/a[-1] for x in a] if a!=[0] else a

def diff(a):return trim([i*a[i] for i in range(1,len(a))])

def evalp(p,x):
    v=F(0)
    for c in reversed(p):v=v*x+c
    return v

def variation(chain,x):
    signs=[(v>0)-(v<0) for p in chain if (v:=evalp(p,x))]
    return sum(a!=b for a,b in zip(signs,signs[1:]))

def compare(x,r):
    sign,k=r
    if sign==0:return (x>k)-(x<k)
    if sign<0:return -compare(-x,(1,k))
    if x<0:return -1
    return (x*x>k)-(x*x<k)

def cli(p,bits):
    proc=subprocess.run([sys.argv[1],"--json","real-roots-details",str(bits),*map(str,p)],capture_output=True,text=True,check=True,timeout=30)
    return json.loads(proc.stdout)

def verify(p,bits,known):
    got=cli(p,bits)
    assert got["status"]=="EXACT",(p,bits,got)
    p=trim(p);lead=F(got["leading"])
    assert lead==p[-1] and bits==got["precision_bits"]
    reconstructed=[lead];sq=[F(1)];previous=0
    for f in got["factors"]:
        q=trim(f["coefficients"]);m=f["multiplicity"]
        assert len(q)>1 and q[-1]==1 and m>previous
        assert gcd(q,diff(q))==[1] and gcd(q,sq)==[1]
        sq=mul(sq,q);previous=m
        for _ in range(m):reconstructed=mul(reconstructed,q)
    assert reconstructed==p
    cert=got["root_certificate"]
    chain=[trim(c) for c in cert["sturm_chain"]]; bound=F(cert["bound"])
    assert gcd(sq,chain[0])==sq and len(sq)==len(chain[0])
    intervals=[tuple(map(F,v)) for v in cert["intervals"]]
    labels=got["multiplicities"]
    assert len(intervals)==len(labels)==len(known)==variation(chain,-bound)-variation(chain,bound)
    seen=set()
    prior=-bound
    for (lo,hi),label in zip(intervals,labels):
        assert prior<=lo<hi<=bound and hi-lo<=F(1,2**bits)
        assert variation(chain,lo)-variation(chain,hi)==1
        matches=[r for r in known if compare(lo,r)<0 and compare(hi,r)>=0]
        assert len(matches)==1 and matches[0] not in seen and known[matches[0]]==label,(p,labels,known)
        seen.add(matches[0]);prior=hi
    assert seen==set(known)

rng=random.Random(71026)
cases=[([F(-7)],0,{}),([F(0),0,1],128,{(0,F(0)):2})]
for _ in range(80):
    p=[F(rng.choice([-3,-1,1,2]),rng.randrange(1,7))];known={}
    for root in rng.sample(range(-5,6),rng.randrange(0,4)):
        r=F(root,rng.randrange(1,4));m=rng.randrange(1,5)
        if (0,r) in known:continue
        known[(0,r)]=m
        for j in range(m):p=mul(p,[-r,1])
    for k in rng.sample([2,3,5,7],rng.randrange(0,3)):
        m=rng.randrange(1,4)
        for j in range(m):p=mul(p,[-k,0,1])
        known[(-1,k)]=known[(1,k)]=m
    for k in rng.sample([1,2,3,4],rng.randrange(0,2)):
        for j in range(rng.randrange(1,4)):p=mul(p,[k,0,1])
    cases.append((p+[0]*rng.randrange(3),rng.choice([0,8,16,32,64]),known))
# Close rational roots with unequal multiplicities.
for exponent in (12,32,64,100):
    a=F(1,2**exponent);b=2*a
    p=mul(mul([-a,1],[-a,1]),[-b,1])
    cases.append((p,exponent+4,{(0,a):2,(0,b):1}))
for p,bits,known in cases:verify(p,bits,known)
assert cli([0],8)["solution"]=="ALL_REAL"
assert cli([1,1],257)["status"]=="RESOURCE_LIMIT"
print(f"PASS: {len(cases)+2} detailed real root multiplicity, width and limit cases")

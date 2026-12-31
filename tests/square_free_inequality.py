#!/usr/bin/env python3
"""Check square-free factorizations, root multiplicities and polynomial inequalities.

Polynomials are built from known factors, so every expected answer comes from the construction and
exact Fraction evaluation, never from the solver under test.
"""
import json, random, subprocess, sys
from fractions import Fraction as F
def cli(*a):
    r=subprocess.run([sys.argv[1],"--json",*map(str,a)],text=True,capture_output=True,check=True,timeout=30)
    return json.loads(r.stdout)
def trim(p):
    p=list(map(F,p))
    while len(p)>1 and p[-1]==0:p.pop()
    return p
def mul(a,b):
    c=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return trim(c)
def add(a,b):
    n=max(len(a),len(b));return trim([(a[i] if i<len(a) else 0)+(b[i] if i<len(b) else 0) for i in range(n)])
def at(p,x):
    y=F(0)
    for c in reversed(p):y=y*x+c
    return y
def cmp(x,r):
    """Sign of rational x minus r, where r is (0, rational) or (+-1, k) for +-sqrt(k)."""
    s,k=r
    if s==0:return (x>k)-(x<k)
    if s<0:return -cmp(-x,(1,k))
    return -1 if x<0 else (x*x>k)-(x*x<k)
approx=lambda r:float(r[1]) if r[0]==0 else r[0]*float(r[1])**.5
rng=random.Random(20260107);n=0
OPS={"lt":lambda v:v<0,"le":lambda v:v<=0,"gt":lambda v:v>0,"ge":lambda v:v>=0}
for trial in range(150):
    lead=F(rng.choice((-5,-1,1,2,7)),rng.randrange(1,5));p=[lead];roots={};want={}
    for _ in range(rng.randrange(0,5)):
        k=rng.randrange(3);m=rng.randrange(1,5)
        if k==0:
            r=F(rng.randrange(-9,10),rng.randrange(1,6));key=("r",r);f=[-r,1];rs=[(0,r)]
        elif k==1:
            q=rng.choice((2,3,5,7,11));key=("s",q);f=[-q,0,1];rs=[(-1,q),(1,q)]
        else:
            r=F(rng.randrange(-4,5));q=rng.randrange(1,6);key=("c",r,q);f=[r*r+q,-2*r,1];rs=[]
        if key in want:continue
        want[key]=(m,f)
        for _ in range(m):p=mul(p,f)
        for x in rs:roots[x]=m
    out=cli("square-free",*p);assert out["status"]=="EXACT",out
    assert F(out["leading"])==lead
    exp={}
    for m,f in want.values():exp[m]=mul(exp.get(m,[F(1)]),f)
    got={i+1:trim(f) for i,f in enumerate(out["factors"]) if trim(f)!=[1]}
    assert got==exp,(p,got,exp)
    rad=trim(out["radical"]);d=trim([i*rad[i] for i in range(1,len(rad))] or [0])
    assert add(mul(trim(out["bezout_a"]),rad),mul(trim(out["bezout_b"]),d))==[1]
    order=sorted(roots,key=approx)
    rr=cli("real-roots",*p);assert rr["multiplicities"]==[roots[x] for x in order],(p,rr)
    for (lo,hi),x in zip(rr["intervals"],order):assert cmp(F(lo),x)<0<=cmp(F(hi),x)
    # Rational points between consecutive roots, found by bisection against the exact roots.
    pts=[]
    if order:
        pts.append(F(int(approx(order[0]))-3))
        for a,b in zip(order,order[1:]):
            lo,hi=F(int(approx(a))-2),F(int(approx(b))+2)
            while True:
                mid=(lo+hi)/2
                if cmp(mid,a)<=0:lo=mid
                elif cmp(mid,b)>=0:hi=mid
                else:pts.append(mid);break
        pts.append(F(int(approx(order[-1]))+3))
    else:pts=[F(0)]
    for op,holds in OPS.items():
        s=cli("inequality",op,*p);assert s["status"]=="EXACT",s
        closed=op in("le","ge");assert s["endpoints_included"]==closed
        pieces=s["solution"]
        def member(pos):                       # pos: 2*i for the i-th gap, 2*i+1 for the i-th root
            for a,b in pieces:
                lo=-1 if a is None else 2*a+1;hi=10**9 if b is None else 2*b+1
                if lo<pos<hi or (closed and pos in(lo,hi)):return True
            return False
        for i,x in enumerate(pts):assert member(2*i)==holds(at(p,x)),(p,op,s,i)
        for i in range(len(order)):assert member(2*i+1)==holds(0),(p,op,s,i)
        # Closed pieces are maximal and disjoint.
        ends=[(-1 if a is None else a,10**9 if b is None else b) for a,b in pieces]
        assert all(x[1]<y[0] or (not closed and x[1]==y[0]) for x,y in zip(ends,ends[1:])),(s,)
        n+=1
for op,e in (("lt",[]),("ge",[[None,None]])):assert cli("inequality",op,0,0)["solution"]==e
assert cli("square-free",0)["status"]=="UNDEFINED" and cli("inequality","eq",1,1)["status"]=="INVALID"
# Dense inputs at the documented degree limit must be solved, not refused.
for d in (32,48,64):
    p=[rng.randrange(-9,10) or 1 for _ in range(d+1)];r=cli("real-roots",*p);assert r["status"]=="EXACT",(d,r)
    assert all(at(p,F(a))*at(p,F(b))<=0 for a,b in r["intervals"])
print(f"PASS: 150 square-free factorizations with multiplicities, {n} inequalities, dense degree-64 roots")

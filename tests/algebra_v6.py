#!/usr/bin/env python3
"""Check factorization, complex root boxes, matrix facts and rational limits on constructed inputs."""
import cmath, json, math, random, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as F
from itertools import permutations
EXE=sys.argv[1];SEED=int(sys.argv[2]) if len(sys.argv)>2 else 11
def cli(*a):
    r=subprocess.run([EXE,"--json",*map(str,a)],text=True,capture_output=True,timeout=100)
    assert r.returncode==0,(a,r.returncode,r.stderr[-800:])
    return json.loads(r.stdout)
def mul(a,b):
    c=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return c
def div(a,b):
    a=a[:];q=[0]*(len(a)-len(b)+1)
    for i in reversed(range(len(q))):
        q[i]=a[i+len(b)-1]//b[-1]
        for j,y in enumerate(b):a[i+j]-=q[i]*y
    assert not any(a);return q
def cyclotomic(n):
    p=[-1]+[0]*(n-1)+[1]
    for d in range(1,n):
        if n%d==0:p=div(p,cyclotomic(d))
    return p
# Irreducible by theorem: cyclotomic, Eisenstein, primitive linear, and Swinnerton-Dyer polynomials,
# which split into factors of degree at most 2 modulo every prime.
POOL=[cyclotomic(n) for n in range(1,22) if len(cyclotomic(n))<=13]
POOL+=[[2,4,0,6,1],[3,0,0,0,0,2],[5,10,-5,0,0,0,7],[-7,0,0,0,0,0,0,0,1],[6,-2,4,0,2,3]]
POOL+=[[a,b] for a,b in((1,2),(-3,5),(7,1),(-1,4),(0,1))]
POOL+=[[1,0,-10,0,1],[576,0,-960,0,352,0,-40,0,1]]
def key(p):return (len(p),p[::-1])
def factor_case(i):
    rng=random.Random(SEED*1009+i);want={};deg=0
    c=F(rng.choice((-3,-1,1,2,5)),rng.randrange(1,5));p=[c]
    for _ in range(rng.randrange(1,5)):
        g=rng.choice(POOL);m=rng.choice((1,1,1,2,3))
        if deg+m*(len(g)-1)>32 or tuple(g) in want:continue
        want[tuple(g)]=m;deg+=m*(len(g)-1)
        for _ in range(m):p=mul(p,g)
    o=cli("factor",*p);assert o["status"]=="EXACT",(want,o)
    got={tuple(int(x) for x in f):m for f,m in zip(o["factors"],o["multiplicities"])}
    assert got==want and F(o["content"])==c,(want,o)
def complex_case(i):
    rng=random.Random(SEED*2003+i);roots=set();p=[F(1)]
    for _ in range(rng.randrange(1,6)):
        a=F(rng.randrange(-12,13),rng.randrange(1,4));b=F(rng.randrange(0,9),rng.randrange(1,4))
        if (a,b) in roots:continue
        for _ in range(rng.choice((1,1,2))):p=mul(p,[-a,1] if b==0 else [a*a+b*b,-2*a,1])
        roots|={(a,b),(a,-b)}
    check_boxes(cli("complex-roots",*p),[(a,b) for a,b in roots])
def check_boxes(o,roots):
    assert o["status"]=="EXACT",o
    boxes=[tuple(map(F,b)) for b in o["boxes"]];assert len(boxes)==len(roots),(roots,boxes)
    for a,b in roots:assert sum(x0<a<x1 and y0<b<y1 for x0,x1,y0,y1 in boxes)==1,(a,b)
    for i,p in enumerate(boxes):
        for q in boxes[:i]:assert p[1]<=q[0] or q[1]<=p[0] or p[3]<=q[2] or q[3]<=p[2]
def det(m):
    n=len(m);t=F(0)
    for s in permutations(range(n)):
        v=F((-1)**sum(s[i]>s[j] for i in range(n) for j in range(i+1,n)))
        for i in range(n):v*=m[i][s[i]]
        t+=v
    return t
def matmul(a,b):return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
def at(p,x):
    y=F(0)
    for c in reversed(p):y=y*x+c
    return y
def matrix_case(i):
    rng=random.Random(SEED*3001+i);n=rng.randrange(1,6)
    m=[[F(rng.randrange(-6,7),rng.randrange(1,4)) if rng.random()<.8 else F(0) for _ in range(n)] for _ in range(n)]
    if i%5==0 and n>1:m[-1]=[2*x for x in m[0]]
    o=cli("matrix",n,*[x for r in m for x in r]);p=[F(x) for x in o["charpoly"]]
    assert o["status"]=="EXACT" and len(p)==n+1 and p[-1]==1 and F(o["determinant"])==det(m)
    for k in range(n):assert at(p,F(k,3))==det([[(F(k,3) if a==b else 0)-m[a][b] for b in range(n)] for a in range(n)])
    if det(m):
        inv=[F(x) for x in o["inverse"]];inv=[inv[n*a:n*a+n] for a in range(n)]
        assert matmul(m,inv)==[[F(a==b) for b in range(n)] for a in range(n)]
    else:assert o["inverse"]==[]
def eigen_case(i):
    rng=random.Random(SEED*4001+i);n=rng.randrange(6,17);d=sorted(rng.randrange(-5,6) for _ in range(n))
    m=[[F(d[a]) if a==b else F(0) for b in range(n)] for a in range(n)]
    for _ in range(2*n):                     # conjugation by elementary matrices keeps the spectrum
        a,b=rng.sample(range(n),2);k=rng.choice((-1,1))
        for j in range(n):m[a][j]+=k*m[b][j]
        for j in range(n):m[j][b]-=k*m[j][a]
    o=cli("matrix",n,*[x for r in m for x in r]);assert o["status"]=="EXACT",o
    ev=sorted(set(d));assert o["multiplicities"]==[d.count(v) for v in ev]
    assert all(F(a)<v<=F(b) for (a,b),v in zip(o["real_eigenvalue_intervals"],ev))
def limit_case(i):
    rng=random.Random(SEED*5003+i);x=F(rng.randrange(-3,4),rng.randrange(1,3))
    def poly(z):
        p=[F(rng.choice((-2,-1,1,3)))]
        for _ in range(z):p=mul(p,[-x,1])
        for _ in range(rng.randrange(0,3)):p=mul(p,[F(rng.randrange(-4,5)),F(rng.choice((-1,1,2)))])
        return p
    a,b=poly(rng.randrange(0,4)),poly(rng.randrange(0,4))
    where=rng.choice((x,x,x,"inf","-inf"));o=cli("rational-limit",where,len(a),*a,*b);assert o["status"]=="EXACT",o
    for side,sgn in(("left",-1),("right",1)):
        # Far closer to the limit point than any other root or pole can be.
        q=x+sgn*F(1,10**30) if where==x else F(10)**30*(1 if where=="inf" else -1)
        v=at(a,q)/at(b,q);got=o[side]
        if got=="inf":assert v>10**20
        elif got=="-inf":assert v<-10**20
        else:assert abs(v-F(got))<F(1,10**20),(a,b,where,o)
with ThreadPoolExecutor(12) as pool:
    for f,n in((factor_case,200),(complex_case,120),(matrix_case,200),(eigen_case,24),(limit_case,200)):list(pool.map(f,range(n)))
for n in(5,7,12,16,20,24):
    p=cyclotomic(n);check_boxes(cli("complex-roots",*p),[(F(z.real),F(z.imag)) for k in range(n) if math.gcd(k,n)==1 for z in[cmath.exp(2j*math.pi*k/n)]])
assert cli("factor",0)["status"]=="UNDEFINED" and cli("factor",3)["factors"]==[] and cli("matrix",2,1,2,3)["status"]=="INVALID"
print("PASS: 200 factorizations, 126 complex isolations, 224 matrices, 200 rational limits")

#!/usr/bin/env python3
"""Independent rational-polynomial algebra, domain-set and derivative oracle."""
import json, random, subprocess, sys
from fractions import Fraction as F

def trim(p):
    p=list(map(F,p))
    while len(p)>1 and not p[-1]:p.pop()
    return p or [F(0)]

def add(a,b,sign=1):
    return trim([(a[i] if i<len(a) else 0)+sign*(b[i] if i<len(b) else 0) for i in range(max(len(a),len(b)))])

def mul(a,b):
    c=[F(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):c[i+j]+=x*y
    return trim(c)

def divide(a,b):
    r=trim(a);b=trim(b)
    if b==[0]:raise ZeroDivisionError
    q=[F(0)]*max(1,len(r)-len(b)+1)
    while r!=[0] and len(r)>=len(b):
        k=len(r)-len(b);v=r[-1]/b[-1];q[k]=v
        r=add(r,[F(0)]*k+[v*x for x in b],-1)
    return trim(q),r

def gcd(a,b):
    a,b=trim(a),trim(b)
    while b!=[0]:a,b=b,divide(a,b)[1]
    return [x/a[-1] for x in a] if a!=[0] else a

def deriv(p):return trim([i*p[i] for i in range(1,len(p))])
def sf(p):return divide(p,gcd(p,deriv(p)))[0] if p!=[0] else p
def monic(p):return [x/p[-1] for x in p] if p!=[0] else p
def power(p,k):
    out=[F(1)]
    for _ in range(k):out=mul(out,p)
    return out

def at(p,x):
    v=F(0)
    for a in reversed(p):v=v*x+a
    return v

def domain(ps):
    p=[F(1)]
    for q in ps:
        if q==[0]:return q
        p=mul(p,q)
    return monic(sf(p))

# Tree oracle leaves and binary nodes; power exponent is an integer literal.
def fmt(t):
    if not isinstance(t,tuple):return f"({t})" if isinstance(t,int) and t<0 else str(t)
    op,a,b=t
    return f"({fmt(a)}{op}{fmt(b)})"

def calc(t):
    if not isinstance(t,tuple):return ([F(0),F(1)] if t=="x" else [F(t)]),[F(1)],[F(1)]
    op,a,b=t; n,d,e=calc(a)
    if op=="^":
        if b<0:
            if n==[0]:raise ZeroDivisionError
            return power(d,-b),power(n,-b),mul(e,n)
        return power(n,b),power(d,b),e
    m,k,h=calc(b); e=mul(e,h)
    if op=="/":
        if m==[0]:raise ZeroDivisionError
        return mul(n,k),mul(d,m),mul(e,m)
    if op=="*":return mul(n,m),mul(d,k),e
    return add(mul(n,k),mul(m,d),1 if op=="+" else -1),mul(d,k),e

def rational_derivative(n,d):
    return add(mul(deriv(n),d),mul(n,deriv(d)),-1),mul(d,d)

def cli(*args):
    p=subprocess.run([sys.argv[1],"--json",*map(str,args)],text=True,capture_output=True,check=True,timeout=20)
    return json.loads(p.stdout)

def verify(result,n,d,e):
    assert result["status"]=="EXACT",result
    a,b=map(trim,(result["numerator"],result["denominator"]))
    assert b[-1]==1 and gcd(a,b)==[1] and mul(a,d)==mul(n,b),(result,n,d)
    assert domain([trim(p) for p in result["excluded_polynomials"]])==monic(sf(e)),(result,e)

rng=random.Random(10829)
def tree(depth):
    if depth==0 or rng.randrange(4)==0:return rng.choice(["x","x",-3,-2,-1,0,1,2,3])
    op=rng.choice(["+","-","*","/","^"])
    return op,tree(depth-1),rng.randrange(-2,4) if op=="^" else tree(depth-1)
count=0
for t in [("/","x","x"),("^",("/","x","x"),0),("/",1,("/",1,"x")),("/",0,("-","x","x"))]+[tree(3) for _ in range(170)]:
    expr=fmt(t)
    try:n,d,e=calc(t)
    except ZeroDivisionError:
        assert cli("symbolic",expr)["status"]=="UNDEFINED",expr
        count+=1;continue
    verify(cli("symbolic",expr),n,d,e);count+=1
    order=rng.randrange(4)
    for _ in range(order):n,d=rational_derivative(n,d)
    verify(cli("symbolic-diff",order,expr),n,d,e);count+=1
    n,d,e=calc(t)
    x=F(rng.randrange(-3,4),rng.randrange(1,4))
    got=cli("symbolic-at",x,expr)
    if not at(e,x):assert got["status"]=="UNDEFINED",(expr,got)
    else:assert got["status"]=="EXACT" and F(got["value"])==at(n,x)/at(d,x),(expr,x,got)
    count+=1
for expr,expect in [("-x^2+2^3^2",["512","0","-1"]),("x^(1+2)",["0","0","0","1"]),("x^(x-x+2)",["0","0","1"])]:
    got=cli("symbolic",expr);assert got["status"]=="EXACT" and got["numerator"]==expect;count+=1
for expr,status in [("x^x","UNSUPPORTED"),("x^(1/2)","UNSUPPORTED"),("1/0+","INVALID"),("x^x+","INVALID"),("x^257","RESOURCE_LIMIT"),("x^(-1)","EXACT"),("2x","INVALID")]:
    assert cli("symbolic",expr)["status"]==status,expr;count+=1
# Independently derive allowed polynomial for factored equations and check intervals.
for _ in range(80):
    roots=set(rng.sample(range(-5,6),rng.randrange(1,6)))
    holes=set(rng.sample(range(-5,6),rng.randrange(1,6)))
    p="*".join(f"(x-({r}))^{rng.randrange(1,4)}" for r in sorted(roots))
    q="*".join(f"(x-({r}))" for r in sorted(holes))
    expr=f"({p})*({q})/({q})"
    got=cli("symbolic-solve",expr)
    allowed=roots-holes
    assert got["status"]==("EXACT" if allowed else "PROVEN_UNSAT"),(expr,got)
    polynomial=trim(got["allowed_polynomial"])
    expected=[F(1)]
    for r in sorted(allowed):expected=mul(expected,[-r,1])
    assert monic(polynomial)==expected
    intervals=[list(map(F,p)) for p in got["root_certificate"]["intervals"]]
    assert len(intervals)==len(allowed)
    for (lo,hi),r in zip(intervals,sorted(allowed)):assert lo<r<=hi
    count+=1
got=cli("symbolic-solve","(x-x)/x")
assert got["solution"]=="ALL_DOMAIN" and domain([trim(p) for p in got["excluded_polynomials"]])==[0,1];count+=1
# Exercise the bounded recurrence fallback: raw D^31 is degree 310,
# whereas stepwise cancellation yields x^40, within the published budget.
from math import prod
got=cli("symbolic-diff",30,"1/x^10")
assert got["status"]=="EXACT" and trim(got["numerator"])==[prod(range(10,40))] and trim(got["denominator"])==[F(0)]*40+[F(1)]
assert domain([trim(p) for p in got["excluded_polynomials"]])==[0,1]
count+=1

# Exact zeros of the reduced numerator retain multiplicity unless excluded by
# the original domain. Use independent factored generators and Sturm checks.
def variation(chain,x):
    signs=[(v>0)-(v<0) for p in chain if (v:=at(p,x))]
    return sum(a!=b for a,b in zip(signs,signs[1:]))
def compare_root(x,r):
    sign,k=r
    if sign==0:return (x>k)-(x<k)
    if sign<0:return -compare_root(-x,(1,k))
    if x<0:return -1
    return (x*x>k)-(x*x<k)
for _ in range(72):
    # Rational, irrational and purely nonreal factors, independently selected.
    candidates=[(f"(x-({r}))",[-r,1],[(0,F(r))]) for r in range(-4,5)]
    candidates += [(f"(x^2-{k})",[-k,0,1],[(-1,F(k)),(1,F(k))]) for k in (2,3,5)]
    candidates += [(f"(x^2+{k})",[k,0,1],[]) for k in (1,2)]
    selected=rng.sample(candidates,rng.randrange(1,6))
    holes=rng.sample(candidates,rng.randrange(0,5))
    excluded={item[0] for item in holes}
    numerator=[F(1)];expected=[F(1)];known={};terms=[]
    for name,q,roots in selected:
        m=rng.randrange(1,5)
        terms.append(f"{name}^{m}")
        numerator=mul(numerator,power(q,m))
        if name not in excluded:
            expected=mul(expected,power(q,m))
            known.update({r:m for r in roots})
    hole_expr="*".join(x[0] for x in holes) or "1"
    expr=f"({'*'.join(terms)})*({hole_expr})/({hole_expr})"
    bits=rng.choice([0,8,24,48])
    got=cli("symbolic-solve-details",bits,expr)
    assert got["status"]==("EXACT" if known else "PROVEN_UNSAT"),(expr,got)
    assert trim(got["numerator"])==numerator and trim(got["denominator"])==[1]
    assert got["precision_bits"]==bits and trim(got["allowed_polynomial"])==expected
    reconstructed=[F(got["leading"])];squarefree=[F(1)];previous=0
    for f in got["factors"]:
        q,m=trim(f["coefficients"]),f["multiplicity"]
        assert len(q)>1 and q[-1]==1 and m>previous
        assert gcd(q,deriv(q))==[1] and gcd(q,squarefree)==[1]
        reconstructed=mul(reconstructed,power(q,m));squarefree=mul(squarefree,q);previous=m
    assert reconstructed==expected
    domain_expected=[F(1)]
    for _,q,_ in holes:domain_expected=mul(domain_expected,q)
    assert domain([trim(q) for q in got["excluded_polynomials"]])==monic(sf(domain_expected))
    cert=got["root_certificate"];chain=[trim(c) for c in cert["sturm_chain"]]
    assert monic(chain[0])==squarefree and len(chain[-1])==1 and chain[-1][0]
    if len(chain)>1:assert chain[1]==deriv(chain[0])
    for a,b,c in zip(chain,chain[1:],chain[2:]):
        e=[-v for v in divide(a,b)[1]];k=c[-1]/e[-1]
        assert len(c)==len(e)<len(b) and k>0 and c==[k*v for v in e]
    bound=F(cert["bound"]);intervals=[tuple(map(F,c)) for c in cert["intervals"]]
    assert len(intervals)==len(got["multiplicities"])==len(known)==variation(chain,-bound)-variation(chain,bound)
    seen=set();prior=-bound
    for (lo,hi),m in zip(intervals,got["multiplicities"]):
        assert prior<=lo<hi<=bound and hi-lo<=F(1,2**bits)
        assert variation(chain,lo)-variation(chain,hi)==1
        matches=[r for r in known if compare_root(lo,r)<0 and compare_root(hi,r)>=0]
        assert len(matches)==1 and matches[0] not in seen and known[matches[0]]==m
        seen.add(matches[0]);prior=hi
    assert seen==set(known)
    count+=1
for expr,bits,expected_status in [("x^65",8,"RESOURCE_LIMIT"),("x",257,"RESOURCE_LIMIT"),("x^x",8,"UNSUPPORTED"),("1/(x-x)",8,"UNDEFINED"),("x+",8,"INVALID")]:
    assert cli("symbolic-solve-details",bits,expr)["status"]==expected_status
    count+=1
got=cli("symbolic-solve-details",32,"(x-x)/x")
assert got["solution"]=="ALL_DOMAIN" and domain([trim(p) for p in got["excluded_polynomials"]])==[0,1]
count+=1
print(f"PASS: {count} symbolic rational algebra, derivative, domain and equation-solving comparisons")


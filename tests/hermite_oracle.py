#!/usr/bin/env python3
"""Independent Fraction verification of native Hermite integration; run after build."""
import json
import pathlib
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
    r,b=trim(a),trim(b)
    if b==[0]:raise ZeroDivisionError
    q=[F(0)]*max(1,len(r)-len(b)+1)
    while r!=[0] and len(r)>=len(b):
        j=len(r)-len(b);v=r[-1]/b[-1];q[j]=v
        r=add(r,[F(0)]*j+[v*x for x in b],-1)
    return trim(q),r

def gcd(a,b):
    a,b=trim(a),trim(b)
    while b!=[0]:a,b=b,divmod_poly(a,b)[1]
    return trim([x/a[-1] for x in a]) if a!=[0] else a

def diff(a):return trim([i*a[i] for i in range(1,len(a))])

def horner(p):
    result=f"({p[-1]})"
    for c in reversed(p[:-1]):
        result=f"({result}*x+({c}))"
    return result

def cli(expr):
    r=subprocess.run([sys.argv[1],"--json","symbolic-integrate",expr],capture_output=True,text=True,check=True,timeout=30)
    return json.loads(r.stdout)

def domain(exclusions):
    product=[F(1)]
    for p in exclusions:product=mul(product,trim(p))
    assert product!=[0]
    sq,rem=divmod_poly(product,gcd(product,diff(product)))
    assert rem==[0]
    return trim([x/sq[-1] for x in sq])

def verify(got,n,d):
    assert got["status"]=="EXACT" and got["kind"]=="rational_antiderivative",got
    assert trim(got["numerator"])==n and trim(got["denominator"])==d
    p,u,v,s,w,c=[trim(got[k]) for k in ("polynomial","rational_numerator","rational_denominator","squarefree_denominator","simple_numerator","residue_polynomial")]
    assert d==mul(v,s) and v==gcd(d,diff(d)) and gcd(s,diff(s))==[1]
    assert p[0]==0 and v[-1]==s[-1]==1
    assert u==[0] or len(u)<len(v)
    assert w==[0] or len(w)<len(s)
    assert c==[0] or len(c)<len(s)
    assert divmod_poly(mul(c,diff(s)),s)[1]==w
    vv=mul(v,v)
    first=mul(diff(p),mul(vv,s))
    second=mul(add(mul(diff(u),v),mul(u,diff(v)),-1),s)
    third=mul(w,vv)
    assert mul(n,v)==add(add(first,second),third)
    return s

fixtures=json.loads((pathlib.Path(__file__).parent/"fixtures/hermite_reference.json").read_text())
for case in fixtures["cases"]:
    n,d=[trim(case["input"][k]) for k in ("numerator","denominator")]
    expr=f"({horner(n)})/({horner(d)})"
    assert len(expr)<=1024
    got=cli(expr)
    sq=verify(got,n,d)
    assert domain(got["excluded_polynomials"])==sq
    for k,v in case["certificate"].items():assert trim(got[k])==trim(v),(k,expr,got)
# Original domain may be more restricted than the reduced denominator.
got=cli("(x^2-1)/(x-1)")
verify(got,[F(1),F(1)],[F(1)])
assert domain(got["excluded_polynomials"])==[-1,1]
got=cli("(1/x)^0")
verify(got,[F(1)],[F(1)])
assert domain(got["excluded_polynomials"])==[0,1]
for expr,status in [("1/0","UNDEFINED"),("x^x","UNSUPPORTED"),("1/x^18","RESOURCE_LIMIT"),("x+","INVALID")]:
    assert cli(expr)["status"]==status,(expr,status)
print(f"PASS: {len(fixtures['cases'])+6} native integration certificate, domain and limit cases")

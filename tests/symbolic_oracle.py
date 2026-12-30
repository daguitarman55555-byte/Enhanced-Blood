#!/usr/bin/env python3
"""Independent checks of the symbolic commands.

Expected values come from evaluating random expression trees here with 90-digit decimals or exact
Fractions, and derivatives from forward-mode dual numbers. The tool's text output is evaluated by
the same evaluator; none of its rewriting rules are reused.
"""
import json, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D, DefaultContext, setcontext
from fractions import Fraction as F
DefaultContext.prec=90;setcontext(DefaultContext.copy())     # worker threads copy DefaultContext
EXE=sys.argv[1];SEED=int(sys.argv[2]) if len(sys.argv)>2 else 7
def cli(*a):
    r=subprocess.run([EXE,"--json",*map(str,a)],text=True,capture_output=True,timeout=60)
    assert r.returncode==0,(a,r.returncode,r.stderr[-800:])
    return json.loads(r.stdout)
def atan_inv(n):
    s=t=D(1)/n;k=1
    while abs(t)>D(10)**-95:
        t=-t/(n*n);k+=2;s+=t/k
    return s
PI=16*atan_inv(5)-4*atan_inv(239)
def sincos(x):
    x=x-(x/(2*PI)).to_integral_value()*2*PI
    s=c=D(0);t=D(1);k=0
    while abs(t)>D(10)**-95 or k<8:
        if k%4==0:c+=t
        elif k%4==1:s+=t
        elif k%4==2:c-=t
        else:s-=t
        k+=1;t=t*x/k
    return tuple(D(0) if abs(v)<D(10)**-60 else v for v in(s,c))     # exact zeros at multiples of pi/2
class Undefined(Exception):pass
class Dual:
    """value + derivative * epsilon"""
    def __init__(s,v,d=0):s.v=v;s.d=d if isinstance(d,(D,F)) else type(v)(d)
    @staticmethod
    def of(x,like):return x if isinstance(x,Dual) else Dual(type(like.v)(x))
    def __add__(a,b):b=Dual.of(b,a);return Dual(a.v+b.v,a.d+b.d)
    def __sub__(a,b):b=Dual.of(b,a);return Dual(a.v-b.v,a.d-b.d)
    def __mul__(a,b):b=Dual.of(b,a);return Dual(a.v*b.v,a.d*b.v+a.v*b.d)
    def __truediv__(a,b):
        b=Dual.of(b,a)
        # Decimal noise such as sin(pi) = 3e-89 stands for an exact zero.
        if b.v==0 or isinstance(b.v,D) and abs(b.v)<D(10)**-60:raise Undefined
        return Dual(a.v/b.v,(a.d*b.v-a.v*b.d)/(b.v*b.v))
    def __neg__(a):return Dual(-a.v,-a.d)
    def __pow__(a,n):
        assert n.v==int(n.v);n=int(n.v);r=Dual(type(a.v)(1))
        for _ in range(abs(n)):r=r*a
        return Dual(type(a.v)(1))/r if n<0 else r
def fn(name):
    def call(x):
        if name=="sin":s,c=sincos(x.v);return Dual(s,c*x.d)
        if name=="cos":s,c=sincos(x.v);return Dual(c,-s*x.d)
        if name=="exp":
            if abs(x.v)>200:raise Undefined
            e=x.v.exp();return Dual(e,e*x.d)
        if name=="ln":
            if x.v<=0:raise Undefined
            return Dual(x.v.ln(),x.d/x.v)
        if x.v<=0:raise Undefined
        r=x.v.sqrt();return Dual(r,x.d/(2*r))
    return call
FN={n:fn(n) for n in("sin","cos","exp","ln","sqrt")}
def value(text,env,by=None,T=D):
    src=re.sub(r"\b\d+\b",lambda m:f"N({m[0]})",text).replace("^","**")
    names={k:Dual(T(v.numerator)/T(v.denominator) if T is D else v,T(1 if k==by else 0)) for k,v in env.items()}
    return eval(src,{"__builtins__":{}},{"N":lambda n:Dual(T(n)),"pi":Dual(PI),**FN,**names})
def close(a,b):return a==b if isinstance(a,F) else abs(a-b)<=D(10)**-45*(1+abs(a)+abs(b))
def expr(rng,depth,rational):
    if depth==0 or rng.random()<.12:
        return rng.choice(["x","y","x","y",str(rng.randrange(1,8)),f"({rng.randrange(1,7)}/{rng.randrange(2,6)})"]+([] if rational else ["pi"]))
    k=rng.randrange(6 if rational else 9);a=expr(rng,depth-1,rational)
    if k<4:
        b=expr(rng,depth-1,rational);return f"({a} {'+-*/'[k]} {b})"
    if k==4:return f"({a})^{rng.choice((2,3,2,'(-1)','(-2)'))}"
    if k==5:return f"(-{a})"
    return f"{rng.choice(('sin','cos','exp','ln','sqrt'))}({a})"
def point(rng):return {v:F(rng.randrange(-30,31) or 1,rng.randrange(7,20)) for v in "xy"}
def holds(cond,env,T):
    e,op,_=cond.rsplit(" ",2)
    v=value(e,env,None,T).v
    return {"!=":abs(v)>D(10)**-60 if T is D else v!=0,">":v>0,">=":v>=0}[op]
def trial(i):
    rng=random.Random(SEED*100003+i);rational=i%2==0;T=F if rational else D
    e=expr(rng,rng.randrange(1,5),rational);n=0
    outs={"simplify":cli("simplify",e),"expand":cli("expand",e),"diff":cli("diff","x",e)}
    kinds={o["status"] for o in outs.values()}
    assert kinds<={"EXACT","CONDITIONAL","UNDEFINED","RESOURCE_LIMIT"},(e,outs)
    s=outs["simplify"];defined=0
    for _ in range(6):
        env=point(rng)
        try:want=value(e,env,"x",T)
        except (Undefined,ZeroDivisionError):
            continue
        defined+=1
        assert s["status"]!="UNDEFINED" or T is D,(e,env)
        for name,o in outs.items():
            if o["status"] not in("EXACT","CONDITIONAL"):continue
            # Conditions must hold at every point where the written expression is defined.
            if name!="diff":assert all(holds(c,env,T) for c in o["conditions"]),(e,env,o)
            elif not all(holds(c,env,T) for c in o["conditions"]):continue
            got=value(o["value"],env,None,T).v
            assert close(got,want.d if name=="diff" else want.v),(name,e,env,o["value"])
            n+=1
    if s["status"] in("EXACT","CONDITIONAL"):
        assert cli("simplify",s["value"])["value"]==s["value"],(e,s)      # canonical text is a fixed point
        if defined:
            assert cli("equal",e,s["value"])["status"]=="PROVEN_EQUAL",(e,s)
            v=cli("equal",e,f"({e}) + 1/7")["status"];assert v=="PROVEN_DIFFERENT",(e,v)
            if rational:
                v=cli("equal",e,f"({e}) + x*y^2 - x/9")["status"];assert v in("PROVEN_DIFFERENT","RESOURCE_LIMIT"),(e,v)
    return n
with ThreadPoolExecutor(12) as pool:checked=sum(pool.map(trial,range(400)))
assert checked>2500,checked
rng=random.Random(SEED)
# Antiderivatives, differentiated by dual numbers.
CASES=["x^3 - 2*x + 1/3","1/x","1/(2*x+3)","(3*x-1)^4","(x+1)^(-3)","exp(3*x)","sin(2*x+1)","cos(1-x)","x^3*exp(-x)","x^2*sin(3*x)","x^4*cos(x/2)",
 "ln(2*x+1)","sqrt(3*x+2)","y*x^2*exp(y*x)","(x+1)*(x-2)*(x+y)","sin(y)*x","x*exp(x)*(x+1)","pi*x + 1/x^2","exp(2*x)*exp(x)"]
for e in CASES:
    o=cli("integrate","x",e);assert o["status"] in("EXACT","CONDITIONAL"),(e,o);m=0
    while m<4:
        env={v:F(rng.randrange(1,40),rng.randrange(5,11)) for v in "xy"}
        assert close(value(o["value"],env,"x").d,value(e,env).v),(e,o);m+=1
for e in("exp(x^2)","sin(x)/x","1/(x^2+1)"):assert cli("integrate","x",e)["status"]=="UNSUPPORTED"
# Vector operators against partial derivatives of a potential.
f="x^2*y*z + sin(x*y) + exp(z)*y";g=cli("gradient","x,y,z",f)["value"]
assert cli("curl","x,y,z",*g)["value"]==["0","0","0"]
h=cli("hessian","x,y,z",f)["value"];assert all(cli("equal",h[3*i+j],h[3*j+i])["status"]=="PROVEN_EQUAL" for i in range(3) for j in range(3))
assert cli("equal",cli("divergence","x,y,z",*g)["value"],f"({h[0]})+({h[4]})+({h[8]})")["status"]=="PROVEN_EQUAL"
assert cli("jacobian","x,y,z",*g)["value"]==h
env={v:F(rng.randrange(1,9),7) for v in "xyz"}
for v,d in zip("xyz",g):assert close(value(d,env).v,value(f,env,v).d)
curl=cli("curl","x,y,z","-y","x","0")["value"];assert curl==["0","0","2"]
# Taylor coefficients with closed forms.
fact=[1]
for k in range(1,13):fact.append(fact[-1]*k)
S=lambda e,c="0":cli("series","x",c,12,e)["value"]
assert [F(v) for v in S("exp(x)")]==[F(1,k) for k in fact]
assert [F(v) for v in S("sin(x)")]==[F((0,1,0,-1)[k%4],fact[k]) for k in range(13)]
assert [F(v) for v in S("ln(1+x)")]==[F(0)]+[F((-1)**(k+1),k) for k in range(1,13)]
assert [F(v) for v in S("1/(1-x)")]==[F(1)]*13 and [F(v) for v in S("1/x","2")]==[F((-1)**k,2**(k+1)) for k in range(13)]
b=[F(1)]
for k in range(12):b.append(b[-1]*(F(1,2)-k)/(k+1))
assert [F(v) for v in S("sqrt(1+x)")]==b
# Domain handling, identities and honest refusals.
for a,want in [(("simplify","1/(x-x)"),"UNDEFINED"),(("simplify","ln(0)"),"UNDEFINED"),(("simplify","sqrt(-2)"),"UNDEFINED"),(("series","x","0","2","1/x"),"UNDEFINED"),
 (("series","x","0","2","sqrt(x)"),"UNDEFINED"),(("substitute","x","1","(x^2-1)/(x-1)"),"UNDEFINED"),(("equal","sin(x)^2+cos(x)^2","1"),"PROVEN_EQUAL"),
 (("equal","sin(2*x)","2*sin(x)*cos(x)"),"UNKNOWN"),(("equal","sqrt(x^2)","x"),"UNKNOWN"),(("equal","(x+y)^5","x^5+y^5"),"PROVEN_DIFFERENT"),(("simplify","foo(x)"),"UNSUPPORTED"),
 (("simplify","x+"),"INVALID"),(("diff","x","x^x"),"CONDITIONAL"),(("enclose","10","x+1"),"UNSUPPORTED"),(("enclose","10","1/(sin(1)^2+cos(1)^2-1)"),"RESOURCE_LIMIT")]:
    got=cli(*a);assert got["status"]==want,(a,got)
o=cli("simplify","(x^2-1)/(x-1)*(x-1)/(x-1)");assert "x - 1 != 0" in o["conditions"]
assert cli("simplify","x/x")=={"status":"CONDITIONAL","kind":"symbolic","value":"1","conditions":["x != 0"]}
# Enclosures of closed expressions.
encl=0
def enclosure(i):
    rng=random.Random(SEED*7919+i);e=expr(rng,rng.randrange(1,5),False)
    e=re.sub(r"\b[xy]\b",lambda m:f"({rng.randrange(1,60)}/{rng.randrange(1,12)})",e)
    try:want=value(e,{}).v
    except (Undefined,ZeroDivisionError):want=None
    digits=rng.choice((5,20,40));o=cli("enclose",digits,e)
    if o["status"]!="CERTIFIED_INTERVAL":
        assert want is None or o["status"]=="RESOURCE_LIMIT",(e,want,o);return 0
    lo,hi=D(o["lo"]),D(o["hi"]);assert hi-lo<=D(10)**-digits,(e,o)
    if want is None:return 0
    slack=D(10)**-60*(1+abs(want));assert lo-slack<=want<=hi+slack,(e,want,o);return 1
with ThreadPoolExecutor(12) as pool:encl=sum(pool.map(enclosure,range(400)))
assert encl>200,encl
for e,w in(("pi",PI),("exp(1)",D(1).exp()),("ln(2)",D(2).ln()),("sin(1000000)",sincos(D(10**6))[0]),("exp(-300)",D(-300).exp())):
    o=cli("enclose",70,e);assert D(o["lo"])<=w<=D(o["hi"]),(e,o)
print(f"PASS: {checked} symbolic values, {len(CASES)} antiderivatives, vector operators, 6 series, {encl} certified enclosures")

#!/usr/bin/env python3
"""Compare large BigInt products, divisions and radix conversions with Python integers.

usage: bigint_large_differential.py PROBE [seed] [rounds]
"""
import pathlib, random, subprocess, sys, tempfile
sys.set_int_max_str_digits(0)
probe=sys.argv[1]; seed=int(sys.argv[2]) if len(sys.argv)>2 else 90210
rounds=int(sys.argv[3]) if len(sys.argv)>3 else 6
rng=random.Random(seed)

def limbs(n):
    """n limbs in one of several shapes: dense, all ones, sparse, long runs, boundary limbs."""
    k=rng.randrange(6)
    if n==0:return 0
    if k==0:v=rng.getrandbits(64*n)
    elif k==1:v=(1<<(64*n))-1
    elif k==2:v=sum(1<<rng.randrange(64*n) for _ in range(4))
    elif k==3:
        v=0
        while v.bit_length()<64*n:
            run=rng.randrange(1,64*n//3+2);v=(v<<run)|(((1<<run)-1) if rng.random()<.5 else 0)
            v=v or 1
        v&=(1<<(64*n))-1
    elif k==4:
        v=0
        for _ in range(n):v=(v<<64)|rng.choice((0,1,2**63,2**64-1,2**63-1,2**32-1,2**64-2**32,2**64-2**32+1))
    else:v=(1<<(64*n))-rng.randrange(1,1<<64)
    return v|(1<<(64*n-1-rng.randrange(64)))

def hx(v):return ("-" if v<0 else "")+format(abs(v),"x")
def base7(v):
    if v<0:return "-"+base7(-v)
    def go(v,k):
        if k==0:
            s=""
            for _ in range(64):v,d=divmod(v,7);s=str(d)+s
            return s
        q,r=divmod(v,7**(64<<(k-1)));return go(q,k-1)+go(r,k-1)
    k=0
    while 7**(64<<k)<=v:k+=1
    return go(v,k).lstrip("0") or "0"

cases=[]
def sgn(v):return -v if rng.random()<.3 else v
mul_sizes=[1,19,20,21,64,300,1199,1200,1201,1500,2047,2048,2049,2400,2401,3000,4096,5000]
div_sizes=[2,3,47,48,49,60,95,96,97,128,200,333,512,1000,2500]
for _ in range(rounds):
    for n in mul_sizes:
        a,b=sgn(limbs(n)),sgn(limbs(rng.choice(mul_sizes)))
        cases.append(("mul",a,b));cases.append(("sqr",a,None))
    for n in div_sizes:
        for qn in (0,1,2,47,48,49,n-1,n,n+1,2*n+1,3*n):
            v=limbs(n);t=rng.randrange(6);m=max(1,qn)
            if t==0:u=limbs(n+qn)
            elif t==1:u=v*limbs(m)                       # zero remainder
            elif t==2:u=v*((1<<(64*m))-1)+v-1            # largest quotient digits and remainder
            elif t==3:u=(v<<(64*m))-rng.randrange(1,4)   # leading limbs of dividend equal divisor's
            elif t==4:u=v*limbs(m)-1                     # one below an exact multiple
            else:
                # Divisor with a huge low half behind a minimal top half: worst quotient estimates.
                v=(1<<(64*n-1))|((1<<(64*(n//2)))-1);u=(v<<(64*m))-1-rng.getrandbits(64*max(1,n//2))
            cases.append(("div",sgn(max(u,1)),sgn(v)))
    for n in (24,25,47,48,49,58,59,60,97,200,777,3000):
        a=sgn(limbs(n));cases+= [("str",a,None),("str7",a,None),("parse",a,None),("parse7",a,None)]
    for d in (2999,3000,3001,4000,4001,8000,8001,33000):
        for v in (10**d-1,10**d,10**(d-1)+7):cases+=[("parse",v,None),("str",v,None)]
lines=[]
for op,a,b in cases:
    if op=="parse":x=str(a)
    elif op=="parse7":x=base7(a)
    else:x=hx(a)
    lines.append(f"{op} {x} {hx(b)}" if b is not None else f"{op} {x}")
with tempfile.TemporaryDirectory() as d:
    f=pathlib.Path(d)/"in";f.write_text("\n".join(lines)+"\n")
    p=subprocess.run([probe,str(f)],capture_output=True,text=True,timeout=300)
assert p.returncode==0,p.stderr[-2000:]
got=p.stdout.splitlines();assert len(got)==len(cases),(len(got),len(cases))
for (op,a,b),g in zip(cases,got):
    if op=="mul":e=hx(a*b)
    elif op=="sqr":e=hx(a*a)
    elif op in("parse","parse7"):e=hx(a)
    elif op=="str":e=str(a)
    elif op=="str7":e=base7(a)
    else:
        q,r=divmod(abs(a),abs(b));e=hx(-q if (a<0)!=(b<0) else q)+" "+hx(-r if a<0 else r)
    if g!=e:
        print("MISMATCH",op,abs(a).bit_length()/64,b and abs(b).bit_length()/64);print(hx(a)[:200]);sys.exit(1)
print(f"PASS: {len(cases)} large integer results (seed {seed})")

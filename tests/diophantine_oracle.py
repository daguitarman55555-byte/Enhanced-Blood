"""Independent integer linear equation certificate checker."""
import json,math,random,subprocess,sys
def verify(a,b,c,w):
    assert w["kind"]=="diophantine"
    g=math.gcd(a,b)
    assert int(w["gcd"])==g
    u,v,x,y,dx,dy=(int(w[k]) for k in ("bezout_a","bezout_b","x","y","dx","dy"))
    assert a*u+b*v==g
    if g==0:
        assert w["solution"]==("ALL" if c==0 else "NONE")
        assert w["status"]==("EXACT" if c==0 else "PROVEN_UNSAT")
        assert u==v==x==y==dx==dy==0
    elif c%g:
        assert w["status"]=="PROVEN_UNSAT" and w["solution"]=="NONE"
        assert x==y==dx==dy==0
    else:
        assert w["status"]=="EXACT" and w["solution"]=="AFFINE"
        assert a*x+b*y==c and (dx,dy)==(b//g,-a//g)
        assert math.gcd(dx,dy)==1
        for t in (-987,0,1,1234):assert a*(x+t*dx)+b*(y+t*dy)==c
def main():
    rng=random.Random(348)
    cases=[(a,b,c) for a in (-11,0,17) for b in (-13,0,19) for c in (-21,0,23)]
    cases += [(rng.randrange(-1000,1001),rng.randrange(-1000,1001),rng.randrange(-1000,1001)) for _ in range(250)]
    for bits in (64,128,256,512,1024,2048,4096):
        for _ in range(6):
            a,b,c=(rng.getrandbits(bits) for _ in range(3))
            cases.append((-a,b,-c))
    if len(sys.argv)==2:
        raw="\n".join("\t".join(["--json","diophantine",*map(str,c)]) for c in cases).encode()
        p=subprocess.run([sys.argv[1],"--batch"],input=raw,capture_output=True,check=True,timeout=120)
        rows=[json.loads(line) for line in p.stdout.splitlines()]
        assert len(rows)==len(cases)
        for q,w in zip(cases,rows):
            try:verify(*q,w)
            except (KeyError,AssertionError) as e:raise AssertionError((q,w)) from e
        print(f"PASS: {len(cases)} independent Diophantine certificates")
    else:
        # Independently exercise the certificate checker on Python-derived witnesses.
        for a,b,c in cases:
            g=math.gcd(a,b)
            u=v=x=y=dx=dy=0
            if not g:solution="ALL" if c==0 else "NONE"
            else:
                if not b:u=1 if a>0 else -1
                elif not a:v=1 if b>0 else -1
                else:
                    u=0 if abs(b//g)==1 else pow(a//g,-1,abs(b//g))
                    v=(g-a*u)//b
                solution="NONE" if c%g else "AFFINE"
                if solution=="AFFINE":x,y,dx,dy=u*(c//g),v*(c//g),b//g,-a//g
            w=dict(kind="diophantine",status="PROVEN_UNSAT" if solution=="NONE" else "EXACT",solution=solution,gcd=g,bezout_a=u,bezout_b=v,x=x,y=y,dx=dx,dy=dy)
            verify(a,b,c,w)
        print(f"PASS: {len(cases)} independently generated model certificates")
if __name__=="__main__":main()

"""Check all CRT certificate fields against independent Python arithmetic."""
import math
import random
import subprocess
import json
import sys

def verify(a,m,b,n,w):
    g=math.gcd(m,n)
    assert w["kind"]=="congruence"
    assert int(w["gcd"])==g
    assert m*int(w["bezout_m"])+n*int(w["bezout_n"])==g
    compatible=(b-a)%g==0
    assert w["status"]==("EXACT" if compatible else "PROVEN_UNSAT")
    r,p=int(w["residue"]),int(w["modulus"])
    if not compatible:assert r==p==0;return
    assert p==math.lcm(m,n) and 0<=r<p
    assert (r-a)%m==(r-b)%n==0
    k=0 if n//g==1 else ((b-a)//g*pow(m//g,-1,n//g))%(n//g)
    assert r==(a+m*k)%p

def main():
    rng=random.Random(211);cases=[]
    for _ in range(250):
        m,n=rng.randrange(1,100),rng.randrange(1,100)
        cases.append((rng.randrange(-200,201),m,rng.randrange(-200,201),n))
    for bits in (64,128,256,512,1024,2048,4096):
        for _ in range(7):
            m,n=(rng.getrandbits(bits)|1),(rng.getrandbits(bits)|1)
            a,b=rng.getrandbits(bits),-rng.getrandbits(bits)
            cases.append((a,m,b,n))
    raw="".join("\t".join(["--json","congruence",*map(str,c)])+"\n" for c in cases)
    # Test LF and CRLF explicitly, without host newline translation. Last line has no terminator.
    for newline in ("\n","\r\n"):
        payload=newline.join(raw.splitlines()).encode("ascii")
        p=subprocess.run([sys.argv[1],"--batch"],input=payload,capture_output=True,check=True,timeout=120)
        rows=[json.loads(line) for line in p.stdout.splitlines()]
        assert len(rows)==len(cases), (len(rows),len(cases))
        for c,w in zip(cases,rows):
            try:verify(*c,w)
            except (AssertionError,KeyError) as e:raise AssertionError((tuple(map(str,c)),w,repr(newline))) from e
    print(f"PASS: {2*len(cases)} independent exact CRT certificates across LF and CRLF")
if __name__=="__main__":main()

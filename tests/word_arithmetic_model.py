"""Independent bit-exact model of 0005/0007 word formulas; not native execution."""
import random
from itertools import product
B=1<<64; MASK=B-1; P=B-(1<<32)+1; EPS=(1<<32)-1
def ntt_add(a,b):
 s=(a+b)&MASK
 return (s-P)&MASK if s<a or s>=P else s
def ntt_sub(a,b):
 d=(a-b)&MASK
 return (d+P)&MASK if a<b else d
def ntt_mul(a,b):
 hi,lo=divmod(a*b,B); top=hi>>32
 t0=(lo-top)&MASK
 if lo<top:t0=(t0-EPS)&MASK
 t1=(hi&EPS)*EPS
 r=(t0+t1)&MASK
 if r<t1:r=(r+EPS)&MASK
 return r-P if r>=P else r
def div_rem_by(hi,lo,d,inv):
 ph,pl=divmod(hi*inv,B)
 carry,q0=divmod(pl+lo,B)
 q=(ph+hi+carry+1)&MASK
 r=(lo-q*d)&MASK
 if r>q0:q=(q-1)&MASK;r=(r+d)&MASK
 if r>=d:q=(q+1)&MASK;r=(r-d)&MASK
 return q,r
def pow_mod(a,e,m):
 if m==1:return 0
 shift=64-m.bit_length();modulus=m<<shift
 inverse=(B*B-1)//modulus-B
 square=(a%m)<<shift; out=1<<shift
 while e:
  if e&1:
   hi,lo=divmod((out>>shift)*square,B)
   assert hi<modulus
   out=div_rem_by(hi,lo,modulus,inverse)[1]
  e>>=1
  if e:
   hi,lo=divmod((square>>shift)*square,B)
   assert hi<modulus
   square=div_rem_by(hi,lo,modulus,inverse)[1]
 return out>>shift
rng=random.Random(911642)
edge=[0,1,2,EPS-1,EPS,EPS+1,1<<63,P-2,P-1]
N=0
for a,b in list(product(edge,repeat=2))+[(rng.randrange(P),rng.randrange(P)) for _ in range(100000)]:
 assert ntt_add(a,b)==(a+b)%P and ntt_sub(a,b)==(a-b)%P and ntt_mul(a,b)==a*b%P,(a,b)
 N+=3
D=0
for d in [1<<63,(1<<63)+1,MASK-1,MASK]+[rng.randrange(1<<63,B) for _ in range(100000)]:
 inv=(B*B-1)//d-B
 for hi,lo in [(0,0),(0,MASK),(d-1,0),(d-1,MASK),(rng.randrange(d),rng.randrange(B))]:
  assert div_rem_by(hi,lo,d,inv)==divmod(hi*B+lo,d),(hi,lo,d,inv)
  D+=1
W=0
for a,e,m in [(a,e,m) for a in (0,1,MASK-1,MASK) for e in (0,1,2,63,MASK) for m in (1,2,3,1<<63,MASK)]+[(rng.randrange(B),rng.getrandbits(64),rng.randrange(1,B)) for _ in range(10000)]:
 assert pow_mod(a,e,m)==pow(a,e,m),(a,e,m)
 W+=1
print(f'PASS: {N} NTT field arithmetic, {D} reciprocal division, {W} modular exponentiation model checks')

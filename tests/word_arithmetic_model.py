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

# Full factorization of P-1 and Lucas criterion certify P prime with generator 7.
import math
factors=[2,3,5,17,257,65537]
assert P-1==2**32*math.prod(factors[1:])
assert all(all(q%d for d in range(2,math.isqrt(q)+1)) for q in factors)
assert pow(7,P-1,P)==1
assert all(math.gcd(pow(7,(P-1)//q,P)-1,P)==1 for q in factors)
# The conservative fallback width 8 satisfies the coefficient bound even at
# MAX_LIMBS = 2^23. Every higher width is selected only after the same inequality.
# Therefore every convolution sum is <2^63<P and the running carry fits u64.
MAX=8_388_608
assert 2*8+(MAX*64//8+1).bit_length()<=63
# Worst-case transform length at fallback width is below the available 2^32 roots.
need=2*((MAX*64+7)//8)
assert 1<<(need-1).bit_length()<=1<<32
for l in (1,1300,8192,100000,MAX):
 b=28
 while b>8 and 2*b+(l*64//b+1).bit_length()>63:b-=1
 terms=l*64//b+1
 assert terms*((1<<b)-1)**2<1<<63
 n=1<<(2*((l*64+b-1)//b)-1).bit_length()
 assert n<=1<<32
print('PASS: prime and generator certificate, NTT coefficient and transform-length bounds')

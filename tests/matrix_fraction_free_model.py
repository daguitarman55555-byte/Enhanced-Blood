from fractions import Fraction as Q
from math import lcm,prod
import random
rng=random.Random(9825)
def detq(a):
    a=[r[:] for r in a]; n=len(a); p=Q(1)
    for k in range(n):
        r=next((i for i in range(k,n) if a[i][k]),None)
        if r is None:return Q(0)
        if r!=k:a[r],a[k]=a[k],a[r];p=-p
        p*=a[k][k]
        for i in range(k+1,n):
            f=a[i][k]/a[k][k]
            for j in range(k+1,n):a[i][j]-=f*a[k][j]
    return p
def bareiss(a):
    n=len(a); d=[lcm(*(v.denominator for v in r)) for r in a]
    a=[[int(v*d[i]) for v in r] for i,r in enumerate(a)]
    prev=sign=1
    for k in range(n-1):
        p=next((i for i in range(k,n) if a[i][k]),None)
        if p is None:return Q(0)
        if p!=k:a[p][k:],a[k][k:]=a[k][k:],a[p][k:];sign=-sign
        pivot=a[k][k]
        for i in range(k+1,n):
            for j in range(k+1,n):
                q,r=divmod(a[i][j]*pivot-a[i][k]*a[k][j],prev)
                assert r==0
                a[i][j]=q
        prev=pivot
    return Q(sign*a[-1][-1],prod(d))
def facts(a,integer):
    n=len(a)
    d=lcm(*(v.denominator for r in a for v in r)) if integer else 1
    b=[[int(v*d) for v in r] for r in a] if integer else a
    m=[[int(i==j) for j in range(n)] for i in range(n)]
    p=[Q(0)]*n+[Q(1)]
    for k in range(1,n+1):
        am=[[sum(b[i][r]*m[r][j] for r in range(n)) for j in range(n)] for i in range(n)]
        t=-sum(am[i][i] for i in range(n))
        if integer:c,rem=divmod(t,k);assert rem==0
        else:c=Q(t,k)
        p[n-k]=Q(c,d**k)
        if k==n:break
        m=am
        for i in range(n):m[i][i]+=c
    inv=None if c==0 else [[Q(-d*v,c) for v in r] for r in m]
    return p,inv
for n in range(1,13):
    for i in range(100):
        a=[[Q(rng.randint(-20,20),rng.randint(1,15)) for _ in range(n)] for _ in range(n)]
        if i%5==0 and n>1:a[0]=a[1][:]
        assert detq(a)==bareiss(a)
        p,inv=facts(a,True)
        assert p[0]*(-1)**n==detq(a)
        if n<=8:
            assert (p,inv)==facts(a,False)
        if inv:
            assert all(sum(a[i][k]*inv[k][j] for k in range(n))==int(i==j) for i in range(n) for j in range(n))
print("PASS: 1200 independent Fraction determinant and exact matrix identities; 800 rational Faddeev-LeVerrier comparisons")

"""Independent integer model of final-trace optimization.
Checks coefficients against rational determinant evaluations, not merely the
old algorithm. Operation counts describe arithmetic work, not runtime."""
from fractions import Fraction
import random

def matmul(a,b,n):
    return [[sum(a[i][r]*b[r][j] for r in range(n)) for j in range(n)] for i in range(n)]

def faddeev(a,trace_only):
    n=len(a);m=[[int(i==j) for j in range(n)] for i in range(n)]
    p=[0]*n+[1];products=0
    for k in range(1,n+1):
        if trace_only and k==n:
            trace=sum(a[i][r]*m[r][i] for i in range(n) for r in range(n));products+=n*n
        else:
            am=matmul(a,m,n);trace=sum(am[i][i] for i in range(n));products+=n**3
        q,rem=divmod(-trace,k);assert rem==0
        p[n-k]=q
        if k<n:
            m=am
            for i in range(n):m[i][i]+=q
    return p,m,products

def determinant(a):
    a=[[Fraction(x) for x in row] for row in a];n=len(a);det=Fraction(1)
    for k in range(n):
        j=next((i for i in range(k,n) if a[i][k]),None)
        if j is None:return 0
        if j!=k:a[k],a[j]=a[j],a[k];det=-det
        pivot=a[k][k];det*=pivot
        for i in range(k+1,n):
            if a[i][k]:
                f=a[i][k]/pivot
                for j in range(k+1,n):a[i][j]-=f*a[k][j]
    return det

def main():
    rng=random.Random(1729);cases=0;saved=0
    for n in range(4,17):
        for seed in range(6):
            a=[[rng.randrange(-11,12) if rng.randrange(4) else 0 for _ in range(n)] for _ in range(n)]
            if seed%3==0:a[-1]=a[0].copy()
            p,m,ops=faddeev(a,True)
            old,old_m,old_ops=faddeev(a,False)
            assert p==old and m==old_m and old_ops-ops==n**3-n*n
            for x in range(n):
                assert sum(c*x**k for k,c in enumerate(p))==determinant([[(x if i==j else 0)-a[i][j] for j in range(n)] for i in range(n)])
            am=matmul(a,m,n)
            assert am==[[-p[0] if i==j else 0 for j in range(n)] for i in range(n)]
            cases+=1;saved+=old_ops-ops
    print(f"PASS: {cases} integer matrix cases; independently certified polynomial/adjugate; {saved} dense-model products avoided")
if __name__=="__main__":main()

"""Direct Taylor coefficient prototype. Not validated interval arithmetic."""
import mpmath as mp
from precision import rhs

class Series:
    __slots__=("a",)
    def __init__(self,a):
        self.a=list(a)
    def lift(self,b):
        if isinstance(b,Series):
            if len(b.a)!=len(self.a): raise ValueError("Order mismatch")
            return b
        return Series([b]+[0]*(len(self.a)-1))
    def __add__(self,b):
        b=self.lift(b)
        return Series(x+y for x,y in zip(self.a,b.a))
    __radd__=__add__
    def __neg__(self):
        return Series(-x for x in self.a)
    def __sub__(self,b):
        return self+-self.lift(b)
    def __rsub__(self,b):
        return self.lift(b)+-self
    def __mul__(self,b):
        b=self.lift(b)
        return Series(sum(self.a[j]*b.a[k-j] for j in range(k+1)) for k in range(len(self.a)))
    __rmul__=__mul__
    def __truediv__(self,b):
        b=self.lift(b)
        q=[]
        for k,x in enumerate(self.a):
            q.append((x-sum(b.a[j]*q[k-j] for j in range(1,k+1)))/b.a[0])
        return Series(q)
    def __rtruediv__(self,b):
        return self.lift(b)/self
    def __pow__(self,n):
        if not isinstance(n,int): raise TypeError("Integer powers only")
        if n<0: return 1/(self**(-n))
        out=self.lift(1)
        base=self
        while n:
            if n&1: out=out*base
            n//=2
            if n: base=base*base
        return out
    def sqrt(self):
        q=[mp.sqrt(self.a[0])]
        for k in range(1,len(self.a)):
            q.append((self.a[k]-sum(q[j]*q[k-j] for j in range(1,k)))/(2*q[0]))
        return Series(q)
    def evaluate(self,h):
        out=0
        for x in reversed(self.a): out=out*h+x
        return out

def coefficients(mu,y,order):
    if order<1 or len(y)!=6*len(mu): raise ValueError("Invalid dimensions or order")
    a=[[mp.mpf(x)] for x in y]
    for k in range(order):
        f=rhs(0,[Series(x) for x in a],mu,sqrt=lambda x:x.sqrt())
        for row,z in zip(a,f):
            row.append(z.a[k]/(k+1) if isinstance(z,Series) else (z if k==0 else 0))
    return [Series(x) for x in a]

def step(mu,y,h,order=80):
    c=coefficients(mu,y,order)
    return [x.evaluate(h) for x in c]

def self_test():
    with mp.workdps(160):
        x=Series([mp.mpf(4),mp.mpf(2),mp.mpf(1)])
        q=x.sqrt()
        assert max(abs(a-b) for a,b in zip((q*q).a,x.a))<mp.mpf("1e-150")
        mu=list(map(mp.mpf,[1,2]))
        y=list(map(mp.mpf,[0,0,0,0,1,0,2,1,0,0,-1,0]))
        c=coefficients(mu,y,2)
        expected=rhs(0,y,mu)
        assert max(abs(z.a[1]-v) for z,v in zip(c,expected))<mp.mpf("1e-150")
if __name__=="__main__":
    self_test()

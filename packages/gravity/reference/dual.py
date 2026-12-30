"""Directional automatic differentiation of the existing EIH equations."""
import mpmath as mp
from precision import rhs

class Dual:
    __slots__=("x","d")
    def __init__(self,x,d=0):
        self.x,self.d=x,d
    @staticmethod
    def lift(x):
        return x if isinstance(x,Dual) else Dual(x)
    def __add__(self,b):
        b=self.lift(b)
        return Dual(self.x+b.x,self.d+b.d)
    __radd__=__add__
    def __neg__(self):
        return Dual(-self.x,-self.d)
    def __sub__(self,b):
        return self+-self.lift(b)
    def __rsub__(self,b):
        return self.lift(b)+-self
    def __mul__(self,b):
        b=self.lift(b)
        return Dual(self.x*b.x,self.d*b.x+self.x*b.d)
    __rmul__=__mul__
    def __truediv__(self,b):
        b=self.lift(b)
        q=self.x/b.x
        return Dual(q,(self.d-q*b.d)/b.x)
    def __rtruediv__(self,b):
        return self.lift(b)/self
    def __pow__(self,n):
        if n==0:
            return Dual(1,0)
        return Dual(self.x**n,n*self.x**(n-1)*self.d)
    def sqrt(self):
        s=mp.sqrt(self.x)
        return Dual(s,self.d/(2*s))

def eih_tangent(mu,y,w):
    # Reuse the force implementation through an explicit sqrt injection.
    if len(y)!=6*len(mu) or len(w)!=len(y):
        raise ValueError("Invalid dimensions")
    z=rhs(0,[Dual(x,d) for x,d in zip(y,w)],mu,sqrt=lambda x:x.sqrt())
    return [Dual.lift(x).d for x in z]

def self_test():
    with mp.workdps(160):
        mu=list(map(mp.mpf,[1,2]))
        y=list(map(mp.mpf,[0,0,0,0,1,0,2,1,0,0,-1,0]))
        w=list(map(mp.mpf,range(12)))
        got=eih_tangent(mu,y,w)
        ref=[mp.diff(lambda t:rhs(0,[a+t*b for a,b in zip(y,w)],mu)[k],0) for k in range(12)]
        assert max(abs(a-b) for a,b in zip(got,ref))<mp.mpf("1e-140")
if __name__=="__main__":
    self_test()

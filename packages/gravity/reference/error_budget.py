"""Conditional global error bound; callers must supply independently certified local bounds."""
from decimal import Decimal, localcontext, ROUND_CEILING

class ErrorBudget:
    def __init__(self, initial="0", target="1e-100", digits=180):
        self.digits=digits
        self.bound=self._number(initial)
        self.target=self._number(target)
        if digits<120 or self.target<=0:
            raise ValueError("Invalid precision or target")
        self.steps=0
        self.worst=self.bound

    @staticmethod
    def _number(x):
        if isinstance(x,float):
            raise TypeError("Binary floats are not accepted")
        x=Decimal(x)
        if not x.is_finite() or x<0:
            raise ValueError("Expected finite nonnegative bound")
        return x

    def advance(self, h, lipschitz, local_error):
        h,L,d=map(self._number,(h,lipschitz,local_error))
        if h<=0:
            raise ValueError("Step must be positive")
        with localcontext() as ctx:
            ctx.prec=self.digits
            ctx.rounding=ROUND_CEILING
            # Decimal.exp is correctly rounded to nearest; next_plus
            # provides a conservative upper enclosure.
            growth=(L*h).exp().next_plus()
            new=growth*self.bound+d
            if not new.is_finite():
                raise ArithmeticError("Nonfinite global bound")
            self.bound=new
            self.worst=max(self.worst,new)
            self.steps+=1
        return self.bound

    def report(self):
        return {"steps":self.steps,"global_upper_bound":str(self.bound),
                "worst_upper_bound":str(self.worst),
                "within_budget":self.worst<=self.target,
                "conditional":True,
                "note":"Valid only for certified local errors and Lipschitz bounds in a common norm on an enclosing domain."}

def self_test():
    b=ErrorBudget()
    for _ in range(100000):
        b.advance("1","0","1e-106")
    assert b.bound>=Decimal("1e-101")
    assert b.report()["within_budget"]
    c=ErrorBudget()
    c.advance("1","1000","1e-99")
    assert not c.report()["within_budget"]

if __name__=="__main__":
    self_test()

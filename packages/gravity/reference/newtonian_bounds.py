"""Conditional Lipschitz bound in scaled Cartesian infinity norm.
State coordinates are r/R and v/V; time remains in seconds.
Caller must certify minimum pair separation throughout the convex domain.
"""
from decimal import Decimal, localcontext, ROUND_CEILING

def lipschitz(mu, separation, position_scale, velocity_scale, digits=180):
    if any(isinstance(x,float) for x in [*mu,separation,position_scale,velocity_scale]):
        raise TypeError("Use exact decimal inputs")
    masses=list(map(Decimal,mu))
    d,R,V=map(Decimal,(separation,position_scale,velocity_scale))
    if not masses or any(not x.is_finite() or x<0 for x in masses):
        raise ValueError("Invalid gravitational parameters")
    if any(not x.is_finite() or x<=0 for x in (d,R,V)) or digits<120:
        raise ValueError("Invalid scales or separation")
    # Each Cartesian row of the pair-force derivative has absolute
    # row sum <= 4 mu/d^3 (using 1 + 3*sqrt(3)/2 < 4).
    # Both source and target coordinates contribute, hence factor 8.
    with localcontext() as ctx:
        ctx.prec=digits
        ctx.rounding=ROUND_CEILING
        total=sum(masses,Decimal(0))
        numerator=8*total*R
        upper_velocity=V/R
    with localcontext() as ctx:
        from decimal import ROUND_FLOOR
        ctx.prec=digits
        ctx.rounding=ROUND_FLOOR
        denominator=d*d*d*V
    with localcontext() as ctx:
        ctx.prec=digits
        ctx.rounding=ROUND_CEILING
        return max(upper_velocity,numerator/denominator)

def self_test():
    assert lipschitz(["1","1"],"1","1","1")==Decimal(16)
    assert lipschitz(["0"],"1","1","2")==Decimal(2)

if __name__=="__main__":
    self_test()

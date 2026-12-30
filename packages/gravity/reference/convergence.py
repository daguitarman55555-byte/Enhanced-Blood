"""Empirical convergence audit, not a rigorous error certificate."""
import argparse
import json
import mpmath as mp
from precision import solve

def audit(mu, initial, interval, steps=100000, digits=160, degree=80):
    if steps < 1 or digits < 120 or degree < 10:
        raise ValueError("Invalid audit settings")
    with mp.workdps(digits+50):
        dt = mp.mpf(interval)
        if not mp.isfinite(dt) or dt <= 0:
            raise ValueError("Invalid interval")
        times = [mp.nstr(i*dt,digits+50) for i in range(steps+1)]
        a = solve(mu,initial,times,digits,degree,'1e-120')
        b = solve(mu,initial,times,digits+40,degree+20,'1e-140')
        worst = mp.mpf(0)
        worst_frame = 0
        for i,(x,y) in enumerate(zip(a,b)):
            err = max(abs(mp.mpf(u)-mp.mpf(v))/max(mp.mpf(1),abs(mp.mpf(v))) for u,v in zip(x,y))
            if not mp.isfinite(err):
                raise ArithmeticError("Nonfinite discrepancy")
            if err > worst:
                worst,worst_frame = err,i
        return {"output_intervals":steps,"max_normalized_discrepancy":mp.nstr(worst,30),"worst_frame":worst_frame,"empirical_pass":bool(worst<=mp.mpf('1e-100')),"certified":False,"model":"1PN EIH","note":"Output intervals are not internal solver steps; normalization uses SI component scales of at least one."}

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("input")
    p.add_argument("--steps",type=int,default=100000)
    p.add_argument("--digits",type=int,default=160)
    p.add_argument("--degree",type=int,default=80)
    args=p.parse_args()
    with open(args.input) as f:
        data=json.load(f)
    print(json.dumps(audit(data["mu"],data["initial"],data["interval"],args.steps,args.digits,args.degree),indent=2))

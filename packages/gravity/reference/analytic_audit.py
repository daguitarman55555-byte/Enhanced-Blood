"""Analytic benchmark for the Newtonian limit; not an EIH accuracy certificate."""
import mpmath as mp

def circular_state(mu1, mu2, radius, t):
    """Exact barycentric circular two-body solution evaluated numerically."""
    total = mu1+mu2
    if total <= 0 or radius <= 0 or min(mu1,mu2)<0:
        raise ValueError("Invalid circular orbit")
    omega = mp.sqrt(total/radius**3)
    phase = omega*t
    x,y = radius*mp.cos(phase),radius*mp.sin(phase)
    vx,vy = -omega*y,omega*x
    return [f*z for f in (-mu2/total,mu1/total) for z in (x,y,mp.mpf(0),vx,vy,mp.mpf(0))]

def newtonian_rhs(t,y,mu):
    d = [y[6+k]-y[k] for k in range(3)]
    inv3 = sum(z*z for z in d)**(-mp.mpf('1.5'))
    return list(y[3:6])+[mu[1]*z*inv3 for z in d]+list(y[9:12])+[-mu[0]*z*inv3 for z in d]

def audit_circle(steps=100000,digits=160,degree=80,periods=1):
    if steps<1 or digits<120 or periods<1:
        raise ValueError("Invalid benchmark configuration")
    with mp.workdps(digits):
        mu = [mp.mpf(1),mp.mpf(1)/1000]
        radius = mp.mpf(1)
        period = 2*mp.pi/mp.sqrt(sum(mu))
        initial = circular_state(*mu,radius,mp.mpf(0))
        f = mp.odefun(lambda t,y:newtonian_rhs(t,y,mu),0,initial,tol=mp.mpf('1e-120'),degree=degree)
        worst = mp.mpf(0)
        for i in range(steps+1):
            t = period*periods*i/steps
            actual = f(t)
            exact = circular_state(*mu,radius,t)
            worst = max(worst,max(abs(a-b)/max(mp.mpf(1),abs(b)) for a,b in zip(actual,exact)))
        return {"max_normalized_error":mp.nstr(worst,30),"sample_intervals":steps,"empirical_pass":bool(worst<=mp.mpf('1e-100')),"certified":False}

if __name__ == "__main__":
    import json
    print(json.dumps(audit_circle(),indent=2))

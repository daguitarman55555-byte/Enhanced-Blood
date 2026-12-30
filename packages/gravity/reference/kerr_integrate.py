"""Exterior Kerr geodesics, geometric units, Mino time. Heuristic integration."""
import mpmath as mp

def potentials(m,a,e,l,q,k,r,theta):
    s,c=mp.sin(theta),mp.cos(theta)
    delta=r*r-2*m*r+a*a
    p=e*(r*r+a*a)-a*l
    K=k*r*r+(l-a*e)**2+q
    return p*p-delta*K,q-c*c*(a*a*(k-e*e)+l*l/(s*s))

def rhs(m,a,e,l,q,k,y):
    r,ur,theta,ut,t,phi=y
    s,c=mp.sin(theta),mp.cos(theta)
    delta=r*r-2*m*r+a*a
    p=e*(r*r+a*a)-a*l
    K=k*r*r+(l-a*e)**2+q
    if delta<=0 or r<=m or abs(s)<mp.eps:
        raise ValueError("Exterior Boyer-Lindquist chart exceeded")
    return [ur,2*e*r*p-(r-m)*K-delta*k*r,ut,
            a*a*(k-e*e)*s*c+l*l*c/s**3,
            (r*r+a*a)*p/delta+a*(l-a*e*s*s),
            a*p/delta+l/(s*s)-a*e]

def integrate(parameters,initial,interval,steps=100000,digits=160,degree=80):
    if steps<1 or digits<120 or degree<10:
        raise ValueError("Invalid settings")
    if len(parameters)!=6 or len(initial)!=6:
        raise ValueError("Invalid dimensions")
    if any(isinstance(x,float) for x in [*parameters,*initial,interval]):
        raise TypeError("Use decimal strings or integers")
    with mp.workdps(digits):
        m,a,e,l,q,k=map(mp.mpf,parameters)
        y=list(map(mp.mpf,initial))
        h=mp.mpf(interval)
        if not all(map(mp.isfinite,[m,a,e,l,q,k,h,*y])) or m<=0 or abs(a)>m or k not in (0,1) or h<=0:
            raise ValueError("Invalid physical parameters")
        horizon=m+mp.sqrt(m*m-a*a)
        def check(z):
            r,ur,theta,ut,_,_=z
            if r<=horizon or not 0<theta<mp.pi:
                raise ValueError("Exterior chart exceeded")
            R,T=potentials(m,a,e,l,q,k,r,theta)
            return max(abs(ur*ur-R)/max(1,abs(R),ur*ur),abs(ut*ut-T)/max(1,abs(T),ut*ut))
        if check(y)>mp.mpf('1e-110'):
            raise ValueError("Initial state violates geodesic constraints")
        f=mp.odefun(lambda t,z:rhs(m,a,e,l,q,k,z),0,y,tol=mp.mpf('1e-120'),degree=degree)
        for i in range(steps+1):
            z=f(i*h)
            yield {"index":i,"mino_time":mp.nstr(i*h,digits),"state":[mp.nstr(x,digits) for x in z],"constraint_residual":mp.nstr(check(z),30)}

"""Independent analytic fixtures in geometric units G=c=1."""
import mpmath as mp

def circular(m,a,r,direction=1):
    if m<=0 or abs(a)>m or direction not in (-1,1) or r<=m+mp.sqrt(m*m-a*a):
        raise ValueError("Outside supported domain")
    s=direction
    root=mp.sqrt(m)
    denom2=r**mp.mpf('1.5')-3*m*mp.sqrt(r)+2*s*a*root
    if denom2<=0:
        raise ValueError("No timelike circular solution")
    denom=r**mp.mpf('0.75')*mp.sqrt(denom2)
    e=(r**mp.mpf('1.5')-2*m*mp.sqrt(r)+s*a*root)/denom
    l=s*root*(r*r-2*s*a*mp.sqrt(m*r)+a*a)/denom
    omega=s*root/(r**mp.mpf('1.5')+s*a*root)
    return e,l,omega

def residual(m,a,r,e,l,kappa):
    delta=r*r-2*m*r+a*a
    p=e*(r*r+a*a)-a*l
    k=kappa*r*r+(l-a*e)**2
    radial=p*p-delta*k
    derivative=4*e*r*p-2*(r-m)*k-2*delta*kappa*r
    dt=(r*r+a*a)*p/delta+a*(l-a*e)
    dphi=a*p/delta+l-a*e
    return radial,derivative,dphi/dt

def audit(digits=160):
    with mp.workdps(digits):
        m=mp.mpf(1)
        worst=mp.mpf(0)
        cases=0
        for spin in ('0','0.5','0.9','0.99'):
            a=mp.mpf(spin)
            for r0 in (10,20,100):
                r=mp.mpf(r0)
                for s in (-1,1):
                    e,l,omega=circular(m,a,r,s)
                    R,dR,w=residual(m,a,r,e,l,1)
                    worst=max(worst,abs(R)/r**4,abs(dR)/r**3,abs(w-omega))
                    cases+=1
        # Schwarzschild photon sphere, E=1, L=3 sqrt(3) M.
        R,dR,w=residual(m,mp.mpf(0),3*m,mp.mpf(1),3*mp.sqrt(3)*m,0)
        worst=max(worst,abs(R),abs(dR),abs(w-1/(3*mp.sqrt(3)*m)))
        return {"cases":cases+1,"max_residual":mp.nstr(worst,30),"empirical_pass":bool(worst<=mp.mpf('1e-100')),"certified":False,"scope":"analytic equation residuals, not integrated trajectories"}

if __name__=="__main__":
    import json
    print(json.dumps(audit(),indent=2))

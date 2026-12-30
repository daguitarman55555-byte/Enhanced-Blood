"""Offline multiprecision reference; requires mpmath. Not a certified solver."""
import mpmath as mp

def rhs(t, y, mu, sqrt=mp.sqrt):
    n = len(mu)
    r = [list(y[6*i:6*i+3]) for i in range(n)]
    v = [list(y[6*i+3:6*i+6]) for i in range(n)]
    dot = lambda a,b: sum(x*z for x,z in zip(a,b))
    u = [mp.mpf(0) for _ in mu]
    a = [[mp.mpf(0) for _ in range(3)] for _ in mu]
    pairs = {}
    for i in range(n):
        for j in range(i+1,n):
            d = [r[i][k]-r[j][k] for k in range(3)]
            x = 1/sqrt(dot(d,d))
            pairs[i,j] = d,x
            pairs[j,i] = [-z for z in d],x
            u[i] += mu[j]*x
            u[j] += mu[i]*x
            for k in range(3):
                g = d[k]*x**3
                a[i][k] -= mu[j]*g
                a[j][k] += mu[i]*g
    c2 = mp.mpf(299792458)**2
    out = []
    for i in range(n):
        acc = a[i].copy()
        for j in range(n):
            if i == j: continue
            d,x = pairs[i,j]
            vi,vj = v[i],v[j]
            s = -4*u[i]-u[j]+dot(vi,vi)+2*dot(vj,vj)-4*dot(vi,vj)-mp.mpf('1.5')*(dot(d,vj)*x)**2-dot(d,a[j])/2
            f = mu[j]*x**3/c2
            g = f*dot(d,[4*z-3*w for z,w in zip(vi,vj)])
            q = mp.mpf('3.5')*mu[j]*x/c2
            for k in range(3):
                acc[k] += -d[k]*f*s+(vi[k]-vj[k])*g+a[j][k]*q
        out.extend(v[i]+acc)
    return out

def solve(mu, initial, times, digits=160, degree=80, tol='1e-120'):
    """Inputs must be decimal strings or exact integers, not binary floats.
    mpmath Taylor solver uses heuristic error control, not rigorous bounds.
    Returns decimal strings to avoid conversion back to binary64.
    """
    if any(isinstance(x,float) for x in [*mu,*initial,*times]):
        raise TypeError("Use decimal strings or integers")
    if len(initial)!=6*len(mu) or not mu:
        raise ValueError("Invalid state dimensions")
    with mp.workdps(digits):
        masses = list(map(mp.mpf,mu))
        y = list(map(mp.mpf,initial))
        epochs = list(map(mp.mpf,times))
        if any(not mp.isfinite(x) for x in masses+y+epochs):
            raise ValueError("Nonfinite input")
        if any(x<0 for x in masses) or any(t<0 for t in epochs) or any(b<a for a,b in zip(epochs,epochs[1:])):
            raise ValueError("Invalid masses or epochs")
        f = mp.odefun(lambda t,z: rhs(t,z,masses),mp.mpf(0),y,tol=mp.mpf(tol),degree=degree)
        for t in epochs:
            yield [mp.nstr(x,digits) for x in f(t)]

"""Matrix-free Jacobian-vector product for Newtonian gravity.
Works with multiprecision scalar types; no finite differences or dense Jacobian.
"""
def tangent_rhs(mu, y, tangent, sqrt):
    n=len(mu)
    if len(y)!=6*n or len(tangent)!=6*n:
        raise ValueError("Invalid dimensions")
    out=[0]*(6*n)
    for i in range(n):
        for k in range(3):
            out[6*i+k]=tangent[6*i+3+k]
        for j in range(i+1,n):
            d=[y[6*i+k]-y[6*j+k] for k in range(3)]
            w=[tangent[6*i+k]-tangent[6*j+k] for k in range(3)]
            r2=sum(x*x for x in d)
            if r2<=0:
                raise ValueError("Coincident bodies")
            inv=1/sqrt(r2)
            inv3=inv/r2
            projection=3*sum(x*z for x,z in zip(d,w))/r2
            for k in range(3):
                g=(w[k]-d[k]*projection)*inv3
                out[6*i+3+k]-=mu[j]*g
                out[6*j+3+k]+=mu[i]*g
    return out

def self_test():
    import mpmath as mp
    from analytic_audit import newtonian_rhs
    with mp.workdps(160):
        mu=list(map(mp.mpf,[1,2]))
        y=list(map(mp.mpf,[0,0,0,0,1,0,2,1,0,0,-1,0]))
        w=list(map(mp.mpf,range(12)))
        result=tangent_rhs(mu,y,w,mp.sqrt)
        expected=[mp.diff(lambda t:newtonian_rhs(0,[a+t*b for a,b in zip(y,w)],mu)[k],0) for k in range(12)]
        assert max(abs(a-b) for a,b in zip(result,expected))<mp.mpf('1e-140')

if __name__=="__main__":
    self_test()

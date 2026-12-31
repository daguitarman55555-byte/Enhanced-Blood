"""Independent rational Sylvester determinant by permutation expansion, plus factored higher degrees."""
from fractions import Fraction as Q
from itertools import permutations
import json, random, subprocess, sys
rng=random.Random(8912026)
def coeff():
    return Q(rng.randint(-7,7),rng.randint(1,5))
def poly(degree):
    return [coeff() for _ in range(degree)]+[coeff() or Q(1)]
def determinant_permutation(mat):
    n=len(mat)
    out=Q(0)
    for p in permutations(range(n)):
        sign=(-1)**sum(p[i]>p[j] for i in range(n) for j in range(i+1,n))
        t=Q(sign)
        for i in range(n):t*=mat[i][p[i]]
        out+=t
    return out
def res(f,g):
    m,n=len(f)-1,len(g)-1
    mat=[[Q(0)]*(m+n) for _ in range(m+n)]
    for i in range(n):mat[i][i:i+m+1]=reversed(f)
    for i in range(m):mat[n+i][i:i+n+1]=reversed(g)
    return determinant_permutation(mat)
def mul(f,g):
    out=[Q(0)]*(len(f)+len(g)-1)
    for i,a in enumerate(f):
        for j,b in enumerate(g):out[i+j]+=a*b
    return out
def evaluate(f,x):
    out=Q(0)
    for a in reversed(f):out=out*x+a
    return out
cases=[]
def add_result(f,g,want):
    cases.append((['resultant',str(len(f)),*map(str,f),*map(str,g)],want))
for _ in range(100):
    f,g=poly(rng.randrange(4)),poly(rng.randrange(4))
    value=res(f,g)
    add_result(f,g,value)
    add_result(g,f,(-1)**((len(f)-1)*(len(g)-1))*value)
for _ in range(30):
    roots=[Q(rng.randint(-4,4),rng.randint(1,4)) for _ in range(rng.randint(4,10))]
    scale=coeff() or Q(1)
    f=[scale]
    for root in roots:f=mul(f,[-root,Q(1)])
    g=poly(rng.randint(1,5))
    result=scale**(len(g)-1)
    for root in roots:result*=evaluate(g,root)
    add_result(f,g,result)
for _ in range(40):
    f=poly(rng.randint(1,3))
    n=len(f)-1
    d=[i*f[i] for i in range(1,len(f))]
    cases.append((['discriminant',*map(str,f)],(-1)**(n*(n-1)//2)*res(f,d)/f[-1]))
raw=''.join('\t'.join(['--json',*cmd])+'\n' for cmd,_ in cases)
p=subprocess.run([sys.argv[1],'--batch'],input=raw,text=True,capture_output=True,timeout=120,check=True)
rows=p.stdout.splitlines()
assert len(rows)==len(cases),(len(rows),len(cases),p.stderr)
for row,(cmd,want) in zip(rows,cases):
    data=json.loads(row)
    assert data['status']=='EXACT' and Q(data['value'])==want and data['certificate']=='sylvester_determinant',(cmd,want,data)
print(f"PASS: {len(cases)} independent rational resultants and discriminants")

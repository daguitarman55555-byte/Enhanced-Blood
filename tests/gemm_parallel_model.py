"""Check disjoint output chunk partition, padding and exact sums independently."""
import random

def partition(m,n,ld,group):
    span=(m-1)*ld+n
    visited=[]
    for start in range(0,span,group):
        size=min(group,span-start)
        pos=0
        while pos<size:
            row,col=divmod(start+pos,ld)
            assert 0<=row<m
            if col>=n:
                pos+=min(ld-col,size-pos);continue
            count=min(n-col,size-pos)
            visited.extend((row,col+j,start+pos+j) for j in range(count))
            pos+=count
    return visited

def main():
    rng=random.Random(53)
    cases=0
    for m in (1,2,3,7,32):
        for n in (1,2,7,31,32,33,65):
            for pad in (0,1,8,101):
                for group in (1,3,16,32,65,127,1024):
                    got=partition(m,n,n+pad,group)
                    want=[(i,j,i*(n+pad)+j) for i in range(m) for j in range(n)]
                    assert got==want,(m,n,pad,group)
                    cases+=1
    for _ in range(128):
        m,n,k=[rng.randrange(1,20) for _ in range(3)]
        ld=n+rng.randrange(20);group=rng.randrange(1,61)
        a=[[rng.randrange(-128,128) for _ in range(k)] for _ in range(m)]
        b=[[rng.randrange(-128,128) for _ in range(k)] for _ in range(n)]
        c=[99]*((m-1)*ld+n)
        for i,j,p in partition(m,n,ld,group):c[p]=sum(x*y for x,y in zip(a[i],b[j]))
        for i in range(m):
            assert c[i*ld:i*ld+n]==[sum(x*y for x,y in zip(a[i],row)) for row in b]
            if i<m-1:assert c[i*ld+n:(i+1)*ld]==[99]*(ld-n)
    print(f"PASS: {cases} disjoint chunk partitions and 128 integer contractions")
if __name__=="__main__":main()

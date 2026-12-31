"""Validate pair coverage and nonoverlap on the SIMD monotone-sort design."""
import random
def candidate(a):
    n=len(a)
    if n<64:return sorted(a)
    up=a[0]<=a[1]<=a[2]; down=a[0]>=a[1]>=a[2]
    if not up and not down:return sorted(a)
    i=0
    while n-i>8:
        up=up and all(a[j]<=a[j+1] for j in range(i,i+8))
        down=down and all(a[j]>=a[j+1] for j in range(i,i+8))
        if not up and not down:return sorted(a)
        i+=8
    for j in range(i+1,n):
        up=up and a[j-1]<=a[j];down=down and a[j-1]>=a[j]
        if not up and not down:return sorted(a)
    if up:return a
    l,r=0,n
    while r-l>=16:
        r-=8
        lo,hi=a[l:l+8],a[r:r+8]
        a[l:l+8]=hi[::-1];a[r:r+8]=lo[::-1]
        l+=8
    a[l:r]=a[l:r][::-1]
    return a
rng=random.Random(197); count=0
for n in [*range(300),4095,4096,4097]:
    for a in [list(range(n)),list(reversed(range(n))),[42]*n,[i//3 for i in range(n)],[(n-i)//3 for i in range(n)],[rng.getrandbits(32) for _ in range(n)], [*range(max(0,n-1)),0][:n]]:
        assert candidate(a[:])==sorted(a)
        count+=1
print(f"PASS: {count} monotone, mixed, and boundary SIMD sort model cases")

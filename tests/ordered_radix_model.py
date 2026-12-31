"""Independent classification / reversal check for ordered radix scan.
Models key order, not a native compiler run."""
from itertools import product
from random import Random
def candidate(xs):
    k0,k1,k2=xs[:3]
    if (k0<k1>k2) or (k0>k1<k2):return False,xs
    up=k0<k1 or k1<k2;down=k0>k1 or k1>k2
    prev=k2;i=3
    while i<len(xs) and not up and not down:
        cur=xs[i];up=cur>prev;down=cur<prev;prev=cur;i+=1
    if not down:
        while i<len(xs):
            cur=xs[i]
            if cur<prev:return False,xs
            prev=cur;i+=1
        return True,xs
    while i<len(xs):
        cur=xs[i]
        if cur>prev:return False,xs
        prev=cur;i+=1
    return True,xs[::-1]
def ref(xs):
    if all(a<=b for a,b in zip(xs,xs[1:])):return True,xs
    if all(a>=b for a,b in zip(xs,xs[1:])):return True,xs[::-1]
    return False,xs
count=0
for n in range(3,10):
    for xs in product(range(4),repeat=n):
        assert candidate(xs)==ref(xs),xs
        count+=1
r=Random(1913)
for _ in range(10000):
    xs=tuple(r.randrange(1<<64) for i in range(r.randrange(3,80)))
    for case in (xs,tuple(sorted(xs)),tuple(sorted(xs,reverse=True))):
        assert candidate(case)==ref(case)
        count+=1
print(f"PASS: {count} monotonic scan model cases, exact classification and reversal")

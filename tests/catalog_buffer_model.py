"""The catalog candidate must preserve the full input ordering of the sort."""
import random

def old(decls,count,born,removed):
    local=[d for d in decls[:count] if d[0] not in removed]+born
    return local+decls[count:],len(local)

def new(decls,count,born,removed):
    out=[];kept=0;pending=born.copy()
    for i,d in enumerate(decls):
        if i<count:
            if d[0] not in removed:out.append(d);kept+=1
        else:
            if i==count:out.extend(pending);kept+=len(pending);pending=[]
            out.append(d)
    out.extend(pending);kept+=len(pending)
    return out,kept

def main():
    rng=random.Random(65)
    for _ in range(5000):
        n=rng.randrange(100);count=rng.randrange(n+1)
        decls=[(i,rng.randrange(10)) for i in range(n)]
        born=[(n+i,rng.randrange(10)) for i in range(rng.randrange(20))]
        removed={i for i in range(count) if rng.randrange(2)}
        a,na=old(decls,count,born,removed);b,nb=new(decls,count,born,removed)
        assert a==b and na==nb
    print("PASS: 5000 declaration/birth/removal layouts preserve exact pre-sort order")
if __name__=="__main__":main()

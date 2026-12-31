"""Independent scalar model for the exact split SIMD block proof."""
import random
def split(a):
    total=0
    for at in range(0,len(a),65536):
        lo=[0]*8;hi=[0]*8
        for i,v in enumerate(a[at:at+65536]):
            lo[i%8]+=v&65535;hi[i%8]+=v>>16
        assert sum(lo)<=2**32-1 and sum(hi)<=2**32-1
        total+=sum(lo)+(sum(hi)<<16)
    return total
def main():
    rng=random.Random(99);cases=0
    for n in (0,1,7,8,9,63,64,65,4096,65535,65536,65537,131079):
        for a in ([2**32-1]*n,[0xffff0000]*n,[rng.getrandbits(32) for _ in range(n)]):
            assert split(a)==sum(a);cases+=1
    print(f"PASS: {cases} exact SIMD split model cases")
if __name__=="__main__":main()

"""Independent arbitrary-precision Python oracle for signed-int8 contractions."""
import random
import sys
from pathlib import Path

r = random.Random(917433)
products = [x*y for x in range(-128,128) for y in range(-128,128)]
assert (min(products), max(products)) == (-16256,16384)
assert -2**31 <= min(products)*65536 <= max(products)*65536 < 2**31
assert (2**63-1)//max(products) == 562949953421311
def arr(xs):
    return '[' + ','.join(str(x)+'i8' for x in xs) + ']'
lines = ['namespace blas','test "independent Python exact i8 oracle" {']
for i in range(140):
    n = r.choice([0,1,2,7,8,15,16,31,32,63,64,127,128,257])
    a = [r.randint(-128,127) for _ in range(n)]
    b = [r.randint(-128,127) for _ in range(n)]
    if i%4 == 0: a = [r.choice([-128,-127,0,126,127]) for _ in range(n)]
    want = sum(x*y for x,y in zip(a,b))
    lines.append(f'    assert dot_i8_exact({n}u64, {arr(a)}, {arr(b)})? == {want}i64')
lines.append('}')
Path(sys.argv[1]).write_text('\n'.join(lines)+'\n')
print('Generated 140 exact dot-product reference cases')

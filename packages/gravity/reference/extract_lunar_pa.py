"""Extract the 2025--2035 DE440 PA attitude segment from a NAIF binary PCK.

Data only, no physics implementation. Pass a locally downloaded
moon_pa_de440_200625.bpc. The generated Blood functions return the original
binary64 Chebyshev coefficients, without fitting or resampling.
"""
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

base = Path(__file__).resolve().parent.parent
raw = Path(sys.argv[1]).read_bytes()
assert raw[:8] == b'DAF/PCK ' and raw[88:96] == b'LTL-IEEE'
assert struct.unpack_from('<ii', raw, 8) == (2, 5)
epoch = (2460676.5 - 2451545.0) * 86400
last = epoch + 3660 * 86400
rec = struct.unpack_from('<i', raw, 76)[0]
while rec:
    block = raw[(rec-1)*1024:rec*1024]
    nxt, prev, count = struct.unpack_from('<ddd', block)
    for i in range(int(count)):
        lo, hi, body, frame, kind, start, end, _ = struct.unpack_from('<2d6i', block, 24+i*40)
        if body == 31008 and frame == 1 and kind == 2 and lo <= epoch <= last <= hi:
            initial, interval, size, n = struct.unpack_from('<4d', raw, (end-4)*8)
            break
    else:
        rec = int(nxt)
        continue
    break
else:
    raise ValueError('missing PA segment')
assert size == 32 and interval == 8*86400
first = math.floor((epoch-initial)/interval)
final = math.floor((last-initial)/interval)
rows = [struct.unpack_from('<32d', raw, (start-1+i*int(size))*8) for i in range(first,final+1)]
assert all(row[1] == interval/2 and row[0] == initial+interval*(first+i+0.5) for i,row in enumerate(rows))
groups = (len(rows)+63)//64
for g in range(groups):
    out = ['namespace gravity', '', '// Generated from NAIF DE440 PA PCK. Do not hand-edit.', f'priv fn lunar_pa_group_{g}(index:u64) -> [f64;30] {{', '    match index {']
    for j,row in enumerate(rows[g*64:(g+1)*64],g*64):
        out.append(f'        {j}u64 => [{",".join(repr(x) for x in row[2:])}],')
    out += ['        _ => [0.0;30],', '    }', '}', '']
    (base/f'lunar_pa_data_{g}.blood').write_text('\n'.join(out))
out = ['namespace gravity','', f'priv const PA_START:f64={initial+first*interval}',f'priv const PA_INTERVAL:f64={interval}',f'priv const PA_COUNT:u64={len(rows)}u64','priv fn lunar_pa_record(index:u64) -> [f64;30] {']
for g in range(groups):
    out.append(f'    if index<{(g+1)*64}u64 {{return lunar_pa_group_{g}(index)}}')
out += ['    [0.0;30]', '}', '']
(base/'lunar_pa_data.blood').write_text('\n'.join(out))
manifest=dict(source='https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/moon_pa_de440_200625.bpc',sha256=hashlib.sha256(raw).hexdigest(),frame_id=31008,inertial_frame=1,type=2,tdb_start_s=initial+first*interval,interval_s=interval,records=len(rows),degree=9,units='radians; seconds from J2000 TDB',note='Exact source binary64 values roundtrip through decimal literals. Attitude is prescribed, not integrated.')
(base/'reference/lunar-pa-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

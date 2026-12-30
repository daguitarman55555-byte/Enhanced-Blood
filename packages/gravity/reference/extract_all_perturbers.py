"""Reproducibly extract the 373 initial states from the JPL short SPK.

Download just the necessary DAF summary records, segment directories, and
Chebyshev records via validated HTTP byte ranges. No 936 MB file download,
no mass-orbit fitting, no use of future orbital positions. The SPK is
heliocentric ICRF, converted to the pinned barycentric ecliptic J2000
initial solar position and velocity. Python is data preparation only.
"""
import email
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import time
import urllib.request
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/sb441-n373s.bsp"
MEMO = "https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/SB441_IOM392R-21-005_perturbers.pdf"
EPOCH = (2460676.5 - 2451545.0) * 86400
FILESIZE = 982106112
D = Decimal

def ranges(parts):
    """Return exact requested byte intervals, validating multipart boundaries."""
    if not parts:
        return []
    hdr = "bytes=" + ",".join(f"{a}-{b}" for a, b in parts)
    for retry in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, headers={"Range": hdr}), timeout=45) as r:
                if r.status != 206:
                    raise RuntimeError(f"Expected 206: {r.status}")
                ctype = r.headers["Content-Type"]
                data = r.read(sum(b-a+1 for a,b in parts)+len(parts)*512+1024)
                if ctype.startswith("multipart/"):
                    msg = email.message_from_bytes(("Content-Type: "+ctype+"\r\nMIME-Version: 1.0\r\n\r\n").encode()+data)
                    out = {}
                    for m in msg.walk():
                        if m.is_multipart(): continue
                        a,b,size = map(int,re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",m["Content-Range"]).groups())
                        val=m.get_payload(decode=True)
                        assert len(val)==b-a+1 and size==FILESIZE
                        out[a,b]=val
                else:
                    a,b,size = map(int,re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",r.headers["Content-Range"]).groups())
                    assert len(data)==b-a+1 and size==FILESIZE
                    out={(a,b):data}
                assert all(p in out for p in parts)
                return [out[p] for p in parts]
        except Exception as e:
            if retry==3: raise
            time.sleep(1+retry)
    raise AssertionError()

def batch(parts):
    result=[]
    for i in range(0,len(parts),20):
        result += ranges(parts[i:i+20])
        print(f"Fetched {len(result)}/{len(parts)} ranges",flush=True)
    return result

def cheb_value_deriv(c,x):
    # Recurrence using Chebyshev T_k and dT_k/dx; independent of Blood PA evaluator.
    a,b=1.,x
    da,db=0.,1.
    v=c[0]+c[1]*b; d=c[1]
    for coeff in c[2:]:
        q=2*x*b-a; dq=2*b+2*x*db-da
        a,b=b,q; da,db=db,dq
        v+=coeff*b;d+=coeff*db
    return v,d

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: extract_all_perturbers.py /path/to/SB441_IOM392R-21-005_perturbers.pdf")
    pdf=Path(sys.argv[1])
    memo=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True)
    masses={}
    for line in memo.splitlines():
        m=re.fullmatch(r"\s*(.+?)\s+(\d{7})\s+([\d.]+e[-+]\d+)\s*",line)
        if m:
            name,ident,gm=m.groups()
            if int(ident)>2_000_000: masses[int(ident)]=(name.strip(),gm)
    assert len(masses)==373,len(masses)
    head=ranges([(0,1023)])[0]
    assert head[:8]==b"DAF/SPK " and head[88:96]==b"LTL-IEEE"
    assert struct.unpack_from("<ii",head,8)==(2,6)
    rec=struct.unpack_from("<i",head,76)[0]
    seg={}
    while rec:
        block=ranges([((rec-1)*1024,rec*1024-1)])[0]
        nxt,prev,count=struct.unpack_from("<3d",block)
        for i in range(int(count)):
            lo,hi,target,center,frame,kind,start,end=struct.unpack_from("<2d6i",block,24+40*i)
            if lo<=EPOCH<=hi:
                assert center==10 and frame==1 and kind==2 and target not in seg
                seg[target]=(start,end,lo,hi)
        rec=int(nxt)
    assert len(seg)==373 and set(seg)==set(masses)
    ids=sorted(seg)
    dirs=batch([((seg[i][1]-4)*8,seg[i][1]*8-1) for i in ids])
    loc=[]
    for i,data in zip(ids,dirs):
        init,interval,size,count=struct.unpack("<4d",data)
        start,end,*_=seg[i]
        assert (end-start+1)==int(size)*int(count)+4 and 0<=math.floor((EPOCH-init)/interval)<count
        k=math.floor((EPOCH-init)/interval)
        offset=(start-1+k*int(size))*8
        loc.append((offset,offset+int(size)*8-1))
    records=batch(loc)
    sun=json.loads((ROOT/"horizons-validation.json").read_text())["bodies"][0]["records"][0]
    sr=list(map(float,sun['r']));sv=list(map(float,sun['v']))
    e=84381.448*math.pi/648000.
    def ecl(v):return [v[0],v[1]*math.cos(e)+v[2]*math.sin(e),-v[1]*math.sin(e)+v[2]*math.cos(e)]
    bodies=[]
    for target,meta,data in zip(ids,dirs,records):
        init,interval,size,count=struct.unpack("<4d",meta)
        row=struct.unpack("<"+"d"*int(size),data)
        x=(EPOCH-row[0])/row[1];assert -1<=x<=1 and row[1]==interval/2
        q=(len(row)-2)//3
        v=[cheb_value_deriv(row[2+j*q:2+(j+1)*q],x) for j in range(3)]
        r=[1000*a+b for a,b in zip(ecl([z[0] for z in v]),sr)]
        vel=[1000*a+b for a,b in zip(ecl([z[1]/row[1] for z in v]),sv)]
        name,gm=masses[target];mu=D(gm)*D(149597870700)**3/D(86400)**2
        bodies.append(dict(spice_id=target,name_and_number=name,mu=str(mu),gm_au3_d2=gm,r=r,v=vel,record_sha256=hashlib.sha256(data).hexdigest(),byte_range=list(loc[ids.index(target)])))
    doc=dict(source=URL,mass_source=MEMO,memo_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),epoch_jd_tdb="2460676.5",center="SSB",frame="ecliptic J2000",units="SI",bodies=bodies)
    (ROOT/"all-perturbers.json").write_text(json.dumps(doc,indent=2)+"\n")
    # Emit blocks to avoid unnecessarily large function bodies/compiler work.
    src=ROOT.parent
    groups=(len(bodies)+63)//64
    for g in range(groups):
        lines=["namespace gravity","",f"priv fn all_perturbers_{g}() -> Vec<Body> {{","    ["]
        for b in bodies[64*g:64*(g+1)]:
            lines.append(f"        // SPICE {b['spice_id']} {b['name_and_number']}")
            lines.append(f"        Body {{mu:{float(b['mu'])},r:math.DVec3.new({','.join(map(repr,b['r']))}),v:math.DVec3.new({','.join(map(repr,b['v']))})}},")
        lines+=["    ]","}",""]
        (src/f"all_perturbers_{g}.blood").write_text("\n".join(lines))
    lines=["namespace gravity","","pub fn solar_all_perturbers(ring:bool) -> Vec<Body> {","    let bodies=solar_model_initial_state()"]
    for g in range(groups):lines.append(f"    for body in all_perturbers_{g}(){{bodies.push(body)}}")
    lines+=["    if ring {for body in solar_ring_bodies(bodies[0u64]){bodies.push(body)}}","    bodies","}",""]
    (src/"all_perturbers.blood").write_text("\n".join(lines))
    print(f"Extracted {len(bodies)} unique perturbers",flush=True)

if __name__=="__main__":main()

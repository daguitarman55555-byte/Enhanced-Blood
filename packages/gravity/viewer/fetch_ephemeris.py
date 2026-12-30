"""Fetch simultaneous geometric barycentric states in SI units."""
import csv,json,urllib.parse,urllib.request
from pathlib import Path
BODIES={'Sun':(10,1.327124400419394e20),'Mercury':(199,2.2032e13),'Venus':(299,3.24859e14),'Earth':(399,3.98600435436e14),'Moon':(301,4.902800066e12),'Mars':(499,4.282837e13),'Jupiter':(5,1.267127648e17),'Saturn':(6,3.79405852e16),'Uranus':(7,5.7945564e15),'Neptune':(8,6.8365271e15)}
epoch='2460676.5'
states=[]
for name,(ident,mu) in BODIES.items():
    params=dict(format='json',COMMAND=f"'{ident}'",CENTER="'500@0'",EPHEM_TYPE="'VECTORS'",TLIST=f"'{epoch}'",OUT_UNITS="'KM-S'",REF_PLANE="'ECLIPTIC'",VEC_CORR="'NONE'",VEC_TABLE="'2'",CSV_FORMAT="'YES'",OBJ_DATA="'NO'")
    url='https://ssd.jpl.nasa.gov/api/horizons.api?'+urllib.parse.urlencode(params)
    with urllib.request.urlopen(url,timeout=60) as r: result=json.load(r)
    if 'error' in result: raise RuntimeError(result['error'])
    row=next(csv.reader(result['result'].split('$$SOE')[1].split('$$EOE')[0].strip().splitlines()))
    values=[float(x)*1000 for x in row[2:8]]
    states.append(dict(name=name,mu=mu,r=values[:3],v=values[3:]))
out=dict(epoch_jd_tdb=epoch,frame='SSB ecliptic J2000',units='SI',bodies=states)
root=Path(__file__).resolve().parent
(root/'initial_state.json').write_text(json.dumps(out,indent=2))
(root/'initial_preview.json').write_text(json.dumps(dict(names=list(BODIES),frames=[[b['r'] for b in states]])))

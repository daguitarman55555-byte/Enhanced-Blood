"""Download CC BY 4.0 Solar System Scope maps. Run from any directory."""
from pathlib import Path
from urllib.request import urlopen
import shutil
root=Path(__file__).resolve().parent.parent/'textures'
root.mkdir(exist_ok=True)
for name in ('sun','mercury','venus_atmosphere','earth_daymap','mars','jupiter','saturn','uranus','neptune','moon'):
    filename=f'2k_{name}.jpg'
    target=root/filename
    if target.exists(): continue
    with urlopen('https://www.solarsystemscope.com/textures/download/'+filename,timeout=60) as r:
        if not r.headers.get('Content-Type','').startswith('image/'): raise ValueError(filename)
        with target.with_suffix('.tmp').open('wb') as f: shutil.copyfileobj(r,f)
    target.with_suffix('.tmp').replace(target)

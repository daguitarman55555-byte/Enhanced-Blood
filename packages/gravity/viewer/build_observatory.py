"""Pack verified native trajectory JSON and repository textures into offline HTML.

Usage: python3 build_observatory.py OUTPUT LABEL=TRAJECTORY [LABEL=TRAJECTORY ...]
The compressed originals are embedded without quantizing coordinates.
"""
import base64
import gzip
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
out = Path(sys.argv[1])
datasets = {}
for i, arg in enumerate(sys.argv[2:]):
    label, name = arg.split("=", 1)
    data = Path(name).read_bytes()
    obj = json.loads(data)
    assert len(obj["frames"]) > 0 and len(obj["names"]) == obj["integrated_body_count"]
    assert all(len(f) == len(obj["names"]) for f in obj["frames"])
    datasets[str(i)] = {"label":label, "gzip":base64.b64encode(gzip.compress(data,compresslevel=6,mtime=0)).decode()}
assert datasets
textures = {p.stem.removeprefix("2k_"):"data:image/jpeg;base64,"+base64.b64encode(p.read_bytes()).decode() for p in (root.parent/"textures").glob("2k_*.jpg")}
payload = json.dumps({"datasets":datasets,"textures":textures},separators=(",",":")).replace("<","\\u003c")
html=(root/"observatory.html").read_text().replace('<script id="embedded-data" type="application/json">{}</script>',f'<script id="embedded-data" type="application/json">{payload}</script>').replace('<script src="observatory.js"></script>','<script>\n'+(root/"observatory.js").read_text()+'\n</script>')
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(html)
print(out, out.stat().st_size, "bytes",len(datasets),"datasets")

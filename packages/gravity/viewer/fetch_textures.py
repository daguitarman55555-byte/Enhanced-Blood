"""Recover missing licensed textures from the pinned Commons manifest."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parent.parent / "textures"
for item in json.loads((root / "manifest.json").read_text()):
    target = root / item["file"]
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == item["sha256"]:
        continue
    request = Request(item["download"], headers={
        "User-Agent": "Enhanced-Blood-gravity/0.1 (academic project; https://github.com/daguitarman55555-byte/Enhanced-Blood)"
    })
    with urlopen(request, timeout=60) as response:
        raw = response.read()
    if hashlib.sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError(f"Texture checksum mismatch: {target.name}")
    temporary = target.with_suffix(target.suffix + ".tmp")
    temporary.write_bytes(raw)
    temporary.replace(target)

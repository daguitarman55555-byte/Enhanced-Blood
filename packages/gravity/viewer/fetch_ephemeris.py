"""Regenerate the viewer's initial snapshots from the pinned Horizons record.

The native Blood literals and the reference record are versioned together.
No network access is necessary for normal runs. --refresh writes a separate
candidate observation archive for explicit review; it never silently changes
the authoritative initial conditions or the simulation's mass parameters.
"""
import argparse
import csv
import json
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

root = Path(__file__).resolve().parent
reference = root.parent / "reference" / "horizons-validation.json"
parser = argparse.ArgumentParser()
parser.add_argument("--refresh", type=Path, help="write freshly retrieved observations to a separate path")
args = parser.parse_args()
data = json.loads(reference.read_text())
if args.refresh:
    target = args.refresh.resolve()
    if target == reference.resolve():
        raise ValueError("refresh must not overwrite the pinned reference")
    for body in data["bodies"]:
        with urlopen(body["query"], timeout=60) as response:
            result = json.load(response)
        if "error" in result:
            raise RuntimeError(result["error"])
        rows = list(csv.reader(result["result"].split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()))
        if len(rows) != len(data["days"]):
            raise ValueError("unexpected epoch count")
        records = []
        for day, row in zip(data["days"], rows):
            if Decimal(row[0].strip()) != Decimal(data["epoch_jd_tdb"]) + day:
                raise ValueError("unexpected epoch")
            values = [str(Decimal(x.strip()) * 1000) for x in row[2:8]]
            records.append(dict(day=day, r=values[:3], v=values[3:]))
        body["records"] = records
    target.write_text(json.dumps(data, indent=2) + "\n")
else:
    states = [
        dict(name=b["name"], mu=float(b["mu"]), r=list(map(float,b["records"][0]["r"])), v=list(map(float,b["records"][0]["v"])))
        for b in data["bodies"][:10]
    ]
    out = dict(epoch_jd_tdb=data["epoch_jd_tdb"],frame="SSB ecliptic J2000",units="SI",bodies=states)
    (root/"initial_state.json").write_text(json.dumps(out,indent=2)+"\n")
    (root/"initial_preview.json").write_text(json.dumps(dict(names=[b["name"] for b in states],frames=[[b["r"] for b in states]]))+"\n")

"""Regression checks for the 384-body model and faster direct-1PN subset.

All future ephemeris positions are held outside the native force/integration code.
Numerical error envelopes are empirical, not interval or measurement guarantees.
"""
import json
import math
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
catalog = json.loads((root / "all-perturbers.json").read_text())
assert len(catalog["bodies"]) == 373
assert len({x["spice_id"] for x in catalog["bodies"]}) == 373
assert all(float(x["mu"]) > 0 and len(x["record_sha256"]) == 64 for x in catalog["bodies"])
names = ["Sun", "Mercury", "Venus", "Earth", "Moon", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune"]
refs = [json.loads((root / n).read_text()) for n in ("horizons-validation.json", "horizons-withheld.json")]
def load(path, days, model):
    x = json.loads(Path(path).read_text())
    assert x["integrated_body_count"] == 384 and len(x["frames"]) == days + 1
    assert x["epoch_jd_tdb"] == "2460676.5" and x["units"] == "SI" and x["sample_seconds"] == 86400
    assert x["names"] == names and model in x["model"]
    assert "343 asteroids" in x["model"] and "30 KBOs" in x["model"]
    assert all(len(f) == 10 and all(len(p) == 3 and all(math.isfinite(v) for v in p) for p in f) for f in x["frames"])
    return x
def discrepancies(x):
    results = {}
    for ref in refs:
        for day in ref["days"]:
            if day >= len(x["frames"]): continue
            err = {b["name"]:math.dist(x["frames"][day][i], list(map(float, next(r for r in b["records"] if r["day"] == day)["r"]))) for i,b in enumerate(ref["bodies"][:10])}
            results[str(day)] = {"rms_m":math.sqrt(sum(v*v for v in err.values())/10), "body_errors_m":err}
    return results
def separation(a,b):
    return max(math.dist(p,q) for f,g in zip(a["frames"],b["frames"]) for p,q in zip(f,g))
if __name__ == "__main__":
    # 365 or 730-day nominal run, matched 7-day comparison, independent 30-day spin run.
    normal_days = len(json.loads(Path(sys.argv[1]).read_text())["frames"]) - 1
    assert normal_days in (365,730)
    normal = load(sys.argv[1],normal_days,"major-pair 1PN")
    full = load(sys.argv[2],7,"DE440 PA attitude")
    assert "major-pair 1PN" not in full["model"]
    prefix = load(sys.argv[3],7,"major-pair 1PN")
    rigid = load(sys.argv[4],30,"independently evolved lunar rigid attitude")
    results = discrepancies(normal)
    limits = {0:0.005,1:0.015,7:0.035,30:0.35,90:1.5,180:4.0,365:8.0,730:14.0}
    for day,res in results.items():
        assert res["rms_m"] < limits[int(day)], (day,res)
    assert results["365"]["body_errors_m"]["Mars"] < 10
    assert results["365"]["body_errors_m"]["Saturn"] < 0.5
    assert separation(prefix,full) < 0.001
    assert 0 <= rigid["lunar_axis_max_chord"] < 1e-5
    assert discrepancies(rigid)["30"]["rms_m"] < 0.35
    print(json.dumps({"nominal":results,"prefix_full_7d_max_m":separation(prefix,full),"rigid_30d":discrepancies(rigid),"rigid_30d_axis_chord":rigid["lunar_axis_max_chord"]},indent=2))

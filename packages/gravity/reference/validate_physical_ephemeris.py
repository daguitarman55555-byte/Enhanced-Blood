"""Regression gates for the native high-fidelity solar-system default.

Compare geometric positions to pinned JPL Horizons records at eight dates.
Later observations are validation data, not position inputs or fitted corrections.
The separate lunar PA attitude kernel is prescribed; spin is not integrated.
"""
import json
import math
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
reference = [json.loads((base / name).read_text()) for name in
             ("horizons-validation.json", "horizons-withheld.json")]
normal = json.loads(Path(sys.argv[1]).read_text())
refined = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else None
integrated = json.loads(Path(sys.argv[3]).read_text()) if len(sys.argv) > 3 else None
names = [b["name"] for b in reference[0]["bodies"][:10]]

def verify(d, count, label):
    assert d["names"] == names and d["epoch_jd_tdb"] == "2460676.5"
    assert d["sample_seconds"] == 86400 and d["units"] == "SI"
    assert d["integrated_body_count"] == count
    assert len(d["frames"]) == 731
    assert "40 asteroids" in d["model"] and "30 KBOs" in d["model"] and "DE440 PA attitude" in d["model"]
    assert label in d["model"]
    assert all(len(f) == 10 and all(len(p) == 3 and all(math.isfinite(x) for x in p) for p in f) for f in d["frames"])

verify(normal, 81, "prescribed Kuiper belt ring")
envelopes = {0:.005, 1:.02, 7:.08, 30:.5, 90:3.5, 180:15., 365:42., 730:80.}
# Direction-independent position discrepancy thresholds, not certified or
# statistical confidence intervals. Leave room for architecture variation.
year_limits = [8, 20, 30, 35, 35, 115, 70, 20, 8, 8]
two_year_limits = [15, 35, 45, 75, 75, 110, 220, 65, 25, 20]
results = {}
for ref in reference:
    for day in ref["days"]:
        errors = {}
        for i, b in enumerate(ref["bodies"][:10]):
            obs = next(rec for rec in b["records"] if rec["day"] == day)
            errors[b["name"]] = math.dist(normal["frames"][day][i], list(map(float, obs["r"])))
        rms = math.sqrt(sum(x*x for x in errors.values())/10)
        assert rms <= envelopes[day], (day, rms, envelopes[day])
        if day in (365, 730):
            limits = year_limits if day == 365 else two_year_limits
            for name, limit in zip(names, limits):
                assert errors[name] < limit, (day, name, errors[name], limit)
        results[str(day)] = {"rms_m": rms, "body_errors_m": errors}

def separation(a, b):
    return max(math.dist(p,q) for f,g in zip(a["frames"],b["frames"]) for p,q in zip(f,g))

if refined is not None:
    verify(refined, 81, "prescribed Kuiper belt ring")
    delta = separation(normal, refined)
    assert delta < 5., delta
    results["refinement_max_separation_m"] = delta
if integrated is not None:
    verify(integrated, 117, "integrated Kuiper belt ring")
    delta = separation(normal, integrated)
    assert delta < 4., delta
    results["integrated_ring_max_separation_m"] = delta
print(json.dumps(results, indent=2))

"""Validate native Blood trajectory JSON against pinned Horizons observations.

This script calculates discrepancies only. It does not implement gravity,
fit parameters, or fetch changing data during CI.
"""
import json
import math
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
reference = json.loads((root / "horizons-validation.json").read_text())
normal = json.loads(Path(sys.argv[1]).read_text())
refined = json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv) > 2 else None
bodies = reference["bodies"][:10]
names = [b["name"] for b in bodies]
assert normal["names"] == names
assert normal["epoch_jd_tdb"] == reference["epoch_jd_tdb"]
assert normal["sample_seconds"] == 86400 and normal["units"] == "SI"
assert len(normal["frames"]) == 366
assert "J2" in normal["model"] and "7 asteroids" in normal["model"]
assert all(len(f) == 10 and all(len(p) == 3 and all(math.isfinite(x) for x in p) for p in f) for f in normal["frames"])

# Regression envelopes, not physical guarantees. The 365-day budgets
# intentionally allow some cross-platform FP64 rounding variability.
limits = dict(zip(names, [40, 60, 50, 100, 1000, 150, 150, 20, 80, 150]))
results = {}
for i, body in enumerate(bodies):
    errors = {}
    for obs in body["records"]:
        day = obs["day"]
        err = math.dist(normal["frames"][day][i], list(map(float, obs["r"])))
        errors[str(day)] = err
        limit = {0: 0.005, 1: 1.0, 30: 100.0, 365: limits[body["name"]]}[day]
        assert err <= limit, (body["name"], day, err, limit)
    results[body["name"]] = errors

if refined is not None:
    assert refined["names"] == names and len(refined["frames"]) == 366
    delta = max(math.dist(p, q) for f, g in zip(normal["frames"], refined["frames"]) for p, q in zip(f, g))
    assert math.isfinite(delta) and delta < 2.0, delta
    print("max daily default/refined position separation in meters:", delta)
print(json.dumps(results, indent=2))

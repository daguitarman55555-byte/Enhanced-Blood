"""Check massive large-N trajectory exports against the direct sparse solver.

This is empirical trajectory agreement, not certified long-term orbital error.
Usage: validate_large_tree.py TREE.json DIRECT.json [max_error_m]
"""
import json
import math
import sys
from pathlib import Path

def load(path):
    d = json.loads(Path(path).read_text())
    n = d["integrated_body_count"]
    assert n == len(d["names"]) and d["catalog_body_count"] == 384
    assert d["synthetic_body_count"] == n - 384
    assert all(len(f) == n and all(len(p)==3 and all(math.isfinite(x) for x in p) for p in f) for f in d["frames"])
    assert d["units"] == "SI" and d["sample_seconds"] == 86400
    return d

def compare(tree, direct):
    assert tree["names"] == direct["names"] and len(tree["frames"]) == len(direct["frames"])
    assert tree["frames"][0] == direct["frames"][0]
    assert tree["synthetic_body_count"] == direct["synthetic_body_count"]
    assert not tree.get("massless_tracers") and not direct.get("massless_tracers")
    assert tree["last_group_interactions"] > 0
    assert direct["tree_relative_tolerance"] == 0
    assert tree["last_direct_interactions"] < direct["last_direct_interactions"]
    maximum = max(math.dist(p,q) for f,g in zip(tree["frames"],direct["frames"]) for p,q in zip(f,g))
    major = max(math.dist(p,q) for f,g in zip(tree["frames"],direct["frames"]) for p,q in zip(f[:11],g[:11]))
    terminal = [math.dist(p,q) for p,q in zip(tree["frames"][-1],direct["frames"][-1])]
    return {"bodies":len(tree["names"]),"days":len(tree["frames"])-1,"max_m":maximum,"major_max_m":major,
            "terminal_rms_m":math.sqrt(sum(x*x for x in terminal)/len(terminal)),
            "tree_direct_interactions":tree["last_direct_interactions"],"tree_groups":tree["last_group_interactions"],
            "direct_interactions":direct["last_direct_interactions"],
            "tree_spatial_accel_bound_m_s2":tree["spatial_accel_bound_max_m_s2"]}
if __name__ == "__main__":
    report = compare(load(sys.argv[1]),load(sys.argv[2]))
    assert report["max_m"] <= (float(sys.argv[3]) if len(sys.argv)>3 else 0.01),report
    print(json.dumps(report,indent=2))

#!/usr/bin/env python3
"""Check machine-readable graph invariants and known direct compiler bindings."""
import json
import pathlib
import subprocess
import sys
root=pathlib.Path(__file__).resolve().parents[1]
out=root/"build"/"map-test.json"
cmd=[sys.executable,str(root/"tools/code_map.py"),"--root",str(root),"packages/exact","upstream/pkg/rational","--out",str(out.relative_to(root)),"--strict","--html"]
p=subprocess.run(cmd,text=True,capture_output=True,check=True,timeout=120)
g=json.loads(out.read_text())
assert g["scope"]["target_queries_complete"],g["scope"]
ids={n["id"] for n in g["nodes"]}
assert len(ids)==len(g["nodes"])
edges={(e["from"],e["to"],e["kind"]) for e in g["edges"]}
assert len(edges)==len(g["edges"])
assert all(a in ids and b in ids for a,b,k in edges)
def has(src,dest):
    return any(a.endswith("::"+src) and b.endswith("::"+dest) and k=="call_or_candidate" for a,b,k in edges)
assert has("exact.dispatch","exact.solve_linear")
assert has("exact.dispatch","exact.verify_linear")
assert has("exact.main","exact.answer") and has("exact.answer","exact.dispatch")
assert has("exact.solve_linear","exact.bounded")
assert any(e["from"]=="packages/exact" and e["to"]=="upstream/pkg/rational" for e in g["module_edges"])
assert any(n["kind"]=="test" for n in g["nodes"])
assert out.with_suffix(".html").exists()
focus=subprocess.run([sys.executable,str(root/"tools/code_map.py"),"--root",str(root),"--out",str(out.relative_to(root)),"--focus","exact.solve_linear"],check=True,text=True,capture_output=True)
f=json.loads(focus.stdout)
assert f["snapshot"] and len(f["nodes"])<len(g["nodes"])
assert any(n["name"]=="exact.dispatch" for n in f["nodes"])
print(f"PASS: {len(ids)} unique definitions, {len(edges)} valid edges, focus, HTML and compiler relations")

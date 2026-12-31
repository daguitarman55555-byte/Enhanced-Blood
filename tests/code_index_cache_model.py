"""Deterministic mocked compiler responses: cache invalidation, omissions and binary identity."""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import code_index as ci
def row(name, file="a.blood"):
    return {"name":name, "file":file, "kind":"fn", "sig":"fn()"}
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    source=root/"a.blood"
    source.write_text("target")
    manifest=root/"package.blood"
    manifest.write_text("initial")
    out=root/"index.json"
    external=root/"external.blood"
    state={"caller":False,"missing":True,"calls":0,"binary":"one"}
    def fake_run(compiler,root,args,timeout,allow_partial=False):
        if args[0]=="map":
            return [row("demo.target"),row("demo.unresolved")]
        state["calls"]+=1
        result=[]
        for name in args[4:]:
            if name=="demo.unresolved" and state["missing"]:
                continue # compiler unexpectedly omitted target without reporting it
            callers=[{"name":"external.use","file":"external.blood","kind":"fn","line":7}] if name=="demo.target" and state["caller"] else []
            result.append({"target":name,"callers":callers})
        return {"items":result,"missing":[]}
    def build(fresh=False,heuristic=False):
        return ci.build(root,out,["a.blood"],False,30,100,fresh,heuristic)
    with patch.object(ci,"run",fake_run), patch.object(ci,"compiler_identity",lambda *a: ("fake","v1",state["binary"])), patch.object(ci,"store_identity",lambda *a:""):
        index,info=build()
        assert info["queried_targets"]==2 and index["unresolved"]==["demo.unresolved"]
        state["calls"]=0
        same,info=build()
        assert state["calls"]==0 and same==index and info["queried_targets"]==0
        # A previously unseen caller outside requested scope must invalidate.
        external.write_text("new caller")
        state["caller"]=True
        changed,info=build()
        assert info["queried_targets"]==2 and ci.query(changed,"callers","demo.target",10)["total"]==1
        assert changed==build(True)[0]
        # Manifest-only edit and same-version binary replacement are not cache hits.
        manifest.write_text("changed")
        assert build()[1]["queried_targets"]==2
        state["binary"]="two"
        assert build()[1]["mode"]=="full"
        # Same-signature edits may change meaning without spelling the target's leaf.
        state["caller"]=False
        source.write_text("semantic edit")
        assert ci.query(build()[0],"callers","demo.target",10)["total"]==0
        # Heuristic opt-in must retain unresolved coverage when no queries happen.
        build(heuristic=True)
        assert build(heuristic=True)[0]["unresolved"]==["demo.unresolved"]
        # Ambiguous duplicate identities do not become apparently resolved targets.
        with patch.object(ci,"run",lambda *a,**k: [row("demo.dupe"),row("demo.dupe")]):
            dup,info=build(True)
            assert info["queried_targets"]==0 and "demo.dupe" in dup["unresolved"]
    # Real version command with spaces in its filename, no shell expansion.
    exe=root/"blood test"
    exe.write_text("#!/bin/sh\necho mock-version\n")
    exe.chmod(0o755)
    path, version, sha=ci.compiler_identity(str(exe),root,5)
    assert path==str(exe) and version=="mock-version" and len(sha)==64
print("PASS: strict cache, omitted targets, external/manifest edits, binary identity, heuristic coverage, duplicates")

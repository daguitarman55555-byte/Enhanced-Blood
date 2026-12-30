#!/usr/bin/env python3
"""Inventory contract; synthetic files are not upstream analysis evidence."""
import hashlib, json, pathlib, subprocess, sys, tempfile

script=pathlib.Path(__file__).resolve().parents[1]/"scripts/source-inventory.py"
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    subprocess.run(["git","init","-q",str(root)],check=True)
    up=root/"upstream";up.mkdir()
    subprocess.run(["git","init","-q",str(up)],check=True)
    (up/"std").mkdir()
    sample=b'// clone for while\nlet a="clone"; for x in a { a.clone(); a.push(x) }\n'
    (up/"std/x.blood").write_bytes(sample)
    (up/"std/missing.blood").write_text("let x=1\n")
    subprocess.run(["git","add","std"],cwd=up,check=True)
    (up/"std/missing.blood").unlink()
    (root/"app.blood").write_text("let x=0\n")
    (root/"old.json").write_text(json.dumps({"batches":[{"completed":True,"files":["std/x.blood"],"result":{"findings":[]}},{"completed":False,"files":["std/missing.blood"]}]}))
    subprocess.run([sys.executable,str(script),"--root",str(root),"--audit","old.json"],check=True,capture_output=True)
    d=json.loads((root/"build/source-inventory.json").read_text())
    assert d["analysis_kind"]=="lexical_inventory_not_semantic_lint"
    assert d["summary"]["files"]==2 and d["summary"]["missing"]==["upstream/std/missing.blood"]
    rows={f["path"]:f for f in d["files"]}
    assert rows["upstream/std/x.blood"]["historical_lint_completed"]
    assert rows["upstream/std/x.blood"]["sha256"]==hashlib.sha256(sample).hexdigest()
    assert rows["upstream/std/x.blood"]["candidates"]=={"clone_tokens":1,"growth_tokens":1,"loops":1}
print("PASS: source inventory hashes, lexical candidates, historical-only coverage and missing files")

#!/usr/bin/env python3
"""Coalesced lint credits only successful all-zero groups; findings require singleton evidence."""
import json, os, pathlib, subprocess, sys, tempfile

script=pathlib.Path(__file__).resolve().parents[1]/"scripts"/"audit-source.py"
with tempfile.TemporaryDirectory() as folder:
    root=pathlib.Path(folder)
    (root/"src").mkdir()
    for i in range(6):(root/"src"/f"{i}.blood").write_text("synthetic\n")
    compiler=root/"compiler"
    compiler.write_text("""#!/usr/bin/env python3
import json, sys
if sys.argv[1:]==["--version"]:
    print("synthetic compiler v1")
    raise SystemExit(0)
paths=sys.argv[3:]
warn=any(x.endswith("/4.blood") for x in paths)
data={"count":int(warn),"errors":0,"warnings":int(warn),"advice":0,
      "findings":[{"severity":"warning","rule":"mock"}] if warn else []}
print(json.dumps(data))
raise SystemExit(int(warn))
""")
    compiler.chmod(0o755)
    env=dict(os.environ,BLOOD_BIN=str(compiler))
    base=[sys.executable,str(script),"--root",str(root),"--scope","src","--batch-size","1","--compact"]
    def run(*args):
        proc=subprocess.run(base+list(args),env=env,capture_output=True,text=True)
        return proc,json.loads((root/"build/source-audit.json").read_text())
    p,report=run("--max-batches","1")
    assert p.returncode==2 and report["completed_files"]==1
    p,report=run("--resume","--coalesce","2","--max-batches","2")
    assert p.returncode==2 and report["completed_files"]==3
    assert report["batches"][1]["coalesced_indices"]==[1,2]
    assert report["batches"][2]["coalesced_indices"]==[1,2]
    p,report=run("--resume","--coalesce","3")
    assert p.returncode==0 and report["completed_files"]==6 and report["complete"]
    assert all("coalesced_indices" not in b for b in report["batches"][3:])
    assert report["batches"][4]["result"]["findings"]==[{"severity":"warning","rule":"mock"}]
    assert sum(b["result"]["warnings"] for b in report["batches"])==1
print("PASS: coalesced zero-diagnostic batches, legacy resume, exact individual warning attribution")

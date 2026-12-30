#!/usr/bin/env python3
"""Contract test using a synthetic compiler; does not count mock results as a Blood audit."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
script=pathlib.Path(__file__).resolve().parents[1]/"scripts"/"audit-source.py"
with tempfile.TemporaryDirectory() as folder:
    root=pathlib.Path(folder)
    (root/"src").mkdir()
    for i in range(3): (root/"src"/f"{i}.blood").write_text(f"synthetic {i}\n")
    compiler=root/"compiler"
    compiler.write_text("""#!/usr/bin/env python3
import json,pathlib,sys
if sys.argv[1:] == ["--version"]:
    print("synthetic compiler v1")
    raise SystemExit(0)
name=sys.argv[-1]
marker=pathlib.Path("first-fail")
if name.endswith("0.blood") and not marker.exists():
    marker.touch()
    print(json.dumps({"error":"synthetic refusal"}))
    raise SystemExit(2)
print(json.dumps({"count":2,"errors":0,"warnings":1,"advice":1,
 "findings":[{"severity":"warning","rule":"synthetic_warn"},{"severity":"advice","rule":"synthetic_advice"}]}))
raise SystemExit(1)
""")
    compiler.chmod(0o755)
    env=dict(os.environ,BLOOD_BIN=str(compiler))
    base=[sys.executable,str(script),"--root",str(root),"--scope","src","--batch-size","1","--max-batches","1","--compact"]
    def run(resume=False):
        p=subprocess.run(base+(["--resume"] if resume else []),env=env,capture_output=True,text=True,check=False)
        return p,json.loads((root/"build/source-audit.json").read_text())
    result,report=run()
    assert result.returncode==2 and report["completed_files"]==0 and report["batches"][0]["index"]==0
    result,report=run(True)
    assert result.returncode==2 and report["completed_files"]==1 and report["batches"][1]["index"]==1
    assert report["batches"][1]["result"]["advice_by_rule"]=={"synthetic_advice":1}
    assert report["batches"][1]["result"]["findings"]==[{"severity":"warning","rule":"synthetic_warn"}]
    result,report=run(True)
    assert result.returncode==2 and report["completed_files"]==2
    result,report=run(True)
    assert result.returncode==0 and report["complete"] and report["completed_files"]==3
    (root/"src/0.blood").write_text("changed")
    result=subprocess.run(base+["--resume"],env=env,capture_output=True)
    assert result.returncode==2 and b"audit inputs changed" in result.stderr
print("PASS: compact audit checkpoint, warning retention, failed-batch fairness, resume and fingerprint refusal")

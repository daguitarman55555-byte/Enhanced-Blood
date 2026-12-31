#!/usr/bin/env python3
"""batch_cases.py EXE CASES.json: record what the native build answers to every command the suites send,
and check that `EXE --batch` gives the same lines from one process.

The suites run against a stand-in program that logs its arguments, so the recorded cases are the ones
already checked against independent mathematics. `wasm_parity.mjs` replays them on another target.
"""
import json,os,pathlib,stat,subprocess,sys,tempfile
exe=str(pathlib.Path(sys.argv[1]).resolve());here=pathlib.Path(__file__).resolve().parent
suites=["differential","algebra_differential","audit_boundaries","poly_certificates","quadratic_certificates","real_root_certificates","square_free_inequality","algebra_v6"]
with tempfile.TemporaryDirectory() as d:
    d=pathlib.Path(d);jobs=[]
    for s in suites:
        w=d/s;w.write_text(f'''#!{sys.executable} -IS
import json,os,subprocess,sys
p=subprocess.run([{exe!r},*sys.argv[1:]],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
with open({str(d/s)+".log"!r},"a") as f:f.write(json.dumps({{"args":sys.argv[1:],"out":p.stdout.decode(),"code":p.returncode}})+"\\n")
sys.stdout.buffer.write(p.stdout);sys.stdout.flush();sys.exit(p.returncode)
''');w.chmod(0o755);jobs.append((s,subprocess.Popen([sys.executable,str(here/(s+".py")),str(w)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)))
    for s,p in jobs:
        out,_=p.communicate()
        if p.returncode:sys.exit(f"{s} failed on the native build:\n{out.decode()}")
    seen={}
    for s in suites:
        for l in (d/(s+".log")).read_text().splitlines():
            c=json.loads(l)
            if c["args"] and not any(x in w for w in c["args"] for x in "\t\n"):seen[json.dumps(c["args"])]=c
cases=list(seen.values())
pathlib.Path(sys.argv[2]).write_text(json.dumps(cases))
feed="".join("\t".join(c["args"])+"\n" for c in cases);want="".join(c["out"] for c in cases)
def batch(text):return subprocess.run([exe,"--batch"],input=text,text=True,capture_output=True,check=True,timeout=300).stdout
assert batch(feed)==want
assert batch(feed.rstrip("\n"))==want  # no newline after the last command
assert batch("")=="" and batch("1/3\n\n2^2\n").splitlines()[::2]==["EXACT 1/3","EXACT 4"]
assert batch("1"*1048600+"\n1\n").splitlines()[-1]!=""
print(f"PASS: {len(cases)} recorded commands from {len(suites)} suites give the same bytes in one --batch process")

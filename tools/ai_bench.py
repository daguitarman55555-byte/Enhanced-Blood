#!/usr/bin/env python3
"""Grade Blood repairs against hidden tests.

  ai_bench.py --prompts                 print each task's prompt and starting code as JSON lines
  ai_bench.py --solutions DIR           grade DIR/<task id>.blood
  ai_bench.py --self-check              reference solutions must pass and starting code must fail
"""
import argparse, concurrent.futures, json, pathlib, sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from ai_exec import execute
TASKS = pathlib.Path(__file__).resolve().parents[1]/"benchmarks/ai"

def grade(d, source):
    if not source.is_file(): return {"id":d.name,"status":"missing","diagnostics":[],"failures":[]}
    r = execute(source,d/"tests.blood",wall=json.loads((d/"task.json").read_text())["wall_s"])
    # A submission passes only when the hidden tests really ran.
    if r["status"]=="passed" and not r.get("tests",{}).get("passed"): r["status"] = "no_tests"
    return {"id":d.name,"status":r["status"],"diagnostics":r.get("diagnostics",[]),"failures":r.get("failures",[])}

def cli():
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--prompts",action="store_true")
    g.add_argument("--solutions",type=pathlib.Path)
    g.add_argument("--self-check",action="store_true")
    a = p.parse_args()
    dirs = sorted(x.parent for x in TASKS.glob("*/task.json"))
    if a.prompts:
        for d in dirs: print(json.dumps({**json.loads((d/"task.json").read_text()),"start":(d/"start.blood").read_text()}))
        return 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        if a.self_check:
            good = list(pool.map(lambda d:grade(d,d/"solution.blood"),dirs)); bad = list(pool.map(lambda d:grade(d,d/"start.blood"),dirs))
            wrong = [r for r in good if r["status"]!="passed"]+[r for r in bad if r["status"] not in ("rejected","tests_failed","timeout")]
            print(json.dumps({"tasks":len(dirs),"ok":bool(dirs) and not wrong,"wrong":wrong,"start_status":{r["id"]:r["status"] for r in bad}}))
            return 1 if wrong or not dirs else 0
        rows = list(pool.map(lambda d:grade(d,a.solutions/f"{d.name}.blood"),dirs))
    print(json.dumps({"tasks":len(rows),"passed":sum(r["status"]=="passed" for r in rows),"results":rows}))
    return 0

if __name__=="__main__":
    sys.exit(cli())

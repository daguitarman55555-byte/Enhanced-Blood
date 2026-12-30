#!/usr/bin/env python3
"""Aggregate native Blood structured check/lint/map outputs for AI tools.
No shell evaluation, package installation, or target program execution.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--entry", default="exact.main")
parser.add_argument("--path", default="packages/exact")
parser.add_argument("--timeout", type=int, default=120)
args = parser.parse_args()
root = pathlib.Path(__file__).resolve().parents[1]
path = (root / args.path).resolve()
if not path.is_relative_to(root) or not path.exists() or not 1 <= args.timeout <= 600:
    parser.error("path must be inside workspace; timeout must be 1–600 seconds")
rel = str(path.relative_to(root))
if args.entry.startswith("-") or rel.startswith("-"):
    parser.error("entry and path cannot be flags")
compiler = os.environ.get("BLOOD_BIN", "blood")

def query(verb, target, *flags):
    try:
        p = subprocess.run([compiler, "--json", verb, *flags, target], cwd=root, capture_output=True,
                           text=True, timeout=args.timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available":False,"error":type(exc).__name__}
    try:
        result = json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"available":False,"exit_code":p.returncode,"stderr":p.stderr[-4000:]}
    return {"available":True,"exit_code":p.returncode,"data":result}

check = query("check", args.entry)
lint = query("lint", rel)
module_map = query("map", rel)
# The compiler can emit all symbol outlines in one query, including private
# definitions and tests. Group by source file instead of spawning N processes.
outline = query("map", rel, "--outline", "--all")
outlines = {}
if outline.get("available") and isinstance(outline.get("data"),list):
    for row in outline["data"]:
        file = row["file"]
        outlines.setdefault(file,{"available":True,"exit_code":0,"data":[]})["data"].append(row)
else:
    outline["available"] = False
ok = all(item.get("available") and item.get("exit_code")==0
         for item in (check,lint,module_map,outline))
print(json.dumps({"schema_version":1,"ok":ok,"check":check,"lint":lint,
                  "module_map":module_map,"outline_query":{k:v for k,v in outline.items() if k!="data"},"outlines":outlines},
                 separators=(",",":")))
sys.exit(0 if ok else 1)

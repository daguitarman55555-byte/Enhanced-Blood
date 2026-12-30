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

def query(verb, target):
    try:
        p = subprocess.run([compiler, "--json", verb, target], cwd=root, capture_output=True,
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
files = sorted(path.rglob("*.blood")) if path.is_dir() else [path]
if len(files)>64:
    parser.error("inspect at most 64 Blood source files per invocation")
outlines = {str(f.relative_to(root)):query("map",str(f.relative_to(root))) for f in files
            if f.resolve().is_relative_to(root) and not f.is_symlink()}
ok = all(item.get("available") and item.get("exit_code")==0
         for item in (check,lint,module_map,*outlines.values()))
print(json.dumps({"schema_version":1,"ok":ok,"check":check,"lint":lint,
                  "module_map":module_map,"outlines":outlines},
                 separators=(",",":")))
sys.exit(0 if ok else 1)

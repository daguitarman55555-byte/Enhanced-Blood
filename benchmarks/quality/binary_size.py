"""Inspect ELF sections and verify an opt-in debug-stripped copy, never mutate input."""
import argparse
import json
from pathlib import Path
import re
import shutil
from native_scorecard import measured, oracle, validate

def sections(path):
    data,_=measured(["readelf","-SW",str(path)])
    rows=[]
    for line in data.decode().splitlines():
        m=re.match(r"\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+[0-9a-fA-F]+\s+[0-9a-fA-F]+\s+([0-9a-fA-F]+)",line)
        if m:rows.append({"name":m[1],"type":m[2],"size_bytes":int(m[3],16)})
    if not rows:raise ValueError("no ELF sections found")
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("exe",type=Path);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    orig=a.exe.resolve(strict=True);candidate=a.out/"stripped-debug"
    if candidate.resolve()==orig:raise ValueError("refusing to strip source executable")
    shutil.copy2(orig,candidate)
    measured(["strip","--strip-debug",str(candidate)])
    want=oracle()
    for x in (orig,candidate):
        raw,_=measured([str(x)]);validate(raw,want)
    before,after=orig.stat().st_size,candidate.stat().st_size
    report={"schema":"blood-binary-size/1","before_bytes":before,"after_bytes":after,"bytes_saved":before-after,
            "before_sections":sections(orig),"after_sections":sections(candidate),"all_outputs_exact":True,
            "notes":["Only debug metadata is stripped. Native diagnostic/source mapping fidelity is not certified by this workload. Source binary untouched. Do not use stripped copy as default."]}
    (a.out/"size.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"PASS: full outputs equal, {before} -> {after} bytes, saved {before-after}")
if __name__=="__main__":main()

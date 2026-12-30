#!/usr/bin/env python3
"""Full Blood source inventory + lexical candidate counts, NOT semantic lint.
Run outside upstream, from Enhanced Blood. Audits are historical evidence only.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

# Approximate token scanner: ignore ordinary comments and quoted strings. String
# interpolation, nested block comments, unusual literal forms are not interpreted.
# Counts are candidate search aids, never resolved calls or diagnosed bugs.
TOKEN=re.compile(rb'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_][A-Za-z_0-9]*',re.DOTALL)
WORDS={
    b"for":"loops",b"while":"loops",b"loop":"loops",
    b"clone":"clone_tokens",b"get_cloned":"clone_tokens",
    b"with_capacity":"allocation_tokens",b"filled":"allocation_tokens",
    b"new":"allocation_tokens",b"push":"growth_tokens",b"insert":"growth_tokens",
    b"sort":"sort_tokens",b"sort_by":"sort_tokens",
}

def git_files(root,untracked):
    args=["git","ls-files","-z","--cached"]
    if untracked:args+=["--others","--exclude-standard"]
    return sorted({os.fsdecode(n) for n in subprocess.check_output(args,cwd=root).split(b"\0")
                   if n.endswith(b".blood")})

def analyze(data):
    count=collections.Counter()
    for m in TOKEN.finditer(data):
        k=WORDS.get(m.group())
        if k:count[k]+=1
    return dict(sorted(count.items()))

def run(root,output,audits,top):
    upstream=root/"upstream"
    # Outer repo includes original additions that have not been committed yet.
    selected=[(root,s,"enhanced") for s in git_files(root,True)]
    if upstream.is_dir():
        selected += [(upstream,s,s.split("/",1)[0]) for s in git_files(upstream,False)]
    historical=set()
    for audit in audits:
        d=json.loads(audit.read_text())
        for batch in d.get("batches",[]):
            if batch.get("completed") and isinstance(batch.get("result",{}).get("findings"),list):
                historical.update("upstream/"+f for f in batch["files"])
    files=[]; groups=collections.defaultdict(collections.Counter); missing=[]
    for base,s,group in selected:
        p=base/s
        name=str(p.relative_to(root))
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root):
            missing.append(name);continue
        data=p.read_bytes()
        digest=hashlib.sha256(data).hexdigest()
        counts=analyze(data)
        row=dict(path=name,sha256=digest,bytes=len(data),lines=data.count(b"\n")+(bool(data) and not data.endswith(b"\n")),group=group,
                 manifest=p.name in ("package.blood","workspace.blood"),historical_lint_completed=name in historical,candidates=counts)
        files.append(row)
        g=groups[group];g["files"]+=1;g["bytes"]+=len(data);g["lines"]+=row["lines"];g["historical_lint_completed"]+=row["historical_lint_completed"]
        g["manifest"]+=row["manifest"];g.update(counts)
    files.sort(key=lambda x:x["path"])
    ranking=sorted(files,key=lambda f:(-f["candidates"].get("clone_tokens",0),f["path"]))[:top]
    summary={"files":len(files),"missing":missing,"historical_lint_completed":sum(f["historical_lint_completed"] for f in files),
             "groups":{k:dict(v) for k,v in sorted(groups.items())},"top_clone_token_files":[{"path":f["path"],"tokens":f["candidates"].get("clone_tokens",0)} for f in ranking]}
    payload={"schema_version":1,"analysis_kind":"lexical_inventory_not_semantic_lint","historical_audits":[str(a.relative_to(root)) for a in audits],"summary":summary,"files":files}
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",dir=output.parent,encoding="utf-8",delete=False) as handle:
        temp=Path(handle.name);json.dump(payload,handle,separators=(",",":"),sort_keys=True);handle.write("\n")
    temp.replace(output)
    return summary

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=".")
    p.add_argument("--out",default="build/source-inventory.json")
    p.add_argument("--audit",nargs="*",default=[])
    p.add_argument("--top",type=int,default=20)
    a=p.parse_args()
    root=Path(a.root).resolve();output=(root/a.out).resolve();audits=[(root/name).resolve() for name in a.audit]
    if not output.is_relative_to(root) or output.suffix!=".json" or any(not x.is_relative_to(root) for x in audits) or not 1<=a.top<=1000:p.error("paths must be within root and output JSON; top 1..1000")
    print(json.dumps(run(root,output,audits,a.top),separators=(",",":")))

if __name__=="__main__":main()

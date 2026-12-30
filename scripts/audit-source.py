#!/usr/bin/env python3
"""Bounded, resumable compiler lint batches with explicit source-file coverage."""
import argparse
import collections
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

p=argparse.ArgumentParser()
p.add_argument("--root",default=".")
p.add_argument("--scope",nargs="+",default=["packages/exact","upstream/pkg/rational"])
p.add_argument("--out",default="build/source-audit.json")
p.add_argument("--batch-size",type=int,default=32)
p.add_argument("--timeout",type=int,default=120)
p.add_argument("--max-batches",type=int,default=0,help="0 = no cap; set for long scans")
p.add_argument("--resume",action="store_true")
p.add_argument("--small-first",action="store_true",help="schedule smaller source files first, useful for expensive compiler-wide audits")
p.add_argument("--coalesce",type=int,default=1,help="try clean groups of singleton batches, falling back to individual lint on any diagnostic or failure")
p.add_argument("--compact",action="store_true",help="retain warning/error detail and aggregate advice by rule for portable checkpoints")
a=p.parse_args()
root=pathlib.Path(a.root).resolve()
out=(root/a.out).resolve()
if not root.is_dir() or not out.is_relative_to(root) or out.suffix!=".json" or not 1<=a.batch_size<=128 or not 1<=a.timeout<=1800 or a.max_batches<0 or not 1<=a.coalesce<=16 or (a.coalesce>1 and a.batch_size!=1):
    p.error("invalid root, output, batch or timeout")
files=set()
for scope in a.scope:
    path=(root/scope).resolve()
    if not path.is_relative_to(root) or not path.exists():
        p.error("scope must be an existing path inside root")
    for f in (path.rglob("*.blood") if path.is_dir() else [path]):
        if f.is_file() and f.suffix==".blood" and f.resolve().is_relative_to(root) and not f.is_symlink():
            rel=str(f.relative_to(root))
            # These are manifest data files, not lintable definitions.
            if f.name not in {"workspace.blood","package.blood"}:
                files.add(rel)
if not files:p.error("no Blood source files selected")
compiler=os.environ.get("BLOOD_BIN","blood")
def digest():
    # Hash the complete selected input set, not just the current batch, because
    # cross-file dependencies can affect diagnostics. Outside-scope changes are
    # not covered by this fingerprint, so resume is only for unchanged workspaces.
    h=hashlib.sha256()
    h.update(subprocess.check_output([compiler,"--version"],cwd=root,timeout=10))
    h.update(os.environ.get("BLOOD_STD_STORE","").encode())
    for name in sorted(files):
        h.update(name.encode()+b"\0")
        h.update(hashlib.sha256((root/name).read_bytes()).digest())
    return h.hexdigest()
fingerprint=digest()
ordered=sorted(files,key=(lambda name: ((root/name).stat().st_size,name)) if a.small_first else None)
batches=[ordered[i:i+a.batch_size] for i in range(0,len(ordered),a.batch_size)]
report={"schema_version":1,"fingerprint":fingerprint,"scope":a.scope,"files":len(ordered),
        "batch_size":a.batch_size,"compact":a.compact,"small_first":a.small_first,"batches":[]}
if a.resume and out.exists():
    old=json.loads(out.read_text())
    if old.get("fingerprint")!=fingerprint or old.get("batch_size")!=a.batch_size or old.get("compact",False)!=a.compact or old.get("small_first",False)!=a.small_first:
        p.error("audit inputs changed; restart without --resume")
    report=old
def save():
    report["completed_files"]=sum(len(b["files"]) for b in report["batches"] if b.get("completed"))
    report["complete"]=report["completed_files"]==len(ordered)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=out.parent,delete=False) as f:
        tmp=pathlib.Path(f.name);json.dump(report,f,separators=(",",":"));f.write("\n")
    tmp.replace(out)
done={b["index"]:b for b in report["batches"] if b.get("completed")}
attempted=0
# On resume, prioritize never-attempted work so an expensive failed batch
# cannot starve the rest of the inventory. Retry failures after new batches.
previous={b["index"] for b in report["batches"]}
pending=[i for i in range(len(batches)) if i not in done]
pending.sort(key=lambda i:(i in previous,i))
def run_batch(i):
    batch=batches[i]
    item={"index":i,"files":batch,"completed":False}
    try:
        r=subprocess.run([compiler,"--json","lint",*batch],cwd=root,text=True,capture_output=True,timeout=a.timeout)
        item["exit_code"]=r.returncode
        data=json.loads(r.stdout)
        # A warning exit is still a completed analysis with actionable findings.
        if r.returncode in (0,1) and isinstance(data,dict) and "findings" in data:
            if a.compact:
                findings=data["findings"]
                data["advice_by_rule"]=dict(collections.Counter(f.get("rule","unknown") for f in findings if f.get("severity")=="advice"))
                data["findings"]=[f for f in findings if f.get("severity")!="advice"]
            item["result"]=data;item["completed"]=True
        else:item["error"]=str(data)[:2000]
    except (subprocess.TimeoutExpired,OSError,ValueError) as err:
        item["error"]=type(err).__name__
    return item

def record(items):
    indices={item["index"] for item in items}
    report["batches"]=[x for x in report["batches"] if x["index"] not in indices]+items
    report["batches"].sort(key=lambda x:x["index"])
    save()

def try_clean_group(indices):
    paths=[batches[i][0] for i in indices]
    try:
        r=subprocess.run([compiler,"--json","lint",*paths],cwd=root,text=True,capture_output=True,timeout=a.timeout)
        data=json.loads(r.stdout)
        # Never split a nonempty diagnostic report or infer per-file findings.
        # Only a successful all-zero group may credit each constituent file.
        if (r.returncode==0 and isinstance(data,dict) and
            all(data.get(k)==0 for k in ("count","errors","warnings","advice")) and
            data.get("findings")==[]):
            if a.compact:data["advice_by_rule"]={}
            return [{"index":i,"files":batches[i],"completed":True,"exit_code":0,
                     "result":data,"coalesced_indices":indices} for i in indices]
    except (subprocess.TimeoutExpired,OSError,ValueError):
        pass
    return None

pos=0
group_misses=0
while pos<len(pending):
    remaining=(a.max_batches-attempted) if a.max_batches else len(pending)-pos
    if remaining<=0:break
    size=min(a.coalesce,remaining,len(pending)-pos) if group_misses<2 else 1
    indices=pending[pos:pos+size]
    # Only coalesce fresh work. Failed old batches get individual retries.
    if any(i in previous for i in indices):indices=indices[:1]
    if len(indices)>1:
        result=try_clean_group(indices)
        if result is not None:
            record(result)
            group_misses=0
        else:
            group_misses+=1
            for i in indices:record([run_batch(i)])
    else:
        record([run_batch(indices[0])])
    attempted+=len(indices)
    pos+=len(indices)
save()
print(json.dumps({k:report[k] for k in ("files","completed_files","complete")}))
sys.exit(0 if report["complete"] else 2)

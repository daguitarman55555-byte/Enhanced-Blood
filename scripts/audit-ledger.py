#!/usr/bin/env python3
"""Per-file audit ledger that survives interruption.

  audit-ledger.py update [--lint SCOPE=REPORT.json]... [--check SCOPE=LOG]... [--tests SCOPE=LOG]...
  audit-ledger.py read FILE... --note TEXT     record a line-by-line human or AI reading
  audit-ledger.py next [-n N]                  unread files, most consequential first
  audit-ledger.py summary

Evidence is stored with the SHA-256 of the file it was made for. When a file changes, its evidence
is dropped and the file is unresolved again. A run that did not finish records nothing.
"""
import argparse, collections, hashlib, json, pathlib, re, subprocess, sys
R=pathlib.Path(__file__).resolve().parents[1];L=R/"docs/audits/ledger.json"
AREAS=("compiler","std","pkg","apps","tools","examples","bench")
# Reading order: silent wrong results first, then memory and trust boundaries, then the rest.
ORDER=[r"packages/exact/",r"upstream/std/(bigint|num|bits|math|rt|mem)",r"upstream/pkg/rational",r"upstream/compiler/(own|check|ir|opt|lower|llvm)",r"upstream/std/",r"upstream/compiler/",r"upstream/pkg/(tls|crypto|http|sql|bsqlite)",r"upstream/pkg/"]
def git(*a):return subprocess.run(["git",*a],cwd=R,text=True,capture_output=True,check=True).stdout
def inventory():
    out={}
    names=git("ls-files").split("\n")+git("ls-files","--others","--exclude-standard").split("\n")
    names+=["upstream/"+n for a in("ls-files",) for n in subprocess.run(["git","-C",str(R/"upstream"),"ls-files","--cached","--others","--exclude-standard"],text=True,capture_output=True,check=True).stdout.split("\n") if n]
    for n in sorted(set(names)):
        p=R/n
        if n and p.is_file() and not p.is_symlink() and p!=L and p.suffix in(".blood",".py",".sh",".md",".patch",".c",".h",".js",".mjs",".html",".json",".yml",".ps1"):
            b=p.read_bytes();out[n]={"sha":hashlib.sha256(b).hexdigest()[:24],"lines":b.count(b"\n")}
    return out
def load():
    old=json.loads(L.read_text()) if L.exists() else {"files":{},"runs":[]}
    inv=inventory()
    for n,e in inv.items():
        o=old["files"].get(n)
        if o and o["sha"]==e["sha"]:e.update({k:v for k,v in o.items() if k not in e})
    stale=[n for n,o in old["files"].items() if n in inv and inv[n]["sha"]!=o["sha"] and set(o)-{"sha","lines"}]
    return {"schema":"blood-ledger/1","runs":old["runs"],"files":inv},stale
def save(d):
    L.parent.mkdir(parents=True,exist_ok=True)
    body=",\n".join(json.dumps(k)+":"+json.dumps(v,sort_keys=True,separators=(",",":")) for k,v in sorted(d["files"].items()))
    L.write_text('{"schema":"blood-ledger/1",\n"runs":'+json.dumps(d["runs"],indent=1)+',\n"files":{\n'+body+"\n}}\n")
def scoped(d,scope):return [n for n in d["files"] if n.endswith(".blood") and (n==scope or n.startswith(scope.rstrip("/")+"/"))]
def summary(d):
    rows=collections.OrderedDict()
    for n,e in d["files"].items():
        area="/".join(n.split("/")[:2]) if n.startswith(("upstream/","packages/")) and n.count("/")>1 else n.split("/")[0] if "/" in n else "(root)"
        r=rows.setdefault(area,collections.Counter());r["files"]+=1;r["lines"]+=e["lines"]
        for k in("read","lint","check","tests"):r[k]+=k in e
        r["modified"]+=bool(e.get("modified"));r["unread"]+="read" not in e
    out=["| Area | Files | Lines | Read line by line | Lint run | Type-checked | In a test run | Modified |","|---|--:|--:|--:|--:|--:|--:|--:|"]
    tot=collections.Counter()
    for a,r in sorted(rows.items(),key=lambda x:-x[1]["lines"]):
        tot.update(r);out.append(f"| {a} | {r['files']} | {r['lines']:,} | {r['read']} | {r['lint']} | {r['check']} | {r['tests']} | {r['modified']} |")
    out.append(f"| **Total** | {tot['files']} | {tot['lines']:,} | {tot['read']} | {tot['lint']} | {tot['check']} | {tot['tests']} | {tot['modified']} |")
    return "\n".join(out)
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);s=p.add_subparsers(dest="v",required=True)
u=s.add_parser("update")
for k in("lint","check","tests"):u.add_argument("--"+k,action="append",default=[],metavar="SCOPE=FILE")
r=s.add_parser("read");r.add_argument("files",nargs="+");r.add_argument("--note",required=True)
n=s.add_parser("next");n.add_argument("-n",type=int,default=20)
s.add_parser("summary");a=p.parse_args()
d,stale=load()
if a.v=="update":
    pin=git("submodule","status","upstream").split()[0].lstrip("+-U")
    base=set(subprocess.run(["git","-C",str(R/"upstream"),"diff","--name-only","5e39bf1df33b6f948a10ad29dc8060682bf0233d"],text=True,capture_output=True,check=True).stdout.split())
    base|=set(subprocess.run(["git","-C",str(R/"upstream"),"ls-files","--others","--exclude-standard"],text=True,capture_output=True,check=True).stdout.split())
    mine=set(git("diff","--name-only","4193fdbe193ed3b5c27a8056d0fc626feb9c8ff9").split())|set(git("ls-files","--others","--exclude-standard").split())
    for f,e in d["files"].items():
        e.pop("modified",None)
        if f.startswith("upstream/") and f[9:] in base or f in mine:e["modified"]=1
    for item in a.lint:
        scope,path=item.split("=",1);x=json.loads(pathlib.Path(path).read_text())
        if "findings" not in x:sys.exit(f"{path}: not a completed lint report")
        by=collections.defaultdict(collections.Counter)
        root="upstream/" if scope.startswith("upstream/") else ""
        for f in x["findings"]:by[root+f["span"]["file"]][f["severity"]]+=1
        for f in scoped(d,scope):d["files"][f]["lint"]={k[0]:v for k,v in sorted(by[f].items())}
        d["runs"].append({"kind":"lint","scope":scope,"files":len(scoped(d,scope)),"errors":x["errors"],"warnings":x["warnings"],"advice":x["advice"]})
    for item in a.check:
        scope,path=item.split("=",1);t=pathlib.Path(path).read_text(errors="replace")
        if not re.search(r"^ok: check",t,re.M):sys.exit(f"{path}: check did not finish clean")
        for f in scoped(d,scope):d["files"][f]["check"]=1
        d["runs"].append({"kind":"check","scope":scope,"files":len(scoped(d,scope)),"result":"ok"})
    for item in a.tests:
        scope,path=item.split("=",1);t=pathlib.Path(path).read_text(errors="replace")
        m=re.findall(r"^(?:ok )?listed=.*$",t,re.M)
        if not m:sys.exit(f"{path}: test run did not finish")
        for f in scoped(d,scope):d["files"][f]["tests"]=1
        d["runs"].append({"kind":"tests","scope":scope,"result":m[-1]})
    seen=[];[seen.append(x) for x in d["runs"] if x not in seen];d["runs"]=seen;save(d)
    if stale:print(f"{len(stale)} changed files lost their old evidence",file=sys.stderr)
elif a.v=="read":
    for f in a.files:
        if f not in d["files"]:sys.exit(f"not in the inventory: {f}")
        d["files"][f]["read"]=a.note
    save(d)
elif a.v=="next":
    rank=lambda f:next((i for i,x in enumerate(ORDER) if re.match(x,f)),len(ORDER))
    todo=sorted((f for f,e in d["files"].items() if "read" not in e and f.endswith(".blood") and "_tests" not in f),key=lambda f:(rank(f),-d["files"][f]["lines"],f))
    for f in todo[:a.n]:print(d["files"][f]["lines"],f)
print(summary(d)) if a.v in("update","summary") else None

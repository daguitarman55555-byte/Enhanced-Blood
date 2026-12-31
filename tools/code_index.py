#!/usr/bin/env python3
"""Incremental, compact, queryable index of a Blood workspace for AI tools.

Every fact comes from the Blood compiler (`map --outline`, `show --callers`); nothing is inferred
from source text. Text is used only to choose which targets must be asked again after an edit.

  code_index.py build  [PATH...]          full or incremental update of build/code-index.json
  code_index.py query  callers|callees|impact|depends|tests|file|find|brief|effects NAME
  code_index.py batch                    JSON lines on stdin; one indexed graph per batch
"""
import argparse, collections, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from code_map import atomic_write, batches, canonical, identifiers, is_std, reports, run

SCHEMA = "blood-index/2"
KINDS = ("reference","call_or_candidate")
WORD = re.compile(rb"[A-Za-z_][A-Za-z0-9_]*")

def leaf(name):
    return re.split(r"[.: ]",name)[-1] or name

def scan(root, files):
    hashes, words = {}, {}
    for f in files:
        data = (root/f).read_bytes()
        hashes[f] = hashlib.sha256(data).hexdigest()
        words[f] = {w.decode() for w in WORD.findall(data)}
    return hashes, words

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def workspace_sources(root, own):
    """Include previously unseen out-of-scope callers and package declarations."""
    other = {}
    for directory, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in files:
            if name.endswith(".blood"):
                p = pathlib.Path(directory) / name
                rel = p.relative_to(root).as_posix()
                if rel not in own:
                    other[rel] = digest(p)
    return other

def store_identity(root):
    selected = os.environ.get("BLOOD_STD_STORE")
    if not selected:
        return ""
    store = (root/selected).resolve()
    if store.is_file():
        return digest(store)
    h = hashlib.sha256()
    for p in sorted(store.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(store).as_posix().encode())
            h.update(b"\0")
            h.update(bytes.fromhex(digest(p)))
    return h.hexdigest()

def compiler_identity(compiler, root, timeout):
    # Resolve relative PATH entries as the compiler subprocess (cwd=root) does.
    search = os.pathsep.join(str(root/p) if not os.path.isabs(p) else p
                            for p in os.get_exec_path())
    candidate = str(root/compiler) if os.path.dirname(compiler) else shutil.which(compiler, path=search)
    if not candidate:
        raise RuntimeError("Blood compiler not found")
    executable = pathlib.Path(candidate).resolve()
    version = subprocess.run([str(executable), "--version"], cwd=root, capture_output=True,
                             text=True, timeout=timeout, check=True).stdout.strip()
    return str(executable), version, digest(executable)

def ask(compiler, root, names, by_name, timeout, batch):
    """Incoming edges {(source id, target id): kind} plus lines, for uniquely named targets."""
    edges, lines, extern, missing = {}, {}, {}, set()
    for rank, kind in enumerate(("all","calls")):
        for part in batches(names,batch):
            rows, absent = reports(run(compiler,root,["show","--callers","--kind",kind,*part],timeout,True))
            missing.update(absent)
            seen = set()
            for row in rows:
                ids = by_name.get(row["target"],())
                if len(ids) != 1:
                    continue
                if row["target"] not in part:
                    raise RuntimeError("compiler returned an unrequested target")
                seen.add(row["target"])
                target = next(iter(ids))
                for c in row["callers"]:
                    key = c["file"]+"::"+c["name"]
                    extern[key] = {"id":key,"name":c["name"],"file":c["file"],"kind":c["kind"],"signature":"","external":True}
                    lines[key] = c.get("line") or 0
                    pair = (key,target)
                    edges[pair] = max(rank,edges.get(pair,0))
            missing.update(set(part)-seen)
    return edges, lines, extern, missing

def unpack(index):
    ids = [index["files"][s[1]]+"::"+s[0] for s in index["symbols"]]
    edges = {(ids[a],ids[b]):k for b, row in enumerate(index["callers"]) for a, k in row}
    nodes = {}
    for i, s in enumerate(index["symbols"]):
        nodes[ids[i]] = {"id":ids[i],"name":s[0],"file":index["files"][s[1]],"kind":index["kinds"][s[2]],
                         "line":s[3],"signature":s[4],"doc":s[5],"external":bool(s[6])}
    return nodes, edges

def pack(nodes, edges, meta):
    order = sorted(nodes)
    at = {k:i for i,k in enumerate(order)}
    files = sorted({n["file"] for n in nodes.values()})
    kinds = sorted({n["kind"] for n in nodes.values()})
    fi, ki = {f:i for i,f in enumerate(files)}, {k:i for i,k in enumerate(kinds)}
    callers = [[] for _ in order]
    for (a,b), k in edges.items():
        callers[at[b]].append([at[a],k])
    return {"schema":SCHEMA,**meta,"edge_kinds":KINDS,"files":files,"kinds":kinds,
            "columns":["name","file","kind","line","signature","doc","external"],
            "symbols":[[nodes[k]["name"],fi[nodes[k]["file"]],ki[nodes[k]["kind"]],nodes[k].get("line") or 0,
                        nodes[k].get("signature",""),nodes[k].get("doc",""),int(bool(nodes[k].get("external")))] for k in order],
            "callers":[sorted(r) for r in callers]}

def build(root, out, paths, include_std, timeout, batch, fresh, heuristic=False):
    compiler, version, binary_hash = compiler_identity(os.environ.get("BLOOD_BIN","blood"),root,timeout)
    outline = run(compiler,root,["map","--outline","--all",*paths],timeout)
    if not include_std:
        outline = [r for r in outline if not is_std(r["file"])]
    nodes, by_name, duplicates = identifiers(outline)
    if not nodes:
        raise RuntimeError("the compiler reported no definitions for this scope")
    own = sorted({n["file"] for n in nodes.values()})
    hashes, words = scan(root,own)
    duplicated = set(duplicates)
    unique = sorted(n for n,ids in by_name.items() if len(ids)==1 and not ids & duplicated and not n.startswith("-"))
    other = workspace_sources(root, hashes)
    meta = {"paths":paths,"include_std":include_std,"compiler":version,"compiler_sha256":binary_hash,
            "std_store":store_identity(root),"heuristic":heuristic}
    old = None
    if not fresh and out.exists():
        try:
            old = json.loads(out.read_text(encoding="utf-8"))
            if old.get("schema")!=SCHEMA or any(old.get(k)!=v for k,v in meta.items()):
                old = None
        except (OSError,ValueError):
            old = None
    full_refresh = old is None
    if old is None:
        names, kept, changed = unique, {}, own
        old_nodes = {}
    else:
        old_nodes, old_edges = unpack(old)
        changed = [f for f in own if old["hashes"].get(f)!=hashes[f]]
        gone = {f for f in old["hashes"] if f not in hashes}
        # A changed definition set can redirect a name in any file, so every target that shares a
        # last component with an added, removed or re-signed definition is asked again.
        def surface(ns): return {(k,n["kind"],n["signature"]) for k,n in ns.items() if not n.get("external")}
        moved = {leaf(k.split("::",1)[1]) for k,_,_ in surface(nodes)^surface(old_nodes)}
        text = set().union(*(words[f] for f in changed)) if changed else set()
        # Types, traits and impls are reached without spelling their name (operators, derives, method
        # and field lookup), so those kinds are always asked again when anything changed.
        def stale(n):
            node = nodes[next(iter(by_name[n]))]
            return bool(changed or gone) and (node["file"] in changed or node["kind"]!="fn" or leaf(n) in moved or leaf(n) in text)
        names = [n for n in unique if stale(n)]
        dirty = set(changed)|gone
        again = {next(iter(by_name[n])) for n in names}
        ext_hash = old["external_hashes"]
        now, _ = scan(root,[f for f in ext_hash if (root/f).is_file()])
        dirty |= {f for f in ext_hash if now.get(f)!=ext_hash[f]}
        kept = {(a,b):k for (a,b),k in old_edges.items() if b in nodes and b not in again and a.split("::",1)[0] not in dirty}
        external_changed = any(now.get(f)!=ext_hash[f] for f in ext_hash) or old["workspace_other_hashes"]!=other
        # Lexical invalidation cannot prove all semantic dependencies after an edit. In
        # strict/default mode requery all targets after any source change; unchanged builds
        # still reuse every edge and skip all compiler caller queries.
        if external_changed or (not heuristic and (changed or gone or moved)):
            names, kept = unique, {}
            full_refresh = True
    fresh_edges, lines, extern, missing = ask(compiler,root,names,by_name,timeout,batch) if names else ({},{},{},set())
    if old is not None and not full_refresh:
        missing.update(set(old["unresolved"]) & (set(unique)-set(names)))
    edges = {**kept,**fresh_edges}
    for a,b in edges:
        if a not in nodes:
            nodes[a] = extern.get(a) or old_nodes[a]
    for k,n in nodes.items():
        n["line"] = lines.get(k) or ((old_nodes.get(k) or {}).get("line") if not full_refresh and n["file"] not in changed else 0) or 0
    outside = sorted({n["file"] for n in nodes.values()}-set(own))
    ext_hashes, _ = scan(root,[f for f in outside if (root/f).is_file()])
    meta.update(hashes=hashes,external_hashes=ext_hashes,workspace_other_hashes=other,
                unresolved=sorted(missing|set(duplicates)|(set(by_name)-set(unique))))
    index = pack(nodes,edges,meta)
    atomic_write(out,canonical(index)+"\n")
    return index, {"mode":"full" if old is None else "incremental","changed_files":len(changed),
                   "queried_targets":len(names),"targets":len(unique),"symbols":len(nodes),"edges":len(edges),"bytes":out.stat().st_size}

def split_signature(sig):
    """Effects and ownership exactly as the compiler prints them."""
    def row(word):
        m = re.search(rf"\b{word} \{{([^}}]*)\}}",sig)
        return [x.strip() for x in m[1].split(",") if x.strip()] if m else []
    depth, args, cur, start = 0, [], "", sig.find("(")
    for ch in sig[start+1:] if start>=0 else "":
        if ch in "([{<": depth += 1
        elif ch in ")]}" or ch==">" and not cur.endswith("-"):
            if ch==")" and depth==0: break
            depth -= 1
        if ch=="," and depth==0: args.append(cur); cur=""
        else: cur += ch
    if cur.strip(): args.append(cur)
    own = {}
    for a in args:
        m = re.match(r"\s*(mut |move )?(\w+)\s*:",a)
        if m: own[m[2]] = (m[1] or "borrow").strip()
    return {"needs":row("needs"),"fails":row("fails"),"ownership":own}

class View:
    def __init__(self, index, indexed=False):
        self.x = index
        self.names = [s[0] for s in index["symbols"]]
        self.out = [[] for _ in self.names]
        for b,row in enumerate(index["callers"]):
            for a,k in row: self.out[a].append([b,k])
        self.lookup = None
        if indexed:
            self.lookup = {}
            self.files = collections.defaultdict(list)
            self.lower_names = []
            for i, n in enumerate(self.names):
                f = index["files"][index["symbols"][i][1]]
                old = self.lookup.get(n)
                if old is None: self.lookup[n] = i
                elif isinstance(old, int): self.lookup[n] = [old,i]
                else: old.append(i)
                self.files[f].append(i)
                lower = n.lower()
                self.lower_names.append(n if lower == n else lower)
    def find(self, name):
        if self.lookup is not None and "::" not in name:
            found = self.lookup.get(name)
            hit = [found] if isinstance(found,int) else (found or [])
        else:
            hit = [i for i,n in enumerate(self.names) if n==name or self.x["files"][self.x["symbols"][i][1]]+"::"+n==name]
        if not hit: hit = [i for i,n in enumerate(self.names) if n.endswith("."+name)]
        if len(hit)!=1: raise ValueError("symbol not found" if not hit else "ambiguous: "+", ".join(sorted(self.names[i] for i in hit)[:20]))
        return hit[0]
    def row(self, i):
        s = self.x["symbols"][i]
        return [s[0],self.x["kinds"][s[2]],self.x["files"][s[1]]+(f":{s[3]}" if s[3] else "")]
    def closure(self, i, step):
        seen, queue = {i}, collections.deque([i])
        while queue:
            for j in sorted(step(queue.popleft())):
                if j not in seen: seen.add(j); queue.append(j)
        return sorted(seen-{i})
    def back(self, i): return [a for a,_ in self.x["callers"][i]]
    def fwd(self, i): return [b for b,_ in self.out[i]]

QUERIES = ("callers","callees","impact","depends","tests","file","find","brief","effects")

def query(index, what, name, limit, view=None):
    if what not in QUERIES: raise ValueError("unknown query")
    v = view if view is not None else View(index)
    if what=="find":
        needle = name.lower()
        ns = v.lower_names if v.lookup is not None else (n.lower() for n in v.names)
        rows = [v.row(i) for i,n in enumerate(ns) if needle in n]
    elif what=="file":
        ids = v.files.get(name, []) if v.lookup is not None else (i for i,s in enumerate(index["symbols"]) if index["files"][s[1]]==name)
        rows = [v.row(i) for i in ids]
        if not rows: raise ValueError("file not in the index")
    else:
        i = v.find(name)
        if what=="callers": rows = [v.row(a)+[KINDS[k]] for a,k in index["callers"][i]]
        elif what=="callees": rows = [v.row(b)+[KINDS[k]] for b,k in sorted(v.out[i])]
        elif what=="impact": rows = [v.row(a) for a in v.closure(i,v.back)]
        elif what=="depends": rows = [v.row(a) for a in v.closure(i,v.fwd)]
        elif what=="tests": rows = [v.row(a) for a in v.closure(i,v.back) if v.row(a)[1]=="test"]
        elif what=="effects": return {"symbol":v.names[i],**split_signature(index["symbols"][i][4])}
        else:
            s = index["symbols"][i]
            names = lambda ids: sorted(v.names[j] for j in ids)
            a, b, t = names(v.back(i)), names(v.fwd(i)), [j for j in v.closure(i,v.back) if v.row(j)[1]=="test"]
            return {"symbol":s[0],"at":v.row(i)[2],"kind":v.row(i)[1],"signature":s[4],"doc":s[5],**split_signature(s[4]),
                    "callers":a[:limit],"callees":b[:limit],"reaching_tests":len(t),"truncated":max(len(a),len(b))>limit}
    return {"query":what,"name":name,"total":len(rows),"truncated":len(rows)>limit,"rows":rows[:limit]}

def serve(index, source, sink):
    """Read one request per line; an invalid request never consumes the next one."""
    view = View(index, indexed=True)
    for line in source:
        if not line.strip(): continue
        request = None
        try:
            request = json.loads(line)
            if not isinstance(request, dict): raise ValueError("request must be an object")
            what, name = request.get("query"), request.get("name")
            limit = request.get("limit", 50)
            if not isinstance(what, str) or not isinstance(name, str): raise ValueError("query and name must be strings")
            if type(limit) is not int or not 1 <= limit <= 10000: raise ValueError("limit must be an integer from 1 to 10000")
            result = {"ok": True, "result": query(index, what, name, limit, view)}
        except (ValueError, TypeError, KeyError) as exc:
            result = {"ok": False, "error": str(exc)}
        if isinstance(request, dict) and "id" in request: result["id"] = request["id"]
        sink.write(canonical(result)+"\n")
        sink.flush()

def cli():
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root",default=".")
    p.add_argument("--out",default="build/code-index.json")
    sub = p.add_subparsers(dest="verb",required=True)
    b = sub.add_parser("build")
    b.add_argument("paths",nargs="*")
    b.add_argument("--include-std",action="store_true")
    b.add_argument("--fresh",action="store_true",help="ignore the previous index")
    b.add_argument("--heuristic",action="store_true",help="opt in to lexical incremental invalidation; may miss semantic edges after edits")
    b.add_argument("--timeout",type=int,default=600)
    b.add_argument("--batch-size",type=int,default=512)
    q = sub.add_parser("query")
    q.add_argument("what",choices=QUERIES)
    q.add_argument("name")
    q.add_argument("--limit",type=int,default=50)
    sub.add_parser("batch", help="query one loaded index with newline-delimited JSON")
    a = p.parse_args()
    root = pathlib.Path(a.root).resolve()
    out = (root/a.out).resolve()
    if not root.is_dir() or not out.is_relative_to(root) or out.suffix!=".json": p.error("output must be a JSON path inside the workspace")
    try:
        if a.verb=="build":
            if any(x.startswith("-") for x in a.paths) or not 1<=a.batch_size<=4096: p.error("invalid path or batch size")
            start = time.perf_counter()
            _, info = build(root,out,a.paths,a.include_std,a.timeout,a.batch_size,a.fresh,a.heuristic)
            print(canonical({**info,"elapsed_ms":round((time.perf_counter()-start)*1000)}))
        else:
            index = json.loads(out.read_text(encoding="utf-8"))
            if index.get("schema")!=SCHEMA: raise ValueError("unsupported index schema; rebuild")
            if a.verb == "batch": serve(index, sys.stdin, sys.stdout)
            else: print(canonical(query(index,a.what,a.name,max(1,a.limit))))
    except (RuntimeError,OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
        print(f"code-index: {exc}",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(cli())

#!/usr/bin/env python3
"""Compiler-authoritative dependency graph with deterministic JSON and local HTML."""
import argparse
import collections
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SCHEMA = 1

def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

def run(compiler, root, args, timeout, allow_partial=False):
    p = subprocess.run([compiler, "--json", *args], cwd=root, capture_output=True,
                       text=True, timeout=timeout, check=False)
    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Blood {args[0]} returned invalid JSON ({p.returncode}): {p.stderr[-1000:]}") from exc
    if p.returncode and not (allow_partial and p.returncode == 2 and isinstance(data, dict) and "items" in data):
        raise RuntimeError(f"Blood {args[0]} failed ({p.returncode}): {str(data)[:1000]}")
    return data

def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as f:
        tmp = Path(f.name)
        f.write(content)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def is_std(path):
    return path.replace("\\", "/").startswith("std/")

def identifiers(outline):
    # Name + compiler-reported source path makes cross-file names distinct.
    # Duplicate overloads with identical identities are explicitly reported below.
    nodes = {}
    name_ids = collections.defaultdict(set)
    duplicates = []
    for row in outline:
        name, file = row["name"], row["file"]
        key = file + "::" + name
        if key in nodes:
            duplicates.append(key)
            continue
        nodes[key] = {"id":key,"name":name,"file":file,"kind":row["kind"],
                      "signature":row.get("sig","")}
        if row.get("doc"):
            nodes[key]["doc"] = row["doc"]
        name_ids[name].add(key)
    return nodes, name_ids, sorted(set(duplicates))

def batches(names, limit):
    batch, size = [], 0
    for name in names:
        n = len(os.fsencode(name)) + 16
        if batch and (len(batch) >= limit or size+n > 100_000):
            yield batch
            batch, size = [], 0
        batch.append(name)
        size += n
    if batch:
        yield batch

def reports(data):
    if "items" in data:
        return data["items"], data.get("missing", [])
    if "target" in data:
        return [data], []
    raise RuntimeError("unexpected Blood callers response")

def build_graph(compiler, root, paths, include_std, timeout, batch_size):
    # The compiler constructs definition rows and resolves typed reverse uses.
    outline = run(compiler, root, ["map","--outline","--all",*paths], timeout)
    if not isinstance(outline, list):
        raise RuntimeError("compiler outline is not a list")
    if not include_std:
        outline = [x for x in outline if not is_std(x["file"])]
    nodes, name_ids, duplicates = identifiers(outline)
    scoped = set(nodes)
    ambiguous = sorted(n for n, ids in name_ids.items() if len(ids) != 1)
    targets = sorted(n for n, ids in name_ids.items() if len(ids) == 1 and not n.startswith("-"))
    edge_kinds = collections.defaultdict(set)
    missing = collections.defaultdict(set)
    coverage = {}
    for kind in ("all","calls"):
        seen = set()
        for batch in batches(targets,batch_size):
            data = run(compiler,root,["show","--callers","--kind",kind,*batch],timeout,True)
            rows, absent = reports(data)
            missing[kind].update(absent)
            for row in rows:
                target = row["target"]
                ids = name_ids.get(target, set())
                if len(ids) != 1:
                    missing[kind].add(target)
                    continue
                dst = next(iter(ids))
                seen.add(target)
                for src in row["callers"]:
                    name, file = src["name"],src["file"]
                    key = file+"::"+name
                    if key not in nodes:
                        nodes[key] = {"id":key,"name":name,"file":file,"kind":src["kind"],
                                      "external":True,"line":src.get("line")}
                    elif src.get("line") and not nodes[key].get("line"):
                        nodes[key]["line"] = src["line"]
                    edge_kinds[key,dst].add("reference" if kind=="all" else "call_or_candidate")
        missing[kind].update(set(targets)-seen)
        coverage[kind] = len(seen)
    edges = [{"from":src,"to":dst,"kind":"call_or_candidate" if "call_or_candidate" in kinds else "reference"}
             for (src,dst), kinds in sorted(edge_kinds.items())]
    # Each file edge has a count, computed from resolved symbol edges, not text matching.
    file_counts = collections.Counter((nodes[e["from"]]["file"],nodes[e["to"]]["file"]) for e in edges
                                      if nodes[e["from"]]["file"]!=nodes[e["to"]]["file"])
    files = [{"from":a,"to":b,"count":n} for (a,b),n in sorted(file_counts.items())]
    module_map = run(compiler,root,["map","--deps","--hotspots","--smells",*paths],timeout)
    # Flag non-target calls as unknown; the reverse API excludes self edges and
    # does not enumerate outgoing edges to targets outside the selected outline.
    notes = [
        "Direct references are compiler-resolved. Call edges include conservative possible dot-call targets.",
        "Caller API omits self edges; absence of an edge is not proof of no interaction.",
        "Outgoing edges to definitions outside the selected outline are not enumerated; module dependencies are compiler-reported separately.",
        "Dynamic dispatch, native intrinsics, FFI, reflection and runtime data flow are not a runtime trace."
    ]
    graph = {"schema_version":SCHEMA,"tool":"enhanced-blood-code-map","scope":{
        "paths":paths,"includes_std":include_std,"selected_definitions":len(scoped),
        "queried_targets":len(targets),"duplicate_identity":duplicates,"ambiguous_names":ambiguous,
        "missing_targets":{k:sorted(v) for k,v in sorted(missing.items())},
        "coverage":coverage,"target_queries_complete":bool(scoped) and not duplicates and not ambiguous and all(not v for v in missing.values()),
        "notes":notes},"nodes":[nodes[k] for k in sorted(nodes)],
        "edges":edges,"file_edges":files,"module_edges":module_map.get("deps",[]),
        "hotspots":module_map.get("hotspots",[]),"smells":module_map.get("smells",[])}
    return graph

def focused(graph, name, depth):
    matches = [n["id"] for n in graph["nodes"] if n["name"] == name or n["id"] == name]
    if not matches:
        raise ValueError("symbol not found in snapshot")
    if len(matches) != 1:
        raise ValueError("ambiguous name; use the full file::name ID")
    root = matches[0]
    adjacent = collections.defaultdict(set)
    for e in graph["edges"]:
        adjacent[e["from"]].add(e["to"])
        adjacent[e["to"]].add(e["from"])
    selected, frontier = {root}, {root}
    for _ in range(depth):
        frontier = {v for u in frontier for v in adjacent[u]} - selected
        selected.update(frontier)
    return {"schema_version":SCHEMA,"snapshot":True,"focus":root,"depth":depth,
            "scope":graph["scope"],
            "nodes":[n for n in graph["nodes"] if n["id"] in selected],
            "edges":[e for e in graph["edges"] if e["from"] in selected and e["to"] in selected]}

def cli():
    parser=argparse.ArgumentParser(description="Build a deterministic, compiler-resolved Blood code map.")
    parser.add_argument("paths",nargs="*",help="optional Blood paths; default all project definitions excluding std")
    parser.add_argument("--root",default=".",help="Blood workspace root (default current directory)")
    parser.add_argument("--out",default="build/code-map.json",help="JSON destination relative to root")
    parser.add_argument("--html",action="store_true",help="also write an offline interactive HTML view")
    parser.add_argument("--include-std",action="store_true",help="include standard library targets (potentially very large)")
    parser.add_argument("--batch-size",type=int,default=512)
    parser.add_argument("--timeout",type=int,default=120,help="per compiler batch timeout in seconds")
    parser.add_argument("--focus",help="query a symbol in the existing --out JSON snapshot without recompiling")
    parser.add_argument("--depth",type=int,default=1,help="focus neighborhood radius (0–5)")
    parser.add_argument("--strict",action="store_true",help="nonzero exit if any selected target could not be resolved")
    args=parser.parse_args()
    root=Path(args.root).resolve()
    if not root.is_dir() or not 1<=args.batch_size<=4096 or not 1<=args.timeout<=1800 or not 0<=args.depth<=5:
        parser.error("invalid workspace, batch size or timeout")
    if any(x.startswith("-") for x in args.paths):
        parser.error("scope paths cannot be flags")
    output=(root/args.out).resolve()
    if not output.is_relative_to(root) or output.suffix!=".json":
        parser.error("output must be a JSON path inside the workspace")
    if args.focus:
        try:
            graph=json.loads(output.read_text(encoding="utf-8"))
            if graph.get("schema_version") != SCHEMA:
                raise ValueError("unsupported snapshot schema")
            print(canonical(focused(graph,args.focus,args.depth)))
        except (OSError,ValueError,KeyError) as exc:
            print(f"code-map: {exc}",file=sys.stderr)
            return 1
        return 0
    start=time.perf_counter()
    compiler=os.environ.get("BLOOD_BIN","blood")
    try:
        graph=build_graph(compiler,root,args.paths,args.include_std,args.timeout,args.batch_size)
        atomic_write(output,canonical(graph)+"\n")
        if args.html:
            template=(Path(__file__).resolve().parent/"code_map.html").read_text(encoding="utf-8")
            # Prevent source docstrings from ending an HTML script element.
            safe=canonical(graph).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
            atomic_write(output.with_suffix(".html"),template.replace("GRAPH_DATA_PLACEHOLDER",safe,1))
    except (RuntimeError,OSError,subprocess.TimeoutExpired,ValueError) as exc:
        print(f"code-map: {exc}",file=sys.stderr)
        return 1
    summary={"file":str(output),"nodes":len(graph["nodes"]),"edges":len(graph["edges"]),
             "target_queries_complete":graph["scope"]["target_queries_complete"],
             "elapsed_ms":round((time.perf_counter()-start)*1000,1)}
    print(canonical(summary))
    return 2 if args.strict and not graph["scope"]["target_queries_complete"] else 0

if __name__=="__main__":
    sys.exit(cli())

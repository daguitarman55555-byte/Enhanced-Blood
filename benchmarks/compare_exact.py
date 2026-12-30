#!/usr/bin/env python3
"""Interleaved native exact-library benchmark comparison."""
import collections
import csv
import os
import pathlib
import statistics
import subprocess
import sys

baseline,patched,destination=sys.argv[1:]
out=pathlib.Path(destination)
out.mkdir(parents=True,exist_ok=True)
cpu=os.environ.get("BENCH_CPU")
if cpu is not None: os.sched_setaffinity(0,{int(cpu)})
data=collections.defaultdict(list)
raw=collections.defaultdict(list)
for i in range(6):
    kind=("baseline","patched","patched","baseline")[i%4]
    r=subprocess.run([baseline if kind=="baseline" else patched],capture_output=True,text=True,check=True,timeout=180)
    raw[kind].append(r.stdout)
    for label,n,ns,alloc,checksum in csv.reader(r.stdout.splitlines()):
        data[kind,label].append((int(ns)/int(n),int(alloc)/int(n),int(checksum)))
for kind,chunks in raw.items(): (out/f"exact-{kind}.csv").write_text("".join(chunks))
print("workload,baseline_ns,patched_ns,speedup,baseline_allocs,patched_allocs")
for kind,label in data:
    if kind!="baseline": continue
    a,b=data[kind,label],data["patched",label]
    assert {v[2] for v in a}=={v[2] for v in b}
    x,y=statistics.median(v[0] for v in a),statistics.median(v[0] for v in b)
    print(f"{label},{x:.2f},{y:.2f},{x/y:.3f},{statistics.median(v[1] for v in a):.2f},{statistics.median(v[1] for v in b):.2f}")

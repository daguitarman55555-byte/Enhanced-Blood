#!/usr/bin/env python3
"""Interleave two independently built programs and report median ns/operation."""
import collections
import csv
import os
import pathlib
import statistics
import subprocess
import sys

baseline, patched, destination = sys.argv[1:]
output = pathlib.Path(destination)
output.mkdir(parents=True, exist_ok=True)
cpu = os.environ.get("BENCH_CPU")
if cpu is not None:
    os.sched_setaffinity(0, {int(cpu)})
data = collections.defaultdict(list)
checksums = collections.defaultdict(set)
raw = {"baseline": [], "patched": []}
for i in range(10):
    name = ("baseline","patched","patched","baseline")[i%4]
    path = baseline if name == "baseline" else patched
    result = subprocess.run([path], capture_output=True, text=True, check=True, timeout=180)
    raw[name].append(result.stdout)
    for dense, k, exp, count, ns, checksum in csv.reader(result.stdout.splitlines()):
        key = dense,k,exp
        data[name,key].append(int(ns)/int(count))
        checksums[name,key].add(int(checksum))
for name, chunks in raw.items():
    (output/f"{name}.csv").write_text("".join(chunks))
print("dense,k,exponent,baseline_ns,patched_ns,speedup")
for name,key in data:
    if name != "baseline": continue
    assert checksums["baseline",key] == checksums["patched",key]
    a,p = statistics.median(data["baseline",key]), statistics.median(data["patched",key])
    print(",".join(key)+f",{a:.2f},{p:.2f},{a/p:.3f}")

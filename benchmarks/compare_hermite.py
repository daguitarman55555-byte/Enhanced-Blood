#!/usr/bin/env python3
"""Paired matched exact-integration CLI benchmarks; wall clock includes process launch."""
import argparse, json, statistics, subprocess, time
p=argparse.ArgumentParser()
p.add_argument("baseline")
p.add_argument("candidate")
p.add_argument("--runs",type=int,default=15)
a=p.parse_args()
if not 3<=a.runs<=100:p.error("runs 3..100")
cases=[
 "1/(x-1)^17",
 "1/(x^2+1)^9",
 "(x^3+x+1)/((x^2+x+1)*(x-2))^6",
 "1/(x^3-2*x+5)^6",
 "1/((x^2+1)*(x^2+2))^5",
 "(x+1)/(x^2+1)^5",
 "1/(1+x^2)",
]
rows=[]
for expr in cases:
    def run(exe):
        before=time.perf_counter_ns()
        p=subprocess.run([exe,"--json","symbolic-integrate",expr],text=True,capture_output=True,check=True,timeout=30)
        elapsed=time.perf_counter_ns()-before
        return elapsed,json.loads(p.stdout)
    _,old=run(a.baseline);_,new=run(a.candidate)
    assert old==new,(expr,old,new)
    if old["status"]!="EXACT":
        rows.append({"expression":expr,"status":old["status"],"measured":False});continue
    samples=[[],[]]
    for i in range(a.runs):
        for j in ([0,1] if i%2==0 else [1,0]):
            t,r=run([a.baseline,a.candidate][j])
            assert r==old,(expr,r,old)
            samples[j].append(t)
    med=[statistics.median(v) for v in samples]
    rows.append({"expression":expr,"status":"EXACT","measured":True,"baseline_ns":med[0],"candidate_ns":med[1],"speedup":med[0]/med[1],"raw_ns":samples})
assert any(r["measured"] for r in rows)
print(json.dumps({"runs_per_build":a.runs,"metric":"paired median CLI wall-clock ns","rows":rows},separators=(",",":")))

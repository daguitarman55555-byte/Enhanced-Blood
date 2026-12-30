#!/usr/bin/env python3
"""Paired CLI benchmark of two builds of the symbolic implementation.
Uses wall clock including process launch and JSON output; no compiler timing claim.
Both builds must support the same symbolic-diff command.
"""
import argparse, json, statistics, subprocess, time

p=argparse.ArgumentParser()
p.add_argument("baseline")
p.add_argument("candidate")
p.add_argument("--runs",type=int,default=15)
a=p.parse_args()
if not 3<=a.runs<=100:p.error("runs must be between 3 and 100")
cases=[(12,"1/(x^2+1)"),(16,"(x+1)/(x^2+1)"),(16,"1/(x^3+2)"),(7,"(x^3-3*x+1)/(x^3+x+2)")]
rows=[]
for order,expr in cases:
    def run(exe):
        start=time.perf_counter_ns()
        r=subprocess.run([exe,"--json","symbolic-diff",str(order),expr],capture_output=True,text=True,timeout=60,check=True)
        elapsed=time.perf_counter_ns()-start
        d=json.loads(r.stdout)
        assert d["status"]=="EXACT",d
        return elapsed,d
    _,old=run(a.baseline);_,new=run(a.candidate)
    assert old["numerator"]==new["numerator"] and old["denominator"]==new["denominator"]
    # Domain positions themselves are checked by the independent symbolic oracle.
    times=[[],[]]
    for i in range(a.runs):
        for j in ([0,1] if i%2==0 else [1,0]):
            ms,d=run([a.baseline,a.candidate][j])
            assert d["numerator"]==old["numerator"] and d["denominator"]==old["denominator"]
            times[j].append(ms)
    med=[statistics.median(t) for t in times]
    rows.append({"order":order,"expression":expr,"baseline_median_ns":med[0],"candidate_median_ns":med[1],"speedup":med[0]/med[1],"baseline_exclusions":len(old["excluded_polynomials"]),"candidate_exclusions":len(new["excluded_polynomials"]),"raw_ns":times})
print(json.dumps({"runs_per_build":a.runs,"measurement":"paired CLI end to end, median wall clock","rows":rows},indent=2))

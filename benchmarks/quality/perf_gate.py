"""Enforce a non-regression floor on the unchanged production API.
Candidates marked experimental remain visible; they are not silently promoted.
Paired same-host samples must show both a material median regression and a
consistent pairwise slowdown before failing. Never treat timing as correctness."""
import argparse
import json
import math
from pathlib import Path
import statistics

def regressions(report,baseline,candidate,tolerance=0.15):
    if report.get("all_outputs_exact") is not True:
        raise ValueError("correctness proof missing")
    cases=report.get("cases",[])
    expected={("row",n,0) for n in (4,8,16,64,256,4096)} | {("sort",n,m) for n in (256,16384) for m in range(4)}
    seen=set();rows=[]
    for case in cases:
        key=case["workload"],case["size"],case["mode"]
        if key in seen:raise ValueError("duplicate workload")
        seen.add(key)
        series=case["samples_ns"]
        a,b=series[baseline],series[candidate]
        if len(a)!=len(b) or len(a)!=report["samples"] or len(a)<7:
            raise ValueError("insufficient paired samples")
        if any(not isinstance(x,(int,float)) or not math.isfinite(x) or x<=0 for x in a+b):
            raise ValueError("invalid timing")
        ratio=statistics.median(b)/statistics.median(a)
        slow=sum(y>x*(1+tolerance) for x,y in zip(a,b))
        rows.append({"workload":key,"candidate_over_baseline":ratio,"slow_pairs":slow,
                     "pairs":len(a),"regression":ratio>1+tolerance and slow>=math.ceil(len(a)*0.8)})
    if seen!=expected:raise ValueError("missing or unexpected workload")
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path)
    p.add_argument("--baseline",default="blood-before")
    p.add_argument("--candidate",default="blood-released")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    rows=regressions(json.loads(a.report.read_text()),a.baseline,a.candidate)
    failed=[r for r in rows if r["regression"]]
    a.out.write_text(json.dumps({"schema":"blood-perf-gate/1","baseline":a.baseline,
        "candidate":a.candidate,"slowdown_tolerance":0.15,"pass":not failed,"cases":rows},indent=2)+"\n")
    if failed:raise SystemExit(f"FAIL: consistent production regression: {failed}")
    print("PASS: production API stayed within material regression floor across all 14 cases")
if __name__=="__main__":main()

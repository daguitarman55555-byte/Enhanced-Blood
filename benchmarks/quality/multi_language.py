"""Same fixtures and full-output oracle across Blood/C/C++/Rust/Zig/Julia/Python.
Native compile latency and end-to-end process time are separate. Standard-library
sorts are idiomatic baselines, not a universal language ranking."""
import argparse
import json
import os
from pathlib import Path
import shutil
import statistics
import sys
from native_scorecard import measured, oracle, validate

ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blood",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--allow-missing",action="store_true",help="local development only; CI requires all")
    p.add_argument("--samples",type=int,default=5)
    a=p.parse_args()
    if a.samples<3:p.error("at least three samples")
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    langs=ROOT/"languages"
    cmds={};builds={};missing=[]
    def build(label,tool,args):
        compiler=shutil.which(tool)
        if not compiler:missing.append(label);return
        exe=out/label
        cmd=[compiler,*[str(x).replace("@OUT@",str(exe)) for x in args]]
        ver,_=measured([compiler,"version" if tool=="zig" else "--version"])
        _,metric=measured(cmd,timeout=300)
        builds[label]={"version":ver.decode().splitlines()[0],"command":cmd,"artifact_bytes":exe.stat().st_size,**metric}
        cmds[label]=[str(exe)]
    build("c-gcc","gcc",["-std=c17","-O3","-march=native","-DADAPTIVE_RADIX",ROOT/"native.c","-o","@OUT@"])
    build("c-clang","clang",["-std=c17","-O3","-march=native","-DADAPTIVE_RADIX",ROOT/"native.c","-o","@OUT@"])
    build("cpp","g++",["-std=c++20","-O3","-march=native",langs/"native.cpp","-o","@OUT@"])
    build("rust","rustc",["-C","opt-level=3","-C","target-cpu=native",langs/"native.rs","-o","@OUT@"])
    build("zig","zig",["build-exe",langs/"native.zig","-O","ReleaseFast","-mcpu=native","-femit-bin=@OUT@"])
    for label,cmd in [("python",[sys.executable,str(langs/"native.py")]),("julia",["julia","--startup-file=no","-O3",str(langs/"native.jl")])]:
        if not shutil.which(cmd[0]):missing.append(label);continue
        ver,_=measured([cmd[0],"--version"])
        builds[label]={"version":ver.decode().strip(),"command":cmd}
        cmds[label]=cmd
    if a.blood:
        b=a.blood.resolve(strict=True);cmds["blood"]=[str(b)];builds["blood"]={"artifact_bytes":b.stat().st_size}
    else:missing.append("blood")
    if missing and not a.allow_missing:raise RuntimeError(f"missing required languages {missing}")
    want=oracle();samples={label:[] for label in cmds};resources={label:[] for label in cmds}
    for i in range(a.samples):
        for label in (list(cmds) if i%2==0 else list(reversed(cmds))):
            raw,metric=measured(cmds[label],timeout=300)
            samples[label].append(validate(raw,want));resources[label].append(metric)
    cases=[]
    for k in want:
        medians={label:statistics.median(r[k] for r in rows) for label,rows in samples.items()}
        cases.append({"workload":k[0],"size":k[1],"mode":k[2],"median_ns_per_call":medians,
                      "samples_ns":{label:[r[k] for r in rows] for label,rows in samples.items()},
                      "speedup_blood_over":{label:t/medians["blood"] for label,t in medians.items() if label!="blood"} if "blood" in medians else {}})
    report={"schema":"blood-multi-language/1","complete":not missing,"missing":missing,
            "all_outputs_exact":True,"values_per_execution":sum(map(len,want.values())),
            "toolchains":builds,"process_resources":resources,"cases":cases,
            "notes":["C: adaptive radix; C++/Rust/Zig/Julia/Python: standard-library sort. Compare actual implementations, not intrinsic language ceilings.",
                     "Same shapes, full results, nine kernel calls, pre-timed input setup; Python row slicing is part of the kernel, Julia JIT warmup excluded only from kernel timing.",
                     "RSS is maximum individual process, not aggregate; process latency includes startup and serialization. Blood build separately measured by native quality scorecard."]}
    (out/"multi-language.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"PASS: {len(cases)} cases, {report['values_per_execution']} values each, {len(cmds)} executable variants; missing={missing}")
if __name__=="__main__":main()

"""Require equivalent source-located runtime failures before calling LTO smaller."""
import argparse,json,subprocess
from pathlib import Path
from binary_size import sections
def diagnostic(exe):
    p=subprocess.run([str(exe.resolve(strict=True))],capture_output=True,timeout=30)
    output=p.stdout+p.stderr
    if p.returncode==0:raise AssertionError(f"{exe} did not fail")
    text=output.decode(errors="replace").replace(str(exe.resolve()),"<program>")
    return p.returncode,text
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--native",type=Path,required=True)
    p.add_argument("--faults",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    base=a.native/"blood-enhanced";baseline=diagnostic(a.faults/"off")
    if "main.blood" not in baseline[1] or not any(x in baseline[1].lower() for x in ("bounds","index")):
        raise AssertionError(f"baseline lacks source-located bounds diagnostic: {baseline}")
    required={x["name"] for x in sections(base) if x["name"] in (".blood_loc",".blood_blame")}
    if len(required)!=2:raise AssertionError("baseline missing Blood diagnostic metadata")
    rows=[]
    for mode in ("off","thin","full"):
        exe=base if mode=="off" else a.native/f"blood-{mode}-enhanced"
        fault=a.faults/mode
        ss=sections(exe);names={x["name"] for x in ss}
        result=diagnostic(fault)
        size=exe.stat().st_size
        rows.append(dict(mode=mode,bytes=size,bytes_saved=base.stat().st_size-size,
          diagnostic_sections_preserved=required.issubset(names),runtime_failure_equal=result==baseline,
          candidate_diagnostic=result[1],sections=ss,eligible=size<base.stat().st_size and required.issubset(names) and result==baseline))
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(dict(schema="blood-lto-size/1",cases=rows,note="Native full-output scorecard validates these same workload executables. One source-located runtime failure countercheck is not proof of complete debugger equivalence."),indent=2)+"\n")
    print("LTO size candidates:",[(r["mode"],r["bytes"],r["eligible"]) for r in rows])
if __name__=="__main__":main()

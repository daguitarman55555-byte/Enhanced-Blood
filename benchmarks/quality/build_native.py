"""Build and measure each compiler with a fresh Blood database.
Linux only; individual peak RSS, not aggregate memory across compiler workers."""
import argparse,json,os,pathlib,shutil,sys,tempfile
from native_scorecard import measured
ROOT=pathlib.Path(__file__).resolve().parents[2]

def source_metrics(path):
    raw=path.read_bytes()
    return {"bytes":len(raw),"lines":len(raw.splitlines())}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blood",default="blood")
    p.add_argument("--label",required=True,choices=("released","enhanced","before"))
    p.add_argument("--out",required=True,type=pathlib.Path)
    a=p.parse_args()
    dest=a.out.resolve();dest.mkdir(parents=True,exist_ok=True)
    db_source=ROOT/"benchmarks/quality/native.blood"
    c_source=ROOT/"benchmarks/quality/native.c"
    up=ROOT/"upstream";app=up/"apps/enhanced-probe-qualityprobe"
    app.mkdir() # refuses to overwrite an existing app
    records={}
    try:
        (app/"package.blood").write_text('Package { name: "enhanced-probe-qualityprobe", entry: "qualityprobe.main", deps: [Dep { name: "blas", caps: [] }], caps: [.Stdio], test_caps: [] }\n')
        with tempfile.TemporaryDirectory() as tmp:
            b=shutil.which(a.blood)
            if not b:raise RuntimeError("Blood compiler missing")
            b=str(pathlib.Path(b).resolve())
            version,_=measured([b,"--version"])
            original=db_source.read_text()
            variants=[("blood-"+a.label,original,"")]
            if a.label!="before":
                marker="    blas.row_sums_u32_exact(m,n,a,n,mut y)?"
                if original.count(marker)!=1:raise RuntimeError("benchmark wrapper changed")
                specialized=original.replace(marker,"    if n==4u64 { blas.row_sums_u32_exact_contiguous4(m,a,mut y)?; return };\n"+marker)
                variants.append(("blood-specialized-"+a.label,specialized,""))
                simd=original.replace(marker,"    if n>=16u64 { blas.row_sums_u32_exact_simd(m,n,a,n,mut y)?; return };\n"+marker).replace("                a.sort()","                std.slice.sort_u32_simd(mut a[..])")
                variants.append(("blood-simd-"+a.label,simd,"native"))
                sort_only=original.replace("                a.sort()","                std.slice.sort_u32_simd(mut a[..])")
                variants.append(("blood-sort-simd-"+a.label,sort_only,""))
                variants.append(("blood-host-"+a.label,original,"native"))
                if a.label=="enhanced":
                    variants.extend([("blood-thin-"+a.label,original,""),("blood-full-"+a.label,original,"")])
            for label,source,cpu in variants:
                env=os.environ.copy()
                env["BLOOD_CPU"]=cpu
                env.pop("BLOOD_NO_LTO",None)
                env["BLOOD_LTO"]="thin" if label.startswith("blood-thin-") else "full" if label.startswith("blood-full-") else "off"
                (app/"main.blood").write_text(source)
                exe=dest/label
                cmd=[b,"build","qualityprobe.main","--db",str(pathlib.Path(tmp)/("db-"+label)),"-o",str(exe)]
                _,metric=measured(cmd,timeout=900,cwd=up,env=env)
                records[label]={"command":cmd,"compiler_version":version.decode().strip(),"blood_cpu":cpu or "default","blood_lto":env["BLOOD_LTO"],**metric,
                                "source":source_metrics(app/"main.blood"),"binary_bytes":exe.stat().st_size}
    finally:
        shutil.rmtree(app)
    for compiler in ("gcc","clang"):
        c=shutil.which(compiler)
        if not c:raise RuntimeError(compiler+" missing")
        version,_=measured([c,"--version"])
        for adaptive in (False,True):
            label="c-"+compiler+("-adaptive" if adaptive else "")
            exe=dest/label
            cmd=[c,"-std=c17","-Wall","-Wextra","-Werror","-O3","-march=native"]
            if adaptive:cmd.append("-DADAPTIVE_RADIX")
            cmd.extend([str(c_source),"-o",str(exe)])
            _,metric=measured(cmd,timeout=300)
            records[label]={"command":cmd,"compiler_version":version.decode().splitlines()[0],**metric,
                            "source":source_metrics(c_source),"binary_bytes":exe.stat().st_size}
    report={"schema":"blood-quality-build/1","blood_obj_cache":os.environ.get("BLOOD_OBJ_CACHE"),
            "blood_jobs":os.environ.get("BLOOD_JOBS"),"records":records,
            "notes":["One observed build per compiler; fresh Blood DB but installed dependencies and OS caches may be warm.",
              "Source length is descriptive, not a language-quality ranking. Compiler driver and dependencies differ.",
              "Peak RSS from GNU time is the maximum single process, not aggregate memory; missing measurement is null."]}
    (dest/"build.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    # Include all executables and emit the native report as a separately readable artifact.
    import subprocess
    subprocess.run([sys.executable,str(ROOT/"benchmarks/quality/native_scorecard.py"),
                    *[arg for label in records for arg in ("--exe",label+"="+str(dest/label))],
                    "--report",str(dest/"runtime.json")],check=True)
if __name__=="__main__":main()


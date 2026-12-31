"""Measure real Blood startup and incremental builds; execute every resulting
binary against a separately computed expected answer. Linux, no external cache.
No stale binary can satisfy a build: the output file is removed before invoking Blood."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import tempfile
from native_scorecard import measured

ROOT=Path(__file__).resolve().parents[2]
PACKAGE='Package { name: "enhanced-probe-incremental", entry: "incrementalprobe.main", caps: [.Stdio], test_caps: [] }\n'

def write_fixture(app, count, revision, added_name='extra'):
    # Split into separate source files so edits exercise dependency invalidation.
    # The body edit changes the result; the signature edit changes one callee
    # and its caller; add/delete/revert exercise discovery as well as memoization.
    bias=11 if revision in ("body","signature","add","delete") else 3
    extra=revision=="add"
    two=revision in ("signature","add","delete")
    for i in range(count):
        arg="x:u64,y:u64" if i==0 and two else "x:u64"
        delta=bias if i==0 else i+3
        expr=f"x+{delta}u64"+("+y" if i==0 and two else "")
        path=app/f"helper_{i:03}.blood"
        source=f"namespace incrementalprobe\npriv fn helper{i}({arg}) -> u64 {{ {expr} }}\n"
        if not path.exists() or path.read_text()!=source:
            path.write_text(source)
    p=app/"extra.blood"
    if extra:p.write_text(f"namespace incrementalprobe\npriv fn {added_name}(x:u64) -> u64 {{ x+17u64 }}\n")
    elif p.exists():p.unlink()
    # A malformed input is not part of the fixture; all timed builds must succeed.
    terms=[f"helper{i}(1u64"+(",2u64" if i==0 and two else "")+")" for i in range(count)]
    if extra:terms.append(f"{added_name}(1u64)")
    source="namespace incrementalprobe\npub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {\n"
    source+="    let answer:u64="+(" + ".join(terms))+"\n    std.sys.Stdio.write_out(std.bytes.of_str(\"$answer\\n\"))?\n}\n"
    p=app/"main.blood"
    if not p.exists() or p.read_text()!=source:p.write_text(source)
    return sum(1+(bias if i==0 else i+3) for i in range(count))+(2 if two else 0)+(18 if extra else 0)

def run(blood, dest, count, trace=False, workspace=None, mounted_store=None, added_name='extra'):
    dest.mkdir(parents=True,exist_ok=True)
    up=workspace if workspace is not None else ROOT/"upstream"
    if workspace is not None:
        (up/"workspace.blood").write_text('Workspace { members: ["probe"] }\n')
        app=up/"probe"
    else:
        app=up/"apps/enhanced-probe-incremental"
    app.mkdir()  # do not overwrite a user's project
    records={}
    try:
        (app/"package.blood").write_text(PACKAGE)
        with tempfile.TemporaryDirectory(prefix="blood-incremental-") as name:
            tmp=Path(name)
            for cache in ("disabled","enabled"):
                env=os.environ.copy()
                if mounted_store is not None:env["BLOOD_STD_STORE"]=str(mounted_store)
                env["BLOOD_OBJ_CACHE"]="0" if cache=="disabled" else str(tmp/"objects")
                env["BLOOD_CACHE_DIR"]=str(tmp/("cache-"+cache))
                db=tmp/("db-"+cache)
                exe=tmp/("probe-"+cache)
                startup=[]
                for _ in range(7):
                    version,metric=measured([blood,"--version"],cwd=up,env=env)
                    startup.append(metric)
                rows=[]
                stale_name_rejected=False
                for revision in ("initial","initial","initial","body","signature","add","delete","initial"):
                    want=write_fixture(app,count,revision,added_name)
                    exe.unlink(missing_ok=True)
                    cmd=[blood,"build","incrementalprobe.main","--db",str(db),"-o",str(exe)]
                    trace_path=None
                    if trace:
                        trace_dir=dest/"traces";trace_dir.mkdir(exist_ok=True)
                        trace_path=trace_dir/f"{cache}-{len(rows)}-{revision}.json"
                        cmd.extend(["--self-profile-trace",str(trace_path)])
                    _,metric=measured(cmd,timeout=900,cwd=up,env=env)
                    if trace_path:
                        if not trace_path.is_file():raise RuntimeError("compiler trace missing")
                        metric["trace_file"]=str(trace_path.relative_to(dest))
                    got,_=measured([str(exe)],cwd=up,env=env)
                    if got.decode().strip()!=str(want):
                        raise ValueError(f"{cache}/{revision}: expected {want}, got {got!r}")
                    rows.append({"revision":revision,"expected":want,"binary_bytes":exe.stat().st_size,
                                 "binary_sha256":hashlib.sha256(exe.read_bytes()).hexdigest(),**metric})
                    if revision=="add":
                        # Delete a referenced declaration without editing the caller.
                        # A stale cache must not build the previous correct program.
                        (app/"extra.blood").unlink()
                        exe.unlink()
                        try:
                            measured([blood,"build","incrementalprobe.main","--db",str(db),"-o",str(exe)],
                                     timeout=900,cwd=up,env=env)
                        except RuntimeError as e:
                            if added_name not in str(e).lower() or exe.exists():raise
                            stale_name_rejected=True
                        else:raise AssertionError("deleted reference compiled successfully")
                # A declaration duplicate must never reuse the prior successful executable.
                duplicate=app/"duplicate.blood"
                duplicate.write_text("namespace incrementalprobe\npriv fn helper0(x:u64) -> u64 { x+999u64 }\n")
                exe.unlink(missing_ok=True)
                try:
                    measured([blood,"build","incrementalprobe.main","--db",str(db),"-o",str(exe)],
                             timeout=900,cwd=up,env=env)
                except RuntimeError as e:
                    if "helper0" not in str(e).lower() or exe.exists():raise
                else:raise AssertionError("duplicate declaration compiled successfully")
                finally:duplicate.unlink()
                # Check recovery from the rejected edit using the same persistent DB.
                expected=write_fixture(app,count,"initial",added_name)
                _,recovery=measured([blood,"build","incrementalprobe.main","--db",str(db),"-o",str(exe)],timeout=900,cwd=up,env=env)
                value,_=measured([str(exe)],cwd=up,env=env)
                if value.decode().strip()!=str(expected):raise AssertionError("invalid recovery after duplicate")
                records[cache]={"duplicate_rejected":True,"duplicate_recovery":recovery,"version":version.decode().strip(),"startup":startup,
                    "startup_median_ns":statistics.median(x["wall_ns"] for x in startup),
                    "builds":rows,"deleted_reference_rejected":stale_name_rejected,"warm_no_change_median_ns":statistics.median(x["wall_ns"] for x in rows[1:3])}
                print(cache,[(x["revision"],round(x["wall_ns"]/1e6,2)) for x in rows],flush=True)
    finally:
        shutil.rmtree(app)
    report={"schema":"blood-incremental/1","helper_files":count,"all_outputs_exact":True,
            "profiles":records,"trace_instrumented":trace,"added_declaration":added_name,"workspace":"standalone-mounted" if mounted_store else "upstream-source","notes":["Isolated persistent DB and cache root per profile; OS file cache is not flushed.",
                  "Cache-enabled profile does not establish universal compiler startup parity with C.",
                  "Every output executable is rebuilt or restored by Blood itself; no wrapper result cache."]}
    (dest/"incremental.json").write_text(json.dumps(report,indent=2)+"\n")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blood",default="blood");p.add_argument("--out",type=Path,required=True)
    p.add_argument("--helpers",type=int,default=16)
    p.add_argument("--trace",action="store_true",help="request compiler phase traces; timings include profiling overhead")
    p.add_argument("--mounted-store",type=Path,help="independently built patched standard store; benchmark a separate small workspace")
    p.add_argument("--fresh-name",action="store_true",help="diagnose collision-sensitive fallback using a unique added declaration; does not replace baseline")
    a=p.parse_args()
    name="incremental_quality_added_4131" if a.fresh_name else "extra"
    if not 1<=a.helpers<=64:p.error("helpers must be 1..64")
    b=shutil.which(a.blood)
    if not b:p.error("Blood compiler missing")
    if a.mounted_store:
        store=a.mounted_store.resolve(strict=True)
        if not (store/"sysroot.k2").is_file():p.error("mounted store has no sysroot.k2")
        with tempfile.TemporaryDirectory(prefix="blood-quality-project-") as tmp:
            run(str(Path(b).resolve()),a.out.resolve(),a.helpers,a.trace,Path(tmp),store,name)
    else:
        run(str(Path(b).resolve()),a.out.resolve(),a.helpers,a.trace,added_name=name)
if __name__=="__main__":main()

"""Full-output verified native quality scorecard (Linux).
Kernel samples, elapsed process time, peak individual process RSS, artifact size.
Every case is reported separately; no cherry-picked geometric mean."""
import argparse,json,os,pathlib,platform,shutil,signal,statistics,subprocess,tempfile,time

def measured(cmd, timeout=300, cwd=None, env=None):
    # One direct wait4 per child; one subprocess tree per measurement. RSS is
    # maximum individual process RSS, not the sum of concurrent processes.
    with tempfile.TemporaryDirectory() as d,tempfile.TemporaryFile() as stdout,tempfile.TemporaryFile() as stderr:
        # Direct wait4 can inherit the Python parent's high-water RSS at fork.
        # A fresh native GNU time launcher avoids that large artificial floor.
        timer=shutil.which("time")
        rss_path=pathlib.Path(d)/"rss"
        launch=[timer,"-f","%M","-o",str(rss_path),"--",*cmd] if timer else cmd
        t=time.perf_counter_ns()
        p=subprocess.Popen(launch,stdout=stdout,stderr=stderr,cwd=cwd,env=env,start_new_session=True)
        deadline=time.monotonic()+timeout
        while True:
            pid,status,usage=os.wait4(p.pid,os.WNOHANG)
            if pid:break
            if time.monotonic()>=deadline:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                _,status,usage=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
                raise TimeoutError(str(cmd))
            time.sleep(.001)
        elapsed=time.perf_counter_ns()-t
        p.returncode=os.waitstatus_to_exitcode(status)
        stdout.seek(0);stderr.seek(0)
        raw=stdout.read();err=stderr.read()
        if p.returncode:raise RuntimeError(f"{cmd}: {p.returncode}: stdout={raw[-4000:]!r}; stderr={err[-4000:]!r}")
        rss=int(rss_path.read_text().strip()) if timer else None
        return raw,{"wall_ns":elapsed,"peak_rss_kib":rss,"rss_method":"GNU time native launcher" if timer else "unavailable"}

def value(i,n,mode):
    if mode==1:return i%16
    if mode==2:return i
    if mode==3:return n-i
    return ((i*2654435761)^((i+17)*2246822519))&0xffffffff

def oracle():
    expected={}
    a=[value(i,65536,0) for i in range(65536)];a[0]^=8
    for n in (4,8,16,64,256,4096):
        expected["row",n,0]=[sum(a[i:i+n]) for i in range(0,len(a),n)]
    for n in (256,16384):
        for mode in range(4):expected["sort",n,mode]=sorted(value(i,n,mode) for i in range(n))
    return expected

def validate(raw, expected):
    results={}
    for line in raw.decode("ascii").splitlines():
        op,n,mode,t,*values=line.split(",")
        key=op,int(n),int(mode)
        if key not in expected or key in results:raise ValueError(f"unexpected or repeated {key}")
        if list(map(int,values))!=expected[key]:raise ValueError(f"non-equivalent full output {key}")
        if int(t)<=0:raise ValueError(f"invalid timing {key}")
        results[key]=int(t)/9
    if results.keys()!=expected.keys():raise ValueError("incomplete result")
    return results

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--exe",action="append",required=True,help="LABEL=absolute executable path")
    p.add_argument("--samples",type=int,default=7)
    p.add_argument("--report",type=pathlib.Path,required=True)
    p.add_argument("--require-no-regression",action="store_true",help="after report, fail if a candidate is over 5% slower than blood-before on any case")
    p.add_argument("--require-parity",action="store_true",help="after writing the report, fail if any Blood case is below 1x best C")
    a=p.parse_args()
    if not 3<=a.samples<=31:p.error("samples 3..31")
    bins={}
    for e in a.exe:
        label,sep,exe=e.partition("=")
        if not sep or not label or label in bins:p.error("unique LABEL=exe required")
        bins[label]=str(pathlib.Path(exe).resolve(strict=True))
    expected=oracle();timings={k:[] for k in bins};resources={k:[] for k in bins}
    for r in range(a.samples):
        for label in (list(bins) if r%2==0 else list(reversed(bins))):
            raw,stats=measured([bins[label]])
            timings[label].append(validate(raw,expected));resources[label].append(stats)
    cases=[]
    for key in expected:
        rates={k:statistics.median(x[key] for x in samples) for k,samples in timings.items()}
        c=[v for k,v in rates.items() if k.startswith("c-")]
        ratios={k:min(c)/v for k,v in rates.items() if not k.startswith("c-")} if c else {}
        cases.append({"workload":key[0],"size":key[1],"mode":key[2],"values_checked_each_run":len(expected[key]),
                      "median_ns_per_call":rates,"speed_vs_best_c":ratios,
                      "at_least_c_parity":{k:v>=1.0 for k,v in ratios.items()},
                      "speed_vs_blood_before":{k:rates["blood-before"]/v for k,v in rates.items() if k.startswith("blood-") and k!="blood-before"} if "blood-before" in rates else {},
                      "samples_ns":{k:[x[key] for x in samples] for k,samples in timings.items()}})
    report={"schema":"blood-quality-native/1","platform":platform.platform(),"cpu":platform.processor(),
       "samples":a.samples,"all_outputs_exact":True,
       "resources":{k:{"artifact_bytes":pathlib.Path(bins[k]).stat().st_size,
                        "median_wall_ns":statistics.median(x["wall_ns"] for x in v),
                        "median_peak_rss_kib":statistics.median(x["peak_rss_kib"] for x in v) if all(x["peak_rss_kib"] is not None for x in v) else None,
                        "samples":v} for k,v in resources.items()},
       "cases":cases,"notes":["C comparator uses equivalent checked shape and exact reduction proof, optimized simple and adaptive radix sort; not every possible C algorithm.",
       "Process wall time includes full output serialization; kernel timing excludes input preparation.",
       "RSS via a fresh GNU time launcher is maximum individual process RSS, not aggregate process tree memory. If GNU time is absent RSS is unavailable. Wall time includes launcher overhead. Linux only."] }
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(report,indent=2)+"\n")
    for c in cases:print(c["workload"],c["size"],c["mode"],c["median_ns_per_call"],c["speed_vs_best_c"])
    print(f"PASS: {len(cases)} cases, {sum(map(len,expected.values()))} output integers per execution; report {a.report}")
    if a.require_no_regression and ("blood-before" not in bins or not any(k.startswith("blood-") and k!="blood-before" for k in bins) or
            any(any(v<1/1.05 for v in c["speed_vs_blood_before"].values()) for c in cases)):
        raise SystemExit("FAIL: per-case candidate regression greater than 5%, or baseline missing; report retained")
    if a.require_parity and (not any(k.startswith("c-") for k in bins) or not any(k.startswith("blood-") for k in bins) or
            any(not all(c["at_least_c_parity"].values()) for c in cases)):
        raise SystemExit("FAIL: one or more workloads below C parity, or comparator missing; report retained")
if __name__=="__main__":main()


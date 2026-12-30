#!/usr/bin/env python3
"""Check, test and optionally run one Blood source file under fixed limits, with one JSON report.

  ai_exec.py FILE.blood [--tests HIDDEN.blood] [--run] [-- ARGS...]

The sources are copied to a new private directory with their own store. Limits: wall time, CPU time,
address space of the produced program, output bytes and file size. Where Linux user namespaces are
available the program has no network. Same input, compiler and limits give the same report except
for `elapsed_ms`. This contains runaway programs; it is not a boundary against hostile code.
"""
import argparse, json, os, pathlib, re, resource, shutil, signal, subprocess, sys, tempfile, time

HEAD = re.compile(r"^\[(?P<stage>[\w-]+)\] (?:rejected )?(?P<code>\w+): (?P<message>.*?)(?: \((?P<symbol>[\w.]+)\))? at (?P<file>[^ :]+):(?P<line>\d+):(?P<col>\d+)")
# Short, general repairs. The compiler's own hint, when present, comes first and is more specific.
REPAIRS = {
    "type_mismatch":"Convert or change the expression so both sides have the expected type; Blood has no implicit casts and no operator overloading.",
    "cannot_mutate_immutable_borrow":"Declare the parameter `mut p: T` and pass `mut p` at each call, or work on an owned `p.clone()`.",
    "unhandled_failure":"Propagate with `?` and add the type to `fails { .. }`, or handle it with `catch` or `??`.",
    "unbound_name":"Spell the qualified name; there are no imports. Write `.Some(x)` or `Option.Some(x)`, not bare `Some(x)`.",
    "dot_call":"The receiver has no such method, or a leading-dot variant has no expected type; annotate the type or use the full name.",
    "syntax_error":"Fix the form at the caret; Blood has no `let mut`, no `|x|` in new code, and no `[:]`.",
    "non_exhaustive_match":"Add the missing cases or a `_` arm.",
}

def diagnostics(texts):
    """One row per problem: from the text lines of the released compiler, or the objects of the patched one."""
    rows = []
    for t in texts:
        if isinstance(t,dict):
            row = {{"col":"column","fix":"hint"}.get(k,k):v for k,v in t.items()}
            if t.get("code") in REPAIRS: row["repair"] = REPAIRS[t["code"]]
            rows.append(row)
            continue
        m = HEAD.match(t)
        row = {k:m[k] for k in ("stage","code","symbol","file")}|{"line":int(m["line"]),"column":int(m["col"]),"message":m["message"]} if m else {"message":t.split("\n",1)[0]}
        hint = re.search(r"^  hint: (.*)",t,re.M|re.S)
        if hint: row["hint"] = hint[1].strip()
        if m and m["code"] in REPAIRS: row["repair"] = REPAIRS[m["code"]]
        rows.append(row)
    return rows

def limited(cmd, cwd, env, wall, memory, output, netless):
    """Returns (status, exit code or signal name, stdout, stderr)."""
    def pre():
        os.setsid()
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        resource.setrlimit(resource.RLIMIT_CPU,(wall+1,wall+2))
        resource.setrlimit(resource.RLIMIT_FSIZE,(output,output))
        if memory: resource.setrlimit(resource.RLIMIT_AS,(memory,memory))
    if netless: cmd = ["unshare","-rn","--",*cmd]
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        p = subprocess.Popen(cmd,cwd=cwd,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,preexec_fn=pre)
        try: code = p.wait(wall); status = "ok" if code==0 else "failed"
        except subprocess.TimeoutExpired: status, code = "timeout", None
        try: os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError: pass
        p.wait()
        out.seek(0); err.seek(0)
        o, e = out.read(output+1), err.read(output+1)
    # A runtime trap or signal reaches us as -N, or as 128+N through unshare.
    n = -code if code is not None and code<0 else code-128 if code and code>128 else 0
    if n in (signal.SIGXCPU,signal.SIGKILL): status = "timeout"
    elif n==signal.SIGXFSZ or len(o)>=output: status = "output_limit"
    return status, signal.Signals(n).name if n in set(signal.Signals) else code, o.decode(errors="replace"), e.decode(errors="replace")

def execute(source, tests=None, run=False, args=(), wall=30, memory=2<<30, output=1<<20):
    compiler = os.environ.get("BLOOD_BIN") or shutil.which("blood")
    if not compiler: return {"status":"unavailable","message":"blood is not on PATH"}
    text = source.read_text(encoding="utf-8")
    ns = re.search(r"^namespace ([\w.]+)",text,re.M)
    if not ns: return {"status":"invalid","message":"the file has no namespace"}
    netless = shutil.which("unshare") is not None and subprocess.run(["unshare","-rn","true"],capture_output=True).returncode==0
    start = time.perf_counter()
    report = {"schema":"blood-exec/1","status":"passed","namespace":ns[1],"network":"none" if netless else "host","limits":{"wall_s":wall,"memory_bytes":memory,"output_bytes":output}}
    with tempfile.TemporaryDirectory(prefix="blood-exec-") as tmp:
        d = pathlib.Path(tmp)
        (d/"main.blood").write_text(text,encoding="utf-8")
        entry = f'    entry: "{ns[1]}.main"\n' if re.search(r"^(pub )?fn main\(",text,re.M) else ""
        (d/"package.blood").write_text(f'Package {{\n    name: "{ns[1].split(".")[0]}"\n    version: "0.0.0"\n{entry}}}\n')
        if tests: (d/"hidden_tests.blood").write_text(tests.read_text(encoding="utf-8"))
        env = {"PATH":os.environ["PATH"],"HOME":os.environ.get("HOME",tmp),"LANG":"C.UTF-8","TZ":"UTC","TMPDIR":tmp,"BLOOD_JOBS":"2"}
        for k in ("BLOOD_STD_STORE","LD_LIBRARY_PATH","BLOOD_CC"):
            if k in os.environ: env[k] = os.environ[k]
        tool = [compiler,"--json","--db",str(d/".db")]
        def compiler_json(*verb):
            st, code, o, e = limited([*tool,*verb],d,env,wall,0,1<<28,False)
            try: return st, json.loads(o)
            except ValueError: return st if st=="timeout" else "failed", {"diagnostics":[e.strip()[-2000:] or f"exit {code}"]}
        st, data = compiler_json("check")
        if st!="ok" or not data.get("ok"):
            report.update(status="timeout" if st=="timeout" else "rejected",diagnostics=diagnostics(data.get("diagnostics",[])))
        else:
            st, data = compiler_json("test")
            report["tests"] = {k:data[k] for k in ("picked","executed","passed","failed","refused") if k in data}
            seen = [(c.get("name"),c.get("observation") or {},c.get("refusal")) for c in data.get("choices",[])]
            told = {p.get("test") for p in data.get("problems",[])}
            bad = [{"test":n,"stop":o.get("stop"),"detail":str(refused or o.get("detail") or "")[:1000]} for n,o,refused in seen if (refused or o.get("stop") not in ("Passed","Complete")) and n not in told]
            # The patched compiler explains each failure once in `problems`, with its place and values.
            bad += [{"stop":"Failed",**{k:v for k,v in p.items() if k!="message"},"detail":str(p.get("message") or p.get("code"))[:1000]} for p in data.get("problems",[])]
            seen += [(p.get("test"),{},None) for p in data.get("problems",[])]
            bad += [{"test":r.get("name"),"stop":"Refused","detail":str(r.get("why"))[:1000]} for r in data.get("refusals",[])]
            if not seen and [r.get("why") for r in data.get("refusals",[])]==["no matching tests"]: st = "ok"
            elif st!="ok": report["failures"] = bad or diagnostics(data.get("diagnostics",[]))
            if st=="timeout": report["status"] = "timeout"
            elif st!="ok": report["status"] = "tests_failed"
            if run and entry and report["status"]=="passed":
                st, data = compiler_json("build",f"{ns[1]}.main","-o",str(d/"program"))
                if st!="ok": report.update(status="build_failed",diagnostics=diagnostics(data.get("diagnostics",[])))
                else:
                    st, code, o, e = limited([str(d/"program"),*args],d,env,wall,memory,output,netless)
                    report.update(status="passed" if st=="ok" else "run_"+st,run={"exit":code,"stdout":o,"stderr":e.replace(tmp,".")[-4000:]})
    report["elapsed_ms"] = round((time.perf_counter()-start)*1000)
    return report

def cli():
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source",type=pathlib.Path)
    p.add_argument("--tests",type=pathlib.Path)
    p.add_argument("--run",action="store_true")
    p.add_argument("--wall",type=int,default=30)
    p.add_argument("--memory-mb",type=int,default=2048)
    p.add_argument("--output-kb",type=int,default=1024)
    p.add_argument("args",nargs="*")
    a = p.parse_args()
    if not a.source.is_file() or a.tests and not a.tests.is_file(): p.error("source or test file not found")
    if not (1<=a.wall<=600 and 64<=a.memory_mb<=65536 and 1<=a.output_kb<=65536): p.error("limit out of range")
    r = execute(a.source,a.tests,a.run,a.args,a.wall,a.memory_mb<<20,a.output_kb<<10)
    print(json.dumps(r,sort_keys=True,separators=(",",":")))
    return 0 if r["status"]=="passed" else 1

if __name__=="__main__":
    sys.exit(cli())

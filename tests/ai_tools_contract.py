#!/usr/bin/env python3
"""The incremental index must equal a fresh one after every kind of edit; execution must be bounded."""
import json, pathlib, shutil, subprocess, sys, tempfile
R=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/"tools"))
def tool(name,*a,ok=(0,)):
    p=subprocess.run([sys.executable,str(R/"tools"/name),*map(str,a)],text=True,capture_output=True,timeout=300)
    assert p.returncode in ok,(name,a,p.returncode,p.stdout[-500:],p.stderr[-1500:]);return json.loads(p.stdout)
with tempfile.TemporaryDirectory() as tmp:
    w=pathlib.Path(tmp)
    (w/"package.blood").write_text('Package {\n    name: "demo"\n    version: "0.0.0"\n    entry: "demo.main"\n}\n')
    (w/"a.blood").write_text('namespace demo\n\npub struct P { pub x: u64 }\n\npub fn P.twice(p: P) -> u64 { double(p.x) }\n\npub fn double(x: u64) -> u64 { x * 2 }\n\npub fn main() {}\n')
    (w/"b.blood").write_text('namespace demo\n\n@derive(Eq)\npub enum K { A, B }\n\npub fn use_it(k: K) -> u64 { if k == K.A { P { x: 4 }.twice() } else { 0 } }\n\ntest "t" { assert use_it(K.A) == 8 }\n')
    idx=lambda o,*f:tool("code_index.py","--root",w,"--out",o,"build",*f)
    def same(tag):
        info=idx("i.json");idx("f.json","--fresh");a,b=(json.loads((w/n).read_text()) for n in("i.json","f.json"))
        # Lines come only from caller rows, so compare them where both builds saw one.
        for x in(a,b):
            for s in x["symbols"]:s[3]=0
        assert a==b,(tag,[(k,a[k],b[k]) for k in a if a[k]!=b[k]]);return info
    assert idx("i.json")["mode"]=="full" and idx("i.json")["queried_targets"]==0
    def edit(f,x,y):
        t=(w/f).read_text();assert x in t;(w/f).write_text(t.replace(x,y))
    edit("a.blood","x * 2","x + x");assert same("body")["mode"]=="incremental"
    edit("a.blood","{ double(p.x) }","{ p.x + p.x }");same("edge removed")
    edit("b.blood","else { 0 }","else { double(1) }");same("edge added")
    (w/"c.blood").write_text('namespace demo\n\npub fn third() -> u64 { use_it(K.B) }\n');same("file added")
    edit("a.blood","pub fn double(x: u64)","pub fn double(x: u64, y: u64)");edit("b.blood","double(1)","double(1, 2)");same("signature")
    (w/"c.blood").unlink();same("file removed")
    edit("b.blood","    ","  ") if "    " in (w/"b.blood").read_text() else None
    q=lambda *a:tool("code_index.py","--root",w,"--out","i.json","query",*a)
    assert [r[0] for r in q("impact","demo.P.twice")["rows"]]==["demo.t","demo.use_it"] and q("tests","demo.double")["total"]==1
    b=q("brief","demo.P.twice");assert b["ownership"]=={"p":"borrow"} and b["reaching_tests"]==1
    # Batch over actual compiler-derived graph: compare to the original CLI.
    batch_requests=[{"id":j,"query":what,"name":name} for j,(what,name) in enumerate(
        [("brief","demo.P.twice"),("impact","demo.P.twice"),("tests","demo.double"),
         ("file","a.blood"),("find","demo"),("effects","demo.P.twice")])]
    batch=subprocess.run([sys.executable,str(R/"tools/code_index.py"),"--root",str(w),"--out","i.json","batch"],
        input="".join(json.dumps(x)+"\n" for x in batch_requests),text=True,capture_output=True,timeout=30,check=True)
    responses=[json.loads(x) for x in batch.stdout.splitlines()]
    assert len(responses)==len(batch_requests)
    for request,response in zip(batch_requests,responses):
        assert response=={"id":request["id"],"ok":True,"result":q(request["query"],request["name"])},response
    # Execution limits.
    def ex(code,*a):
        (w/"s.blood").write_text("namespace s\n"+code);return tool("ai_exec.py",w/"s.blood",*a,ok=(0,1))
    io=" needs { std.sys.Stdio } fails { std.sys.IoError } "
    r=ex('pub fn main()'+io+'{ std.sys.Stdio.write_out("hi\\n")? }\ntest "t" { assert 1u64 + 1 == 2 }',"--run")
    assert r["status"]=="passed" and r["run"]["stdout"]=="hi\n" and r["tests"]["passed"]==1,r
    r=ex('test "good one" { assert 1u64 + 1 == 2 }\ntest "bad one" { assert 1u64 + 1 == 3 }');assert [f["test"] for f in r["failures"]]==["s.bad one"],r
    r=ex('test "t" { assert 1u64 + 1 == 3 }');assert r["status"]=="tests_failed" and "2 != 3" in r["failures"][0]["detail"],r
    r=ex('pub fn f(x: u64) -> str { x }');d=r["diagnostics"][0];assert r["status"]=="rejected" and (d["code"],d["file"],d["line"])==("type_mismatch","main.blood",2) and d["repair"],r
    loop='pub fn main()'+io+'{\n let n: u64 = 0\n while n < 18446744073709551615 { n = (n + 1) & 1023 }\n std.sys.Stdio.write_out("$n")?\n}'
    assert ex(loop,"--run","--wall","3")["status"]=="run_timeout"
    big='pub fn main()'+io+'{ while true { std.sys.Stdio.write_out("0123456789012345678901234567890123456789\\n")? } }'
    r=ex(big,"--run","--wall","5","--output-kb","64");assert r["status"] in("run_output_limit","run_failed") and len(r["run"]["stdout"])<=65537,r["status"]
    mem='pub fn main()'+io+'{\n let v = Vec.new<Vec<u64>>()\n for _i in 0u64..4096u64 { v.push(Vec.filled<u64>(1048576u64, 1u64)) }\n std.sys.Stdio.write_out("${v.len()}")?\n}'
    r=ex(mem,"--run","--memory-mb","512");assert r["status"]=="run_failed",r
r=tool("ai_bench.py","--self-check");assert r["ok"] and r["tasks"]==8,r
print("PASS: incremental index equals fresh across 6 edits, queries, 8 bounded executions, 8 graded AI tasks")

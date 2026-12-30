#!/usr/bin/env python3
"""Failure-report benchmark: one planted bug per case, run on every engine that applies.

usage: bench.py BLOOD_BINARY OUT.json [-k TEXT] [--split tune|held] [--table] [--jobs N]

A case file holds `key: value` lines, then `=== FILE` sections. `//!BUG` marks the faulty line,
`//!FAIL` the line where the failure shows, `//!RAISE` where a propagated error starts. The markers
are removed before Blood sees the source, so no report can contain them.
"""
import concurrent.futures, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
CONFIGS = {"auto": [], "vm": ["--engine", "vm"], "native": ["--engine", "native"], "release": ["--release"]}
CRASHY_C = """#include <stdint.h>
uint64_t crashy_read(uint64_t i) {
    static const uint64_t one = 2;
    const uint64_t *slots[4] = { &one, &one, &one, &one };
    if (i > 3) { slots[0] = 0; return *(const volatile uint64_t *)slots[0]; }
    return *slots[i];
}
uint64_t crashy_ratio(uint64_t a, uint64_t b) { volatile uint64_t d = b; return a / d; }
"""

def load(path):
    head, files, marks, cur = {}, {}, {"BUG": [], "FAIL": [], "RAISE": []}, None
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if line.startswith("=== "):
            cur = line[4:].strip(); files[cur] = []; continue
        if cur is None:
            k, _, v = line.partition(":"); head[k.strip()] = v.strip(); continue
        for m in re.findall(r"//!(BUG|FAIL|RAISE)", line):
            marks[m].append((cur, len(files[cur]) + 1))
        files[cur].append(re.sub(r"\s*//!(BUG|FAIL|RAISE)", "", line))
    head["id"] = os.path.basename(path)[:-5]
    return head, files, marks

def shown(text, places):
    return any(re.search(r"(?<![\w/])" + re.escape(f) + r":" + str(n) + r"(?!\d)", text) for f, n in places)

def suspects(text):
    """Suspect lines in printed order, as (file, line)."""
    out = []
    grab = False
    for line in text.splitlines():
        if re.match(r"\s*suspects?\b", line): grab = True
        elif grab and not re.match(r"\s+\d+\.|\s+\S+\.blood:\d+", line): grab = False
        if grab:
            for f, n in re.findall(r"(\w+\.blood):(\d+)", line)[:1]:
                if (f, int(n)) not in out: out.append((f, int(n)))
    return out

def run(blood, case, cfg, work):
    head, files, marks = case
    d = os.path.join(work, head["id"] + "-" + cfg)
    shutil.rmtree(d, ignore_errors=True); shutil.rmtree(d + "-db", ignore_errors=True); os.makedirs(d)
    ffi = ""
    if head.get("ffi"):
        open(d + "/crashy.c", "w").write(CRASHY_C)
        ffi = ', ffi: Ffi { symbols: ["crashy_*"], common: Link { c_sources: ["crashy.c"] } }'
    open(d + "/package.blood", "w").write('Package { name: "p"%s }\n' % ffi)
    for f, lines in files.items(): open(os.path.join(d, f), "w").write("\n".join(lines) + "\n")
    env = dict(os.environ, BLOOD_DB=d + "-db"); env.pop("BLOOD_STD_STORE", None)
    if os.environ.get("BENCH_STD_STORE"): env["BLOOD_STD_STORE"] = os.environ["BENCH_STD_STORE"]  # a self-built binary's own std
    extra = ["--timeout", head["timeout"]] if head.get("timeout") else []
    row = {"case": head["id"], "kind": head["kind"], "split": head["split"], "config": cfg}
    def go(pre):
        t = time.time()
        try:
            p = subprocess.run([blood, *pre, "test", "a_tests.blood", *CONFIGS[cfg], *extra], cwd=d, env=env,
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
            return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"), time.time() - t
        except subprocess.TimeoutExpired: return -1, "", "BENCH TIMEOUT", 120.0
    code, out, err, dt = go([])
    text = out + err
    jcode, jout, jerr, jdt = go(["--json"])
    vals = [v.strip() for v in head.get("values", "").split("|") if v.strip()]
    body = '\n'.join(l for l in text.splitlines() if not re.match(r'\s*(rerun|original|reduced|#\d+ |listed=)', l))
    row.update(exit=code, text=text, json=jout + jerr, secs=round(dt, 3), json_secs=round(jdt, 3),
               text_bytes=len(text.encode()), json_bytes=len((jout + jerr).encode()),
               refused="refused" in text and "fail" not in text and "timeout" not in text,
               line=shown(text, marks["FAIL"]), json_line=shown(jout.replace('","line":', ":"), marks["FAIL"]),
               col=any(re.search(re.escape(f) + ":%d:\\d+" % n, text) for f, n in marks["FAIL"]),
               values=(all(re.search(r'(?<!\w)(?<!\d\.)' + re.escape(v) + r'(?![\w.])', body) for v in vals) if vals else None),
               raised=(shown(text, marks["RAISE"]) if marks["RAISE"] else None))
    s = suspects(text)
    far = not set(marks["BUG"]) & set(marks["FAIL"])
    row["far"] = far; row["n_suspects"] = len(s)
    row["rank"] = next((i + 1 for i, p in enumerate(s) if p in marks["BUG"]), 0)
    row["bug_in_report"] = shown(text, marks["BUG"])
    return row

def main():
    a = sys.argv[1:]; blood, dest = a[0], a[1]
    pick = a[a.index("-k") + 1] if "-k" in a else ""
    split = a[a.index("--split") + 1] if "--split" in a else ""
    jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 4
    scratch = tempfile.TemporaryDirectory(prefix="blood-debug-"); work = scratch.name  # outside any checkout
    cases = [load(os.path.join(HERE, "cases", f)) for f in sorted(os.listdir(HERE + "/cases")) if pick in f]
    todo = [(c, cfg) for c in cases for cfg in CONFIGS
            if (not split or c[0]["split"] == split) and ("engines" not in c[0] or cfg in c[0]["engines"].split() or (cfg in ("auto", "release") and "native" in c[0]["engines"]) or (cfg == "auto" and c[0]["engines"] == "vm"))]
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        rows = list(ex.map(lambda t: run(os.path.abspath(blood), t[0], t[1], os.path.abspath(work)), todo))
    json.dump(rows, open(dest, "w"), indent=1)
    yn = lambda v: "-" if v is None else ("y" if v else "NO")
    if "--table" in a: print("%-24s %-8s exit line col vals raise rank/n  text  json  secs" % ("case", "engine"))
    for r in rows if "--table" in a else [r for r in rows if r["exit"] != 1]:
        print("%-24s %-8s %4s %4s %3s %4s %5s %4s/%-2s %5d %5d %5.2f" % (r["case"], r["config"], r["exit"], yn(r["line"]), yn(r["col"]), yn(r["values"]), yn(r["raised"]), r["rank"], r["n_suspects"], r["text_bytes"], r["json_bytes"], r["secs"]))
    for name, sel in [("all", rows)] + [(c, [r for r in rows if r["config"] == c]) for c in CONFIGS]:
        if not sel: continue
        n = len(sel); far = [r for r in sel if r["far"]]
        print("%-8s n=%d line=%d col=%d values=%d/%d raised=%d/%d text=%d json=%d secs=%.1f | far=%d top1=%d top3=%d with=%d" % (
            name, n, sum(r["line"] for r in sel), sum(r["col"] for r in sel), sum(r["values"] is True for r in sel), sum(r["values"] is not None for r in sel),
            sum(r["raised"] is True for r in sel), sum(r["raised"] is not None for r in sel), sum(r["text_bytes"] for r in sel), sum(r["json_bytes"] for r in sel), sum(r["secs"] for r in sel),
            len(far), sum(r["rank"] == 1 for r in far), sum(1 <= r["rank"] <= 3 for r in far), sum(r["n_suspects"] > 0 for r in far)))
main()

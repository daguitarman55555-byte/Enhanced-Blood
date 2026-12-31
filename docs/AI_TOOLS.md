# Tools for AI-assisted Blood programming

Every fact these tools report comes from the Blood compiler. They print compact JSON with stable key
order, so equal inputs give equal bytes (apart from `elapsed_ms`).

## Index: `tools/code_index.py`

~~~sh
python3 tools/code_index.py build                       # or: build upstream/pkg/rational packages/exact
python3 tools/code_index.py query brief exact.solve_linear
python3 tools/code_index.py query impact rational.Rational.add
~~~

`build` writes `build/code-index.json` (`blood-index/2`). The default refreshes all caller edges after a source or manifest edit,
including newly introduced callers outside the selected scope. Unchanged builds reuse every edge.
The index fingerprints the compiler executable and selected standard-library store. `--fresh` rebuilds everything.
`--heuristic` opts into faster lexical invalidation; it may miss semantic dependencies after an edit.
Rebuild existing version-1 indices. The snapshot assumes the workspace and compiler inputs do not change during the build.

| Query | Answer |
| --- | --- |
| `find TEXT` | symbols whose name contains the text |
| `brief NAME` | signature, documentation, location, callers and callees in one object |
| `callers`, `callees` | direct edges |
| `impact`, `depends` | everything reached backwards, forwards |
| `tests NAME` | tests that reach the symbol |
| `file PATH` | symbols of one file |
| `effects NAME` | `needs` and `fails`, and which parameters are borrowed, changed or taken |

Limits: a whole-tree index of the compiler has not been built, because each symbol costs a compiler
query. Index the packages you work on. Edges marked as candidates may include calls through a trait.
Control flow and data flow inside a function are not recorded.

## Bounded runs: `tools/ai_exec.py`

~~~sh
python3 tools/ai_exec.py answer.blood --tests hidden.blood --run
~~~

Checks, tests and runs one source file in a private directory under wall time, CPU time, memory, output
and file size limits, without network where Linux user namespaces allow it. The report (`blood-exec/1`)
has one `status` (`passed`, `rejected`, `tests_failed`, `run_failed`, `timeout`), and every diagnostic has
code, file, line, column, message and a suggested repair (and the stage, with the released compiler). With the compiler
built from this tree each failed test also has its exact line, source text, locals and call path. It contains runaway programs. It is
not a security boundary against hostile code. It needs Linux.

## Benchmark: `tools/ai_bench.py`

~~~sh
python3 tools/ai_bench.py --prompts                 # tasks as JSON lines, without the answers
python3 tools/ai_bench.py --solutions DIR           # grade DIR/<task id>.blood
python3 tools/ai_bench.py --self-check              # reference answers pass, starting code fails
~~~

Eight repair tasks (borrowing, overflow, search bounds, typed failure, stable sorting, division by zero,
run-length coding, exact sums) with hidden tests. It is a small smoke benchmark. No model has been
scored with it yet, so it supports no claim about how well any AI writes Blood.

## Audit ledger: `scripts/audit-ledger.py`

~~~sh
python3 scripts/audit-ledger.py summary
python3 scripts/audit-ledger.py next -n 20          # unread files, most consequential first
python3 scripts/audit-ledger.py read FILE --note "what was checked and found"
~~~

`docs/audits/ledger.json` lists every source file with its hash and the evidence for exactly that
content. An edit drops the evidence. Reports of unfinished runs are refused.

## Solver as a service: `exact --batch`

One command per input line, words separated by tabs, one answer line each, in order:

~~~sh
printf -- '--json\t1/3+1/6\n--json\tfactor\t-1\t0\t1\n' | ./build/exact --batch
~~~

The WebAssembly build always works this way, since this toolchain gives WASI programs no arguments.

## Benchmark: `benchmarks/debug/bench.py`

~~~sh
python3 benchmarks/debug/bench.py "$(command -v blood)" out.json --table
~~~

Plants one bug in each of 37 small programs, runs their tests on every engine that applies, and scores whether the report names
the failing line, the compared values, the place a returned error was raised, and the faulty line among its suspects. Results:
[BENCHMARKS.md](BENCHMARKS.md).

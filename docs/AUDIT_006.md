# v0.0.6 — certified symbolic rational solving and wider inventory

Baseline: Enhanced Blood v0.0.5 commit 4193fdbe193ed3b5c27a8056d0fc626feb9c8ff9, Blood 0.0.26 source 5e39bf1df33b6f948a10ad29dc8060682bf0233d, Linux x86_64 LLVM/Clang/LLD 19.1.7.

## Correctness

- Rebuilt the patched K2 standard-library store (388 sealed source files, including 0004).
- Full native exact package: 18/18 tests passed, zero lint findings. Full external suite passed: 2,431 previous and 572 new independent symbolic algebra/calculus/domain/zero-set checks, **3,003 total**. Code map: 294 definitions, 1,284 valid edges. Audit resume and source inventory contracts passed.
- Symbolic rational arithmetic with exact domain constraints, exact evaluation, differentiation through order 64 (including fallback for intermediate growth), exact distinct real equation roots on the original domain. All rational simplifications with nonconstant denominator and all GCD root filters are verified natively. Root certificates are independently verified; the expression parser's entire execution trace is not serialized. See EXACT_API.md for supported grammar and budgets.
- Complete source inventory traversed 6,571 Blood files, 231,087,434 bytes, no missing files. Includes tracked upstream and tracked/unignored outer source. Token counts are approximate lexical search aids, not semantic findings, AST relations or profiler measurements. See audits/source-inventory-v6-summary.json and scripts/source-inventory.py to reproduce the full per-file hash/coverage report.
- Compiler native lint: smaller-first checkpoint now 22/2384 selected files completed, 8 timed-out attempts (22 clean, no lint findings). The two previously audited map/query files are distinct, giving 24 historical compiler files. Rational package: 6/6 selected non-manifest files, zero findings. Historical lint coverage in inventory: 703 files (673 std, 24 compiler, 6 rational). Prior std report predates 0004, whose four affected files were separately checked in v0.0.5; this is not proof of current full semantic coverage.

## Performance

The derivative recurrence avoids reducing a rational fraction between each derivative order; one final rational reduction is verified. It falls back to the previous stepwise strategy if the unreduced polynomial exceeds bounds.

Paired CLI measurements (15 runs per build, same v0.0.4 store, same staged symbolic implementation and equivalent numerators/denominators) against the stepwise precursor:
- 12th derivative of 1/(1+x²): 1.29x.
- 16th derivative of (x+1)/(1+x²): 3.97x.
- 16th derivative of 1/(2+x³): 4.39x.
- 7th derivative of (x³-3x+1)/(x³+x+2): 2.18x.

Separate smoke reproduction with fresh isolated builds and the rebuilt patched store (5 runs each) measured 1.58x, 4.51x, 5.84x and 2.98x respectively. Includes process startup and JSON serialization; these are localized workloads, not language-wide speedups. Raw samples: audits/symbolic-recurrence-v6.json and audits/symbolic-recurrence-v6-smoke.json. Reproduce with `bash scripts/benchmark-symbolic.sh --runs 15`.

## Remaining gates

Compiler-wide lint, package audit, formal proof, runtime profiling and full self-host/stage-two verification remain incomplete. The prior full self-host build exited 137; the current pass attempted a bounded check-only probe of blood.drive.main with one worker and warm selfhost cache. It timed out at 120.17 s, recorded max child RSS 2,436,920 KiB, and produced no JSON verdict. This is a timeout, not a compiler error or a successful self-host check. Higher-degree complex roots/multiplicities, multivariate/transcendental symbolic math, exact integration and cross-platform testing remain open. No claim of a universal solver or bug-free compiler.

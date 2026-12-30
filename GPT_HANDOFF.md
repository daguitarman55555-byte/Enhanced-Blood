# Handoff

- This work started from v0.0.5 while main advanced to v0.0.9; both are merged here, and nothing from either side was dropped. The general expression engine is packages/exact/expressions.blood; symbolic.blood remains the rational-function engine from main.
- Previous claims were reproduced. The compiler now rebuilds itself in three byte-identical stages.
- New exact mathematics, faster large integers, fast matrix products, cancellable waits, and AI tools were added and tested against independent oracles.
- Of the 50 objectives, 12 are done within stated limits, 24 are partial and 14 are not started. Patches 0006 and 0008 change the compiler; every remaining test failure also occurs on pristine upstream.
- The tree has 4.8 million lines. Only this repository's own code and a few upstream files were read; the rest was linted, checked or tested. See the ledger.

Start `4193fdbe193ed3b5c27a8056d0fc626feb9c8ff9`, merged with main `bf7bb162412127f968432471c6154cdda1386b95`, code `39fdc74bac99529b5194dfc1b4b41be4448d23bf`; the handoff itself is the next commit on `audit/independent-v0.0.6`.
The same content for programs: `GPT_HANDOFF.json`.

## Reproduce

Linux x86-64, Clang, Python 3 and Blood 0.0.26 on `PATH`:

```sh
git submodule update --init upstream
bash scripts/test-enhanced-toolchain.sh
bash scripts/benchmark-kernels.sh
python3 scripts/audit-ledger.py summary
```

Results: 35 exact and 423 upstream native tests and 20 external suites, all pass. Full suites: std 5585 run, 6 failed with Clang 18; the 3 needing headers pass with Clang 23; pkg 13884 run, 95 failed and 191 refused with Clang 18; the UI, crypto and QUIC groups behind them pass with Clang 23 and its libraries; compiler 19094 run with Clang 23, 44 failed; none is caused by the patches (docs/AUDIT_010.md).
Self-build commands and hashes are in [docs/VALIDATION.md](docs/VALIDATION.md).

## Unresolved

- std.sync.Channel 'cancelled parked sender' test failed once in a clean checkout and did not recur; cause unknown
- With Clang 23, 7 compiler tests still fail on the patched tree, all of which also fail on pristine upstream: time limits, and tests that inspect the Clang binary, which is behind a launcher script here
- 3 std tests fail or flake here: CStr under the WSL crash handler (2), and a terminal-wake test that is also flaky on pristine upstream (1)
- blas.FastPar reaches 50-85% of 12-thread OpenBLAS; packing is serial
- Without AVX2 and FMA, blas.Fast calls a library routine per step and has not been benchmarked
- `blood lint examples` refuses the target (not_found), so upstream/examples is type-checked but not linted

## Do next, in order

1. Find the cause of the Channel failure: loop the full command from scripts/test.sh and log the parked count
2. Read the compiler with `audit-ledger.py next`, then profile before changing any pass
3. Parallel packing in blas.FastPar; LU and Cholesky on blas.Fast
4. Resultants, then algebraic-number arithmetic and polynomial systems
5. Validated ODE steps and special functions on enclose.blood
6. Tensor type and a real GPU provider: ROADMAP Phase 5
7. Run the workflow, then Windows, macOS and ARM64

## Objectives

| # | Objective | Status | What exists | What is missing or blocks it |
|--:|---|---|---|---|
| 1 | Self-hosted compiler | **done** | Rebuilds itself with all eight patches; stages 2 and 3 identical (docs/VALIDATION.md) | One machine and platform only |
| 2 | Reproducible stage builds | **done** | Three stages byte-identical, SHA-256 0474252f... | One machine only; repeat on another host |
| 3 | Lexer | **not started** | Lint, check and upstream tests only | No defect found by tools; source not read. Start: ledger `next`, upstream/compiler/ |
| 4 | Parser and AST | **not started** | As 3 | As 3 |
| 5 | Type inference and checking | **not started** | As 3 | As 3 |
| 6 | IR generation and transforms | **not started** | As 3 | Codegen judges pass with Clang 23, so changes can now be checked |
| 7 | Constant folding and propagation | **not started** | As 3 | Needs `blood profile` evidence first |
| 8 | DCE, CSE, LICM | **not started** | As 3 | As 7 |
| 9 | Inlining cost model | **not started** | As 3 | As 7 |
| 10 | Automatic SIMD | **not started** | Explicit SIMD kernels exist; no compiler vectorization work | As 7 |
| 11 | Incremental compilation | **not started** | Upstream's caches used as they are | Not measured |
| 12 | Parallelism and peak memory | **partial** | Measured: 65 s and 8.6 GiB for a full self-build | No improvement attempted |
| 13 | Allocation, ownership, borrowing | **partial** | Borrow cleanup from 0003/0004 validated | 82 non-test needless_clone advice items in the compiler, none profiled |
| 14 | Less cloning in std | **partial** | None left in non-test std since 0004 | Only what lint can see |
| 15 | Cache locality | **partial** | Packed matrix kernels | Other data layouts not studied |
| 16 | Big-integer algorithms | **done** | NTT, recursive division, divide-and-conquer text conversion | 1-7% slower at 8 limbs; no comparison with GMP |
| 17 | Rationals and GCD | **partial** | Allocation-free size checks; primitive polynomial GCD | Integer GCD is still upstream's; try Lehmer or half-GCD with a benchmark |
| 18 | Arbitrary-precision floats | **partial** | `enclose`: certified intervals to 1,000 digits | No float type with selectable rounding; extend packages/exact/enclose.blood |
| 19 | SIMD and GPU interfaces | **partial** | AVX2 and AVX-512 matrix kernels | Upstream has only a GPU simulator; a Vulkan provider and SPIR-V output are needed |
| 20 | Exact dense and sparse matrices | **partial** | Dense to 16 x 16, sparse-aware elimination | No sparse storage; Bareiss or modular methods for larger sizes |
| 21 | Algebraic numbers | **partial** | Real and complex roots as polynomial plus isolating region | No arithmetic between them; needs resultants |
| 22 | Certified complex roots | **done** | Argument principle, degree 24 | Higher degree is slow (1.25 s at 24) |
| 23 | Square-free and full factorization | **done** | Yun; Cantor-Zassenhaus over Q, degree 32 | van Hoeij recombination for larger degree |
| 24 | Multivariate polynomials | **partial** | Canonical sums and products, expansion, derivatives | No GCD, factorization or Groebner bases |
| 25 | Canonical expression trees | **done** | Hash-consed arena |  |
| 26 | Assumptions and domains | **partial** | Conditions are tracked and reported | User-supplied assumptions are not accepted |
| 27 | Symbolic differentiation | **done** | Checked against high-precision differences | Functions limited to sin, cos, exp, ln, sqrt |
| 28 | Symbolic integration | **partial** | All rational functions (Hermite, RootSum logarithms, from main); table, linear substitution and parts; each result verified | No Risch algorithm; `integrate` does not yet hand rational functions to `symbolic-integrate` |
| 29 | Vector calculus | **done** | Gradient, divergence, curl, Jacobian, Hessian | Cartesian coordinates only |
| 30 | Limits, series, convergence | **partial** | Limits of rational functions; Taylor coefficients | No convergence tests or general limits |
| 31 | Exact linear algebra | **partial** | Systems, determinant, inverse, charpoly, isolated real eigenvalues | No eigenvectors |
| 32 | Nonlinear systems | **not started** | Single polynomials only | Needs 24 (Groebner) or resultants first |
| 33 | Certified inequalities | **partial** | One polynomial in one variable | Rational and multivariate inequalities |
| 34 | ODE | **not started** |  | Build validated Taylor steps on enclose.blood; every result must be an interval |
| 35 | PDE | **not started** |  | Needs 34 and sparse matrices |
| 36 | Special functions | **not started** | Only sin, cos, exp, ln, sqrt, pi | Add erf and gamma to enclose.blood with proven error bounds |
| 37 | Intervals and certificates | **partial** | Enclosures; every algebra command verifies its certificate | Verifiers run in the same program; no separate formal checker |
| 38 | Code map | **partial** | Compiler-resolved map of this repository's packages | Whole compiler tree not mapped: one query per symbol is too slow |
| 39 | Call graphs and effects | **partial** | Callers, callees, impact, effects, ownership of parameters | No control or data flow inside functions |
| 40 | Incremental map updates | **done** | Equal to a fresh build over six edits in tests |  |
| 41 | Compact JSON for AI | **done** | Stable key order, exact numbers as strings |  |
| 42 | Semantic queries | **done** | Nine query kinds in tools/code_index.py |  |
| 43 | AI-readable diagnostics | **partial** | Stage, code, place, message, repair | Repair hints cover common codes only |
| 44 | Bounded execution | **done** | tools/ai_exec.py; Linux only | Not a security boundary |
| 45 | AI coding benchmark | **partial** | Eight tasks with hidden tests | Too small for conclusions; no model scored |
| 46 | Property, differential, fuzz tests | **partial** | Independent seeded oracles for all new mathematics | No coverage-guided fuzzing |
| 47 | Cross-platform validation | **partial** | Linux x86-64; `exact` on wasm32-wasi | Needs Windows, macOS and ARM64 machines |
| 48 | Language interop | **not started** | Upstream has C examples; JSON output usable from anywhere | No bindings written |
| 49 | Docs, packages, editors | **partial** | Docs rewritten; upstream editor files unchanged |  |
| 50 | Release pipeline | **partial** | Workflow file written | Never run; no signing or publishing; needs the owner's decision and a licence |

## Defects found and resolved

| Defect | Resolution |
| --- | --- |
| The quadratic verifier accepted an answer with its rational roots left out | Fixed; tampering test added |
| Real-root isolation gave up (`RESOURCE_LIMIT`) on ordinary inputs, such as random degree 32 | Primitive remainder chains and integer sign tests; up to 39x faster |
| `0` and `+-1` refused exponents above the limit although the answer is trivial | Fixed |
| `linear` with a wrong number of entries reported a resource limit | Reports `INVALID` |
| `scripts/apply-patches.sh` and `benchmark-pow.sh` silently moved an existing upstream checkout off local commits | They no longer touch an existing checkout. This happened during the audit; the commit was recovered |
| `scripts/apply-patches.sh` failed when run twice once two patches touched the same lines | Rewritten; tested on fresh, partial, complete and foreign-edit checkouts |
| The README said the compiler rebuild was unvalidated and called the scope 0.0.4 | Rewritten |
| Upstream: `Latch.wait` and `Semaphore.acquire` ignore cancellation, so `with_timeout` hangs | Added `Latch.wait_cancel`, `Semaphore.acquire_cancel`. The old calls keep their meaning, so upstream's four skipped tests stay skipped |
| Upstream: large-integer division, conversion to text and parsing took quadratic time | Recursive division, number-theoretic transform, divide and conquer |
| Upstream: matrix products were a scalar triple loop | `blas.Fast`, `blas.FastPar` |
| During development: modular remainder left a short dividend unreduced, so some reducible polynomials were called irreducible | Found by the independent oracle before any release; fixed |

## Benchmarks

| | Before | After |
|---|--:|--:|
| `sgemm`, n = 1024 | 0.98 GFLOP/s | 278.6 (1 thread), 1080.3 (12 cores) |
| `dgemm`, n = 1024 | 1.08 GFLOP/s | 140.3 (1 thread), 594.3 (12 cores) |
| 6,400-limb divide / to decimal | 26.6 ms / 70.6 ms | 6.3 ms / 7.8 ms |
| 8-limb integer operations | 1x | 0.93-0.99x (slightly slower) |
| Real roots, Wilkinson degree 40 | 332 ms | 30 ms |

Method, all sizes and the OpenBLAS comparison: [docs/BENCHMARKS.md](docs/BENCHMARKS.md).

## Rejected experiments

- One NTT threshold at 1,200 limbs: 0.75-0.83x near 1,700 limbs
- Recursive parsing from 3,000 digits: 0.75-0.88x; from 8,000: 0.92x
- AVX-512 tile for tiny results: 0.58x at n = 16
- Changing Latch.wait and Semaphore.acquire themselves: it would change existing callers

## Mathematics, proofs and assumptions

[docs/EXACT_API.md](docs/EXACT_API.md) lists commands, limits, methods, and what checks each answer.

- Certificates are checked by code in the same program, on the same integer library; the Python oracles are the independent check
- Irreducibility rests on exhaustive recombination under a coefficient bound, not on a separately checkable proof
- Functions are real-valued; ln and sqrt outside their domain are UNDEFINED

## Compiler architecture and maps

Source goes through lexer, parser, resolver, type and ownership checks, IR and LLVM text to Clang; upstream/docs/compiler-workflow.md and upstream/docs/invariants.md name the owners. Maps: docs/CODE_MAP.md and docs/AI_TOOLS.md.

## Audit coverage

| Area | Files | Lines | Read line by line | Lint run | Type-checked | In a test run | Modified |
|---|--:|--:|--:|--:|--:|--:|--:|
| upstream/compiler | 2389 | 1,863,998 | 0 | 2385 | 2385 | 2385 | 0 |
| upstream/pkg | 2764 | 1,788,656 | 1 | 2524 | 2524 | 2524 | 0 |
| upstream/std | 677 | 548,468 | 0 | 663 | 663 | 663 | 0 |
| upstream/apps | 598 | 394,565 | 0 | 549 | 549 | 0 | 0 |
| upstream/tools | 216 | 101,083 | 0 | 136 | 136 | 0 | 0 |
| upstream/site | 121 | 62,720 | 0 | 0 | 0 | 0 | 0 |
| upstream/bench | 135 | 41,677 | 0 | 88 | 88 | 0 | 0 |
| upstream/.github | 46 | 14,568 | 0 | 0 | 0 | 0 | 0 |
| patches | 8 | 5,657 | 0 | 0 | 0 | 0 | 0 |
| packages/exact | 28 | 4,719 | 0 | 0 | 0 | 0 | 0 |
| upstream/skills | 21 | 2,938 | 0 | 0 | 0 | 0 | 0 |
| upstream/editors | 12 | 2,930 | 0 | 0 | 0 | 0 | 0 |
| upstream/docs | 55 | 2,898 | 0 | 0 | 0 | 0 | 0 |
| upstream/examples | 35 | 2,456 | 0 | 0 | 24 | 0 | 0 |
| tests | 24 | 1,638 | 0 | 0 | 0 | 0 | 0 |
| docs | 32 | 1,430 | 0 | 0 | 0 | 0 | 1 |
| upstream | 10 | 1,368 | 0 | 0 | 0 | 0 | 0 |
| (root) | 4 | 1,318 | 0 | 0 | 0 | 0 | 0 |
| upstream/releases | 10 | 1,303 | 0 | 0 | 0 | 0 | 0 |
| benchmarks | 42 | 846 | 0 | 0 | 0 | 0 | 0 |
| tools | 5 | 639 | 0 | 0 | 0 | 0 | 0 |
| scripts | 14 | 567 | 0 | 0 | 0 | 0 | 0 |
| .github | 2 | 106 | 0 | 0 | 0 | 0 | 0 |
| **Total** | 7248 | 4,846,548 | 1 | 6345 | 6369 | 5572 | 1 |

## Changed files

Compared with main at v0.0.9. Upstream changes live only in `patches/`. The patches touch: `compiler/check/expr/aggregate.blood`, `compiler/check/expr/assign.blood`, `compiler/check/expr/collection.blood`, `compiler/check/expr/scalar.blood`, `compiler/check/fails.blood`, `compiler/check/generic_tests.blood`, `compiler/check/loop_init_infer_tests.blood`, `compiler/check/pattern/refutable.blood`, `compiler/check/traits_concrete_tests.blood`, `compiler/check/types/obligations/defer.blood`, `compiler/check/types/obligations/elab.blood`, `compiler/check/untyped_lit_use_tests.blood`, `compiler/drive/cli_guide.blood`, `compiler/drive_core/why_summary.blood`, `compiler/drive_core/why_summary_tests.blood`, `compiler/ir/diag.blood`, `compiler/lint/bare_interp_tests.blood`, `compiler/lint/fixable_tests.blood`, `compiler/lint/lint_tests.blood`, `compiler/lint/rules/brace_name.blood`, `compiler/lint/types.blood`, `compiler/lint/walk_rules.blood`, `compiler/own/loop_source_tests.blood`, `compiler/own/mode/solve.blood`, `compiler/syntax/parse/expr.blood`, `compiler/syntax/parse_expr_tests.blood`, `docs/guide/concurrency.md`, `docs/guide/ownership.md`, `pkg/blas/README.md`, `pkg/blas/fast.blood`, `pkg/blas/fast_tests.blood`, `pkg/blas/package.blood`, `pkg/rational/README.md`, `pkg/rational/diff_tests.blood`, `pkg/rational/gcd.blood`, `pkg/rational/rational.blood`, `pkg/rational/rational_tests.blood`, `skills/blood/SKILL.md`, `skills/blood/references/language.md`, `skills/blood/references/traps.md`, `std/bigint.blood`, `std/bigint/arith.blood`, `std/bigint/gcd.blood`, `std/bigint/large.blood`, `std/bigint_tests.blood`, `std/bits.blood`, `std/bits_tests.blood`, `std/num.blood`, `std/num_checked.blood`, `std/num_checked_tests.blood`, `std/simd_gemm.blood`, `std/sync/latch.blood`, `std/sync/latch_tests.blood`, `std/sync/semaphore.blood`, `std/sync/semaphore_tests.blood`.

| File | Change | Purpose |
|---|---|---|
| `.github/workflows/test.yml` | added | Linux test workflow, never run |
| `GPT_HANDOFF.json` | added | this handoff, machine-readable |
| `GPT_HANDOFF.md` | added | this handoff |
| `README.md` | modified | documentation |
| `benchmarks/ai/borrow-push/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/borrow-push/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/borrow-push/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/borrow-push/tests.blood` | added | AI repair benchmark task |
| `benchmarks/ai/euclid-zero/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/euclid-zero/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/euclid-zero/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/euclid-zero/tests.blood` | added | AI repair benchmark task |
| `benchmarks/ai/exact-sum/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/exact-sum/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/exact-sum/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/exact-sum/tests.blood` | added | AI repair benchmark task |
| `benchmarks/ai/lower-bound/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/lower-bound/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/lower-bound/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/lower-bound/tests.blood` | added | AI repair benchmark task |
| `benchmarks/ai/midpoint-overflow/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/midpoint-overflow/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/midpoint-overflow/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/midpoint-overflow/tests.blood` | added | AI repair benchmark task |
| `benchmarks/ai/run-length/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/run-length/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/run-length/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/run-length/tests.blood` | added | AI repair benchmark task |
| `benchmarks/ai/stable-order/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/stable-order/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/stable-order/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/stable-order/tests.blood` | added | AI repair benchmark task |
| `benchmarks/ai/typed-failure/solution.blood` | added | AI repair benchmark task |
| `benchmarks/ai/typed-failure/start.blood` | added | AI repair benchmark task |
| `benchmarks/ai/typed-failure/task.json` | added | AI repair benchmark task |
| `benchmarks/ai/typed-failure/tests.blood` | added | AI repair benchmark task |
| `benchmarks/bigint_large.blood` | added | benchmark program |
| `benchmarks/blas.blood` | added | benchmark program |
| `benchmarks/compare_bigint.py` | added | benchmark program |
| `benchmarks/results/2026-12-29-bigint-kernels.txt` | added | raw benchmark data |
| `benchmarks/results/2026-12-29-blas.csv` | added | raw benchmark data |
| `docs/AI_TOOLS.md` | added | documentation |
| `docs/AUDIT_010.md` | added | documentation |
| `docs/BENCHMARKS.md` | modified | documentation |
| `docs/EXACT_API.md` | modified | documentation |
| `docs/ROADMAP.md` | modified | documentation |
| `docs/VALIDATION.md` | modified | documentation |
| `docs/audits/ledger.json` | added | per-file audit evidence |
| `packages/exact/commands.blood` | added | square-free and inequality commands |
| `packages/exact/complex_roots.blood` | added | certified complex isolation |
| `packages/exact/enclose.blood` | added | outward-rounded enclosures |
| `packages/exact/eval.blood` | modified | trivial powers no longer hit the exponent limit |
| `packages/exact/eval_tests.blood` | modified | regression tests |
| `packages/exact/expressions.blood` | added | expression arena, simplify, differentiate, integrate, series |
| `packages/exact/factor.blood` | added | factorization over Q |
| `packages/exact/hermite.blood` | modified | adapted for the merge |
| `packages/exact/main.blood` | modified | new commands, --batch, WebAssembly input |
| `packages/exact/matrix.blood` | added | determinant, charpoly, inverse |
| `packages/exact/poly_algebra.blood` | modified | primitive remainder chains, faster GCD |
| `packages/exact/quadratic.blood` | modified | verifier rejects missing rational roots |
| `packages/exact/real_roots.blood` | modified | faster real-root isolation, multiplicities |
| `packages/exact/root_details.blood` | modified | adapted for the merge |
| `packages/exact/squarefree.blood` | added | Yun square-free factorization with witness |
| `packages/exact/symbolic.blood` | modified | adapted for the merge |
| `packages/exact/symbolic_commands.blood` | added | symbolic, matrix and limit commands |
| `packages/exact/symbolic_tests.blood` | modified | adapted for the merge |
| `packages/exact/v6_tests.blood` | added | native tests for v0.0.10 |
| `patches/0005-large-integers-matrix-kernels-cancellable-waits.patch` | added | all upstream changes of v0.0.10 |
| `patches/0006-loop-source-and-literal-inference.patch` | added | adapted for the merge |
| `patches/0007-bigint-gcd-limbs-modular-words.patch` | added | adapted for the merge |
| `patches/0008-checked-conversions-and-brace-lint.patch` | added | adapted for the merge |
| `scripts/apply-patches.sh` | modified | idempotent patch application |
| `scripts/audit-ledger.py` | added | resumable audit ledger |
| `scripts/benchmark-kernels.sh` | added | integer and matrix benchmarks |
| `scripts/benchmark-pow.sh` | modified | keeps an existing upstream checkout |
| `scripts/build-probe.sh` | added | builds one-file programs against a tree |
| `scripts/test.sh` | modified | all suites, in parallel |
| `tests/ai_tools_contract.py` | added | test suite or oracle |
| `tests/algebra_v6.py` | added | test suite or oracle |
| `tests/audit_boundaries.py` | modified | test suite or oracle |
| `tests/batch_cases.py` | added | test suite or oracle |
| `tests/bigint_large_differential.py` | added | test suite or oracle |
| `tests/bigint_probe.blood` | added | test suite or oracle |
| `tests/code_map_contract.py` | modified | test suite or oracle |
| `tests/expression_oracle.py` | added | test suite or oracle |
| `tests/number_theory_differential.py` | added | test suite or oracle |
| `tests/number_theory_probe.blood` | added | test suite or oracle |
| `tests/real_root_certificates.py` | modified | test suite or oracle |
| `tests/square_free_inequality.py` | added | test suite or oracle |
| `tests/wasm_parity.mjs` | added | test suite or oracle |
| `tools/ai_bench.py` | added | repair benchmark grader |
| `tools/ai_exec.py` | added | bounded execution with diagnostics |
| `tools/code_index.py` | added | incremental index and queries |
| `GPT_HANDOFF.md` | added | this handoff |
| `GPT_HANDOFF.json` | added | this handoff, machine-readable |

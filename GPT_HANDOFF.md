# Handoff

- This work started from v0.0.5 while main advanced to v0.0.9; both are merged here, and nothing from either side was dropped. The general expression engine is packages/exact/expressions.blood; symbolic.blood remains the rational-function engine from main.
- Previous claims were reproduced. The compiler now rebuilds itself, and stages 2 and 3 are byte-identical.
- New exact mathematics, faster large integers, fast matrix products, cancellable waits, and AI tools were added and tested against independent oracles.
- Of the 50 objectives, 13 are done within stated limits, 24 are partial and 13 are not started. Patches 0006, 0008, 0009, 0011 and 0012 change the compiler; every remaining test failure also occurs on pristine upstream.
- The tree has 4.8 million lines. Only this repository's own code and a few upstream files were read; the rest was linted, checked or tested. See the ledger.

Start `4193fdbe193ed3b5c27a8056d0fc626feb9c8ff9`, merged with main `bf7bb162412127f968432471c6154cdda1386b95`, code `a045cd06f8c1aa22dd42bbb0414a3f7dabd2721b`; the handoff itself is the next commit on `audit/independent-v0.0.6`.
The same content for programs: `GPT_HANDOFF.json`.

## Reproduce

Linux x86-64, Clang, Python 3 and Blood 0.0.26 on `PATH`:

```sh
git submodule update --init upstream
bash scripts/test-enhanced-toolchain.sh
bash scripts/benchmark-kernels.sh
python3 scripts/audit-ledger.py summary
```

Results: 37 exact and 549 upstream native tests and 23 external suites, all pass, with the released and the self-built compiler. Full suites: std 5616 run, 2 failed; pkg 14075 run, 0 failed; compiler 19129 run, 6 failed, all also on pristine upstream.
Self-build commands and hashes are in [docs/VALIDATION.md](docs/VALIDATION.md).

## Unresolved

- With Clang 23, 6 compiler tests fail here, all also on pristine upstream (docs/VALIDATION.md)
- 2 std tests (CStr) time out here and quic MAX_STREAMS is flaky, on pristine upstream too
- blas.FastPar reaches 50-85% of 12-thread OpenBLAS; packing is serial
- Without AVX2 and FMA, blas.Fast calls a library routine per step and has not been benchmarked
- `blood lint examples` refuses the target (not_found), so upstream/examples is type-checked but not linted

## Do next, in order

1. Read docs/CLAUDE_REVIEW_REPLY.md: answers to every point of the independent review
2. Read the compiler with `audit-ledger.py next`, then profile before changing any pass
3. Parallel packing in blas.FastPar; LU and Cholesky on blas.Fast
4. Resultants, then algebraic-number arithmetic and polynomial systems
5. Validated ODE steps and special functions on enclose.blood
6. Tensor type and a real GPU provider: ROADMAP Phase 5
7. Validate on Windows, macOS and ARM64

## Objectives

| # | Objective | Status | What exists | What is missing or blocks it |
|--:|---|---|---|---|
| 1 | Self-hosted compiler | **done** | Rebuilds itself with all twelve patches; stages 2 and 3 identical (docs/VALIDATION.md) | One machine and platform only |
| 2 | Reproducible stage builds | **done** | Stages 2 and 3 identical, SHA-256 79563f54...; patches 0001-0008 also on a GitHub runner | Hashes differ between machines with different LLVM versions |
| 3 | Lexer | **not started** | Lint, check and upstream tests only | No defect found by tools; source not read. Start: ledger `next`, upstream/compiler/ |
| 4 | Parser and AST | **not started** | As 3 | As 3 |
| 5 | Type inference and checking | **partial** | Literals typed by later use, loop sources, all missing failure types at once | `r.1` on an open tuple, `let (a, b) = (0, 3)`; most of the checker is unread |
| 6 | IR generation and transforms | **not started** | As 3 | Codegen judges pass with Clang 23, so changes can now be checked |
| 7 | Constant folding and propagation | **not started** | As 3 | Needs `blood profile` evidence first |
| 8 | DCE, CSE, LICM | **not started** | As 3 | As 7 |
| 9 | Inlining cost model | **not started** | As 3 | As 7 |
| 10 | Automatic SIMD | **not started** | Explicit SIMD kernels exist; no compiler vectorization work | As 7 |
| 11 | Incremental compilation | **not started** | Upstream's caches used as they are | Not measured |
| 12 | Parallelism and peak memory | **partial** | Measured: 65 s and 8.6 GiB for a full self-build | No improvement attempted |
| 13 | Allocation, ownership, borrowing | **partial** | Borrowed `str` returns are explicit (0011); borrow cleanup from 0003/0004 | 82 non-test needless_clone advice items in the compiler, none profiled |
| 14 | Less cloning in std | **partial** | None left in non-test std since 0004 | Only what lint can see |
| 15 | Cache locality | **partial** | Packed matrix kernels | Other data layouts not studied |
| 16 | Big-integer algorithms | **done** | NTT, recursive division, divide-and-conquer text conversion | 1-7% slower at 8 limbs; no comparison with GMP |
| 17 | Rationals and GCD | **partial** | Allocation-free size checks; primitive polynomial GCD | No comparison with GMP |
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
| 43 | AI-readable diagnostics | **done** | Failed tests give line, values, locals, call path, suspects; compact JSON | Crashes inside C under --release have no line |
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
| Patch 0005: `Semaphore.acquire_cancel` could answer `false` although a permit was released before the cancel (3% of forced races). Found by the independent review | One more attempt after a cancel; `Channel.recv` and `send` had the same gap upstream and got the same fix |
| During development: modular remainder left a short dividend unreduced, so some reducible polynomials were called irreducible | Found by the independent oracle before any release; fixed |

## Benchmarks

| | Before | After |
|---|--:|--:|
| `sgemm`, n = 1024 | 0.98 GFLOP/s | 278.6 (1 thread), 1080.3 (12 cores) |
| `dgemm`, n = 1024 | 1.08 GFLOP/s | 140.3 (1 thread), 594.3 (12 cores) |
| 6,400-limb divide / to decimal | 26.6 ms / 70.6 ms | 6.3 ms / 7.8 ms |
| 8-limb integer operations | 1x | 0.93-0.99x (slightly slower) |
| Checked loops of 32 steps, heat / FFT pass | 0.584 / 0.904 ns per step | 0.208 / 0.418 ns per step |
| Checked FFT pass of 4 steps (slower) | 1.133 ns per step | 1.423 ns per step |
| Sort 1,000,000 random `u64` / `i32` | 50.0 / 42.9 ns per item | 5.8 / 2.3 ns per item |
| Failed tests that name the exact line | 76 of 139 | 137 of 139 |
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
| upstream/compiler | 2389 | 1,863,998 | 0 | 2253 | 2253 | 2253 | 0 |
| upstream/pkg | 2764 | 1,788,656 | 1 | 2521 | 2521 | 2521 | 0 |
| upstream/std | 677 | 548,468 | 0 | 652 | 652 | 652 | 0 |
| upstream/apps | 598 | 394,565 | 0 | 538 | 538 | 0 | 0 |
| upstream/tools | 216 | 101,083 | 0 | 133 | 133 | 0 | 0 |
| upstream/site | 121 | 62,720 | 0 | 0 | 0 | 0 | 0 |
| upstream/bench | 135 | 41,677 | 0 | 88 | 88 | 0 | 0 |
| patches | 12 | 14,914 | 1 | 0 | 0 | 0 | 7 |
| upstream/.github | 46 | 14,568 | 0 | 0 | 0 | 0 | 0 |
| benchmarks | 47 | 7,496 | 1 | 0 | 0 | 0 | 5 |
| packages/exact | 28 | 4,794 | 0 | 0 | 0 | 0 | 0 |
| upstream/skills | 21 | 2,938 | 0 | 0 | 0 | 0 | 0 |
| upstream/editors | 12 | 2,930 | 0 | 0 | 0 | 0 | 0 |
| upstream/docs | 55 | 2,898 | 0 | 0 | 0 | 0 | 0 |
| upstream/examples | 35 | 2,456 | 0 | 0 | 24 | 0 | 0 |
| tests | 28 | 2,220 | 1 | 0 | 0 | 0 | 5 |
| (root) | 4 | 1,870 | 0 | 0 | 0 | 0 | 3 |
| docs | 36 | 1,609 | 0 | 0 | 0 | 0 | 5 |
| upstream | 10 | 1,368 | 0 | 0 | 0 | 0 | 0 |
| upstream/releases | 10 | 1,303 | 0 | 0 | 0 | 0 | 0 |
| tools | 5 | 649 | 0 | 0 | 0 | 0 | 0 |
| scripts | 14 | 580 | 0 | 0 | 0 | 0 | 1 |
| .github | 3 | 212 | 0 | 0 | 0 | 0 | 1 |
| **Total** | 7266 | 4,863,972 | 4 | 6185 | 6209 | 5426 | 27 |

## Changed files

Compared with main at v0.0.9. Upstream changes live only in `patches/`. The patches touch: `.github/release/compiler-plan.sh`, `.github/release/compiler-seed-pr.sh`, `.github/release/lib.sh`, `.github/workflows/compiler-release.yml`, `.github/workflows/windows.yml`, `apps/bbench/binary/ldd.blood`, `apps/bdev/ci/ratchet_diff.blood`, `apps/bdev/ci/ratchet_diff_tests.blood`, `apps/bdev/release/check.blood`, `apps/bdev/release_check_parity_tests.blood`, `apps/bdev/skill/errors.blood`, `apps/bjq/builtins/shapes.blood`, `apps/bjq/query/modules.blood`, `apps/bjq/query/parser.blood`, `apps/bjq/query/primary.blood`, `apps/bjq/value/compare.blood`, `compiler/check/call.blood`, `compiler/check/call/args.blood`, `compiler/check/call/dot.blood`, `compiler/check/contracts/refine.blood`, `compiler/check/dot_tests.blood`, `compiler/check/expr/aggregate.blood`, `compiler/check/expr/assign.blood`, `compiler/check/expr/collection.blood`, `compiler/check/expr/scalar.blood`, `compiler/check/fails.blood`, `compiler/check/fails/propagate.blood`, `compiler/check/fails_tests.blood`, `compiler/check/generic_tests.blood`, `compiler/check/loop_init_infer_tests.blood`, `compiler/check/pattern.blood`, `compiler/check/pattern/refutable.blood`, `compiler/check/positional_variant_tests.blood`, `compiler/check/refine_tests.blood`, `compiler/check/result_propagate_tests.blood`, `compiler/check/return_owner_tests.blood`, `compiler/check/scalar_view_bind_tests.blood`, `compiler/check/service_tests.blood`, `compiler/check/stage/body.blood`, `compiler/check/stage/prop.blood`, `compiler/check/traits_concrete_tests.blood`, `compiler/check/types/obligations/defer.blood`, `compiler/check/types/obligations/elab.blood`, `compiler/check/types/traits/impl_ops.blood`, `compiler/check/untyped_lit_use_tests.blood`, `compiler/diag/render/hints.blood`, `compiler/diag/render_tests.blood`, `compiler/drive/build/multi_target_tests.blood`, `compiler/drive/build/product/closure.blood`, `compiler/drive/build/product/verify.blood`, `compiler/drive/build/product_tests.blood`, `compiler/drive/build_tests.blood`, `compiler/drive/cli.blood`, `compiler/drive/cli/eval_dx_tests.blood`, `compiler/drive/cli/repr_nopad_tests.blood`, `compiler/drive/cli_guide.blood`, `compiler/drive/cli_parse.blood`, `compiler/drive/cli_parse_tests.blood`, `compiler/drive/cli_tests.blood`, `compiler/drive/default_call_reach_tests.blood`, `compiler/drive/derive_diag_tests.blood`, `compiler/drive/dx_wiring_tests.blood`, `compiler/drive/io_fault_tests.blood`, `compiler/drive/lint/cache_tests.blood`, `compiler/drive/lint/run.blood`, `compiler/drive/profile/prove_fault_tests.blood`, `compiler/drive/profile/query_prove.blood`, `compiler/drive/query_v2.blood`, `compiler/drive/query_v2_tests.blood`, `compiler/drive/qv2/artifacts.blood`, `compiler/drive/qv2/evidence.blood`, `compiler/drive/qv2/evidence_tests.blood`, `compiler/drive/qv2/frozen_ordinary_tests.blood`, `compiler/drive/qv2/load_fold_tests.blood`, `compiler/drive/qv2/scoped_borrow_tests.blood`, `compiler/drive/read/prepare.blood`, `compiler/drive/read/query_tests.blood`, `compiler/drive/read_tests.blood`, `compiler/drive/run_tests.blood`, `compiler/drive/scalpel_cli.blood`, `compiler/drive/session/edit_tests.blood`, `compiler/drive/session/execute.blood`, `compiler/drive/session/prepare_readonly.blood`, `compiler/drive/skill_drift_tests.blood`, `compiler/drive/std_sysroot/archive_test_exec_tests.blood`, `compiler/drive/std_sysroot/archive_tests.blood`, `compiler/drive/std_sysroot/startup_tests.blood`, `compiler/drive/symbols_dwarf_cli_tests.blood`, `compiler/drive/test_run/exec/explain.blood`, `compiler/drive/test_run/exec/explain_tests.blood`, `compiler/drive/test_run/exec/run.blood`, `compiler/drive/test_run/graph.blood`, `compiler/drive/test_run/plan_tests.blood`, `compiler/drive/test_run/receipt.blood`, `compiler/drive/test_run/verdicts.blood`, `compiler/drive/test_run/verdicts_tests.blood`, `compiler/drive_core/toolchain/dispatch.blood`, `compiler/drive_core/toolchain/dispatch_tests.blood`, `compiler/drive_core/why_summary.blood`, `compiler/drive_core/why_summary_tests.blood`, `compiler/emit/backing_obj_tests.blood`, `compiler/emit/cc/flags.blood`, `compiler/emit/cc/pgo_note.blood`, `compiler/emit/cc_digest.blood`, `compiler/emit/cc_tests.blood`, `compiler/emit/libllvm.blood`, `compiler/emit/libllvm/load.blood`, `compiler/emit/libllvm_tests.blood`, `compiler/eval/explain.blood`, `compiler/eval/interp.blood`, `compiler/eval/trace.blood`, `compiler/eval/vm_fibers.blood`, `compiler/ingest/stage_v3/m1.blood`, `compiler/ir/diag.blood`, `compiler/lint/bare_interp_tests.blood`, `compiler/lint/fixable_tests.blood`, `compiler/lint/lint_tests.blood`, `compiler/lint/rules/brace_name.blood`, `compiler/lint/types.blood`, `compiler/lint/walk_rules.blood`, `compiler/llvm/body/cow_hoist.blood`, `compiler/llvm/body/fn_emit.blood`, `compiler/llvm/body/function.blood`, `compiler/llvm/body/jump_thread.blood`, `compiler/llvm/body/ops.blood`, `compiler/llvm/body/places.blood`, `compiler/llvm/body/range_guard.blood`, `compiler/llvm/body/tail_fail.blood`, `compiler/llvm/buf.blood`, `compiler/llvm/buf_push_within_cap_tests.blood`, `compiler/llvm/jump_thread_tests.blood`, `compiler/llvm/llvm_abi_tests.blood`, `compiler/llvm/llvm_body.blood`, `compiler/llvm/llvm_body_tests.blood`, `compiler/llvm/llvm_calls_owned_move_tests.blood`, `compiler/llvm/llvm_wasm32_tests.blood`, `compiler/llvm/range_guard_tests.blood`, `compiler/own/count_holes_shadow_tests.blood`, `compiler/own/loop_source_tests.blood`, `compiler/own/mode/solve.blood`, `compiler/own/mode_tests.blood`, `compiler/own/sig/ceiling.blood`, `compiler/own/sig/scc.blood`, `compiler/own/strict_tests.blood`, `compiler/query/schema.blood`, `compiler/resolve/expr_collection_tests.blood`, `compiler/runner/explain.blood`, `compiler/runner/selected_test_exec.blood`, `compiler/runner/suspects.blood`, `compiler/syntax/foreign_tests.blood`, `compiler/syntax/parse.blood`, `compiler/syntax/parse/expr.blood`, `compiler/syntax/parse/lex.blood`, `compiler/syntax/parse_cascade_tests.blood`, `compiler/syntax/parse_expr_tests.blood`, `compiler/syntax/parse_foreign.blood`, `docs/compiler-workflow.md`, `docs/features/ownership-spec.md`, `docs/guide/concurrency.md`, `docs/guide/ownership.md`, `docs/guide/testing.md`, `docs/releasing.md`, `docs/style.md`, `pkg/blas/README.md`, `pkg/blas/fast.blood`, `pkg/blas/fast_tests.blood`, `pkg/blas/package.blood`, `pkg/rational/README.md`, `pkg/rational/diff_tests.blood`, `pkg/rational/gcd.blood`, `pkg/rational/rational.blood`, `pkg/rational/rational_tests.blood`, `pkg/regex/parse/escapes.blood`, `skills/blood/SKILL.md`, `skills/blood/references/errors.md`, `skills/blood/references/install.md`, `skills/blood/references/language.md`, `skills/blood/references/traps.md`, `std/bigint.blood`, `std/bigint/arith.blood`, `std/bigint/gcd.blood`, `std/bigint/large.blood`, `std/bigint_tests.blood`, `std/bits.blood`, `std/bits_tests.blood`, `std/inferred_values_tests.blood`, `std/math/exp.blood`, `std/math_tests.blood`, `std/num.blood`, `std/num_checked.blood`, `std/num_checked_tests.blood`, `std/simd_gemm.blood`, `std/slice.blood`, `std/slice_tests.blood`, `std/sort_tests.blood`, `std/sync/channel.blood`, `std/sync/channel_tests.blood`, `std/sync/latch.blood`, `std/sync/latch_tests.blood`, `std/sync/semaphore.blood`, `std/sync/semaphore_tests.blood`, `std/vec.blood`, `tools/diff-fuzz/src/diff_fuzz_tests.blood`, `tools/diff-fuzz/src/oracle.blood`, `tools/diff-fuzz/src/runner.blood`, `tools/docs-budget.tsv`, `tools/k2-stage2.sh`, `tools/stage-compiler-share-test.sh`, `tools/stage-compiler-share.sh`.

| File | Change | Purpose |
|---|---|---|
| `.gitattributes` | added | keeps LF in scripts and patches on Windows |
| `.github/workflows/combined-release.yml` | added | release-gate workflow of the review branch |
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
| `benchmarks/debug/bench.py` | added | benchmark program |
| `benchmarks/debug/cases/h01_slice.case` | added | benchmark program |
| `benchmarks/debug/cases/h02_ensures.case` | added | benchmark program |
| `benchmarks/debug/cases/h03_deep_error.case` | added | benchmark program |
| `benchmarks/debug/cases/h04_result_err.case` | added | benchmark program |
| `benchmarks/debug/cases/h05_timeout.case` | added | benchmark program |
| `benchmarks/debug/cases/h06_lost_wakeup.case` | added | benchmark program |
| `benchmarks/debug/cases/h07_far_matrix.case` | added | benchmark program |
| `benchmarks/debug/cases/h08_far_lru.case` | added | benchmark program |
| `benchmarks/debug/cases/h09_far_escape.case` | added | benchmark program |
| `benchmarks/debug/cases/h10_far_intervals.case` | added | benchmark program |
| `benchmarks/debug/cases/h11_far_topo.case` | added | benchmark program |
| `benchmarks/debug/cases/h12_native_crash.case` | added | benchmark program |
| `benchmarks/debug/cases/h13_pool_fork.case` | added | benchmark program |
| `benchmarks/debug/cases/h14_generic.case` | added | benchmark program |
| `benchmarks/debug/cases/h15_closure.case` | added | benchmark program |
| `benchmarks/debug/cases/h16_property_overflow.case` | added | benchmark program |
| `benchmarks/debug/cases/h17_helper2.case` | added | benchmark program |
| `benchmarks/debug/cases/h18_utf8.case` | added | benchmark program |
| `benchmarks/debug/cases/t01_plain_assert.case` | added | benchmark program |
| `benchmarks/debug/cases/t02_helper_assert.case` | added | benchmark program |
| `benchmarks/debug/cases/t03_property_rle.case` | added | benchmark program |
| `benchmarks/debug/cases/t04_overflow.case` | added | benchmark program |
| `benchmarks/debug/cases/t05_div_zero.case` | added | benchmark program |
| `benchmarks/debug/cases/t06_index.case` | added | benchmark program |
| `benchmarks/debug/cases/t07_requires.case` | added | benchmark program |
| `benchmarks/debug/cases/t08_deep_error.case` | added | benchmark program |
| `benchmarks/debug/cases/t09_unexpected_none.case` | added | benchmark program |
| `benchmarks/debug/cases/t10_timeout.case` | added | benchmark program |
| `benchmarks/debug/cases/t11_deadlock.case` | added | benchmark program |
| `benchmarks/debug/cases/t12_far_ledger.case` | added | benchmark program |
| `benchmarks/debug/cases/t13_far_calc.case` | added | benchmark program |
| `benchmarks/debug/cases/t14_far_leap.case` | added | benchmark program |
| `benchmarks/debug/cases/t15_far_heap.case` | added | benchmark program |
| `benchmarks/debug/cases/t16_native_crash.case` | added | benchmark program |
| `benchmarks/debug/cases/t17_fork.case` | added | benchmark program |
| `benchmarks/debug/cases/t18_generic.case` | added | benchmark program |
| `benchmarks/debug/cases/t19_closure.case` | added | benchmark program |
| `benchmarks/loop_ranges.blood` | added | benchmark program |
| `benchmarks/results/2026-12-29-bigint-kernels.txt` | added | raw benchmark data |
| `benchmarks/results/2026-12-29-blas.csv` | added | raw benchmark data |
| `benchmarks/results/debug-after.json` | added | raw benchmark data |
| `benchmarks/results/debug-baseline.json` | added | raw benchmark data |
| `benchmarks/sort_ln.blood` | added | benchmark program |
| `docs/AI_TOOLS.md` | added | documentation |
| `docs/AUDIT_010.md` | added | documentation |
| `docs/BENCHMARKS.md` | modified | documentation |
| `docs/CLAUDE_REVIEW_REPLY.md` | added | documentation |
| `docs/CLAUDE_REVIEW_REQUEST.md` | added | documentation |
| `docs/COMBINED_RELEASE_CANDIDATE.md` | added | documentation |
| `docs/EXACT_API.md` | modified | documentation |
| `docs/INDEPENDENT_REVIEW_V010.md` | added | documentation |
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
| `packages/exact/hermite.blood` | modified | code or tool change |
| `packages/exact/main.blood` | modified | new commands, --batch, WebAssembly input |
| `packages/exact/matrix.blood` | added | determinant, charpoly, inverse |
| `packages/exact/poly_algebra.blood` | modified | primitive remainder chains, faster GCD |
| `packages/exact/quadratic.blood` | modified | verifier rejects missing rational roots |
| `packages/exact/real_roots.blood` | modified | faster real-root isolation, multiplicities |
| `packages/exact/root_details.blood` | modified | code or tool change |
| `packages/exact/squarefree.blood` | added | Yun square-free factorization with witness |
| `packages/exact/symbolic.blood` | modified | code or tool change |
| `packages/exact/symbolic_commands.blood` | added | symbolic, matrix and limit commands |
| `packages/exact/symbolic_tests.blood` | modified | code or tool change |
| `packages/exact/v6_tests.blood` | added | native tests for v0.0.10 |
| `patches/0005-large-integers-matrix-kernels-cancellable-waits.patch` | added | all upstream changes of v0.0.10 |
| `patches/0006-loop-source-and-literal-inference.patch` | added | loop sources and literal inference |
| `patches/0007-bigint-gcd-limbs-modular-words.patch` | added | exact gcd, limbs, modular words |
| `patches/0008-checked-conversions-and-brace-lint.patch` | added | checked conversions, brace lint |
| `patches/0009-explained-failures-compact-json-integer-sorts-ln.patch` | added | failure reports, compact JSON, integer sorts, ln |
| `patches/0010-cancel-races-checked-identities.patch` | added | cancel races, checked identities |
| `patches/0011-explicit-view-returns.patch` | added | explicit view returns |
| `patches/0012-loop-range-guards.patch` | added | loop range guards |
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
| `tests/ln_sort_differential.py` | added | test suite or oracle |
| `tests/ln_sort_probe.blood` | added | test suite or oracle |
| `tests/number_theory_differential.py` | added | test suite or oracle |
| `tests/number_theory_probe.blood` | added | test suite or oracle |
| `tests/range_guard_fuzz.py` | added | test suite or oracle |
| `tests/real_root_certificates.py` | modified | test suite or oracle |
| `tests/square_free_inequality.py` | added | test suite or oracle |
| `tests/symbolic_oracle.py` | modified | test suite or oracle |
| `tests/wasm_parity.mjs` | added | test suite or oracle |
| `tests/word_arithmetic_model.py` | added | test suite or oracle |
| `tools/ai_bench.py` | added | repair benchmark grader |
| `tools/ai_exec.py` | added | bounded execution with diagnostics |
| `tools/code_index.py` | added | incremental index and queries |
| `GPT_HANDOFF.md` | added | this handoff |
| `GPT_HANDOFF.json` | added | this handoff, machine-readable |

# v0.0.3 — code map, audit and optimization

## Scope and evidence

Reviewed the Enhanced-Blood native evaluator, polynomial calculus, linear solver and certificate verifier, CLI/protocol, native tests and differential tests, patch series, build/test scripts, benchmark harnesses and AI inspector. Added a compiler-authoritative dependency graph, local HTML viewer and focused JSON retrieval. All new Python source was parsed; Bash scripts passed syntax checks; generated HTML embedded valid JSON and its JavaScript passed node --check. Compiler checking and linting of packages/exact passed with zero findings.

Upstream Blood baseline contains 7,812 tracked files, including 6,553 Blood source files. The native compiler successfully enumerated 223,320 definitions (125,243 functions, 41,850 tests, remaining types/constants/impls/etc.) in 5,967 source files. This is an index of what the compiler exposes, not a proof of correctness or coverage of every tracked file. A complete native dependency/hotspot/smell scan over compiler/std/pkg was killed (exit 137); full std lint timed out after 120 seconds (exit 124). Lint for the changed upstream arithmetic/rational source completed with zero findings. Full self-hosted compiler verification remains outstanding. No claim is made that every upstream definition has been manually reviewed or optimized.

## Findings and remediation

| Finding | Remediation |
|---|---|
| Repeated rational numerator/denominator access constructed temporary BigInts in hot size checks | Added Rational.bit_lengths to the upstream rational package, tested against canonical BigInt values and directly verified zero allocations. Reused it for input bounds and integer exponents. |
| Certificate verification cloned values just to validate size | Replaced with read-only check_bound. |
| Dense arithmetic paths processed exact zero terms, even for sparse matrices | Skip zero products/row updates, skip unit pivot division, explicitly zero eliminated entry. All arithmetic remains exact. |
| Differentiation skipped validating dropped coefficients and overallocated output | Validate all bounded input coefficients; reserve exact output length. |
| Arithmetic errors could mask malformed trailing syntax | Recheck grammar on division-by-zero/non-integer exponent/overflow before reporting math failure; valid expressions still use one traversal. Resource limits can terminate before complete syntax analysis. |
| AI inspector spawned one process per source file | Batch native outlines in one compiler query; group by file. |
| No symbol-level relationship map | Native compiler direct reverse-use API queried in batches, provides deterministic directional graph, file/module dependencies, hotspots, explicit coverage and focused snapshot queries. |

## Validation

- 5/5 native exact tests; 500/500 expression oracle cases, 15/15 boundary/status cases, 600/600 polynomial cases, 300/300 certificates (25 unique, 146 affine, 129 inconsistent), 10/10 JSON cases, and 14/14 maximum-size/limit cases. Total 1,439 external mathematical/JSON cases.
- Upstream BigInt 56/56 in prior milestone (patch unchanged); rational package 21/21 after adding zero-allocation accessor test.
- Code map compiler query coverage 236/236 project/dependency target definitions, 902 directed edges, known exact call links, no unresolved selected targets; contract verifies endpoints, edge uniqueness, tests, module dependency, focus and HTML.
- Upstream edited files lint: 0 findings. Native exact code lint: 0 findings.
- Python source syntax verified; shell syntax and generated JavaScript syntax verified.

## Measured exact library changes

Identical native benchmark source built against v0.0.2 and v0.0.3, released Blood compiler, same patched standard-library store, Linux x86-64 Intel Xeon Platinum 8573C, affinity CPU 8. Three processes per version interleaved ABBA; nine observations per workload/process (27 observations per version). Medians shown; 12x12 linear workload includes solving and certificate verification. Benchmark checksum parity passed; full result correctness is established separately by the independent differential suite. Shared environment may introduce noise.

| Workload | Baseline ns/op | Improved ns/op | Speedup | Heap allocations/op before → after |
|---|---:|---:|---:|---:|
| Rational small | 868.9 | 721.3 | 1.205x | 31 → 1 |
| Rational large | 2744.7 | 2100.1 | 1.307x | 70 → 30 |
| Linear sparse | 104972.1 | 14836.1 | 7.075x | 4738 → 4 |
| Linear dense | 605388.0 | 378485.0 | 1.600x | 16862 → 4 |

Raw CSVs under benchmarks/results; benchmark-exact.sh reproduces the comparison in isolated worktrees (requires the baseline commit and submodule access). Numbers are targeted workloads, not universal guarantees. Prior dyadic BigInt performance results are unchanged.

## Outstanding

Whole-upstream hotspot/lint analysis and compiler rebuild remain blocked by execution limits; typechecking and test coverage are targeted. Compiler's reverse API cannot provide every runtime edge, and a large project map may be expensive. The full native code map can be extended in a future compiler release to export the already constructed graph directly rather than batching reverse queries. Symbolic radicals, general functions, ODEs/PDEs and proof search remain later work. No system can generally guarantee bug-free code or exact answers for every mathematical problem.

Map timing: 3.67 seconds for explicitly scoped project plus rational package; 5.00 seconds for default project discovery including initial standard-library outline filtering. Both yielded 236 selected definitions and 902 edges, with no unresolved targets. A one-hop focus of exact.solve_linear produced 16 definitions and 33 edges in 89 ms including process start. During simultaneous broad upstream analysis the same map took 41.4 seconds, showing shared resource contention matters. These are observed elapsed times, not latency guarantees.

## Resumable analysis command

The source audit helper completed all 12 selected exact/rational Blood source-file lint checks with zero findings. To split a larger upstream audit into bounded, reproducible batches instead of a single huge compiler query:

~~~sh
python3 scripts/audit-source.py
python3 scripts/audit-source.py --root upstream --scope compiler std pkg apps bench docs --batch-size 16 --timeout 120 --max-batches 20
# Repeat the same command with --resume on an unchanged workspace.
~~~

Reports explicitly count completed source files, failed/time-limited batches, findings, and total selected files. A resume fingerprint covers all selected source contents, the compiler version and std-store path; do not resume if outside-scope dependencies or toolchain contents changed. Lintable Blood files are inventoried, not manifests or other languages. A complete lint audit is not a comprehensive proof or performance audit.

Follow-up arithmetic audit: all 9 source files selected from std/bigint.blood, std/bigint/, std/bigint_tests.blood and pkg/rational completed. The compiler reported 5 warnings and 9 advice items, all test-only clone/loop-copy findings in the original BigInt division/bitwise test code, with no errors. These did not identify production runtime bugs; recorded rather than changing ownership-sensitive test fixtures without separate validation. All 12 exact/rational project source files completed with zero findings. Fresh Git checkout at the v0.0.3 commit applied both patches and passed the full test script, map contract, source audit and batched AI inspector.

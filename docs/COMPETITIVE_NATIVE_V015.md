# Competitive native milestone v0.0.15 (draft)

This milestone extends draft v0.0.14. It does not claim to finish the programming
language or guarantee that any language beats any other for every problem.
Production reduction semantics and the portable target remain unchanged.

## Previously measured, not new v0.0.15 results

PR #5 head 5c9fea1582e3172508250032289f87baccee4e82 passed its native quality
scorecard (Actions run 52883632765). Every execution checked 96,528 output
integers. Enhanced compiler results relative to the best tested optimized C:

| Workload | Speedup vs best tested C |
|---|---:|
| Row sum, width 4 generic | 1.169x |
| Row sum, width 4 explicit specialization | 3.59x |
| Row sum, width 8 generic | 0.997x |
| Row sums, widths 16/64/256/4096 | 0.666/0.672/0.555/0.644x |
| Random uint32 sort, 256/16384 elements | 2.038/1.411x |
| Presorted/duplicate/reverse, 16384 | 0.733/0.898/0.930x |

Fresh-database compilation of the generic native fixture was 11.79 s and
2,076,732 KiB peak single-process RSS; GCC reported 0.100 s and 34,664 KiB.
The Blood executable was 174,496 bytes versus GCC's 20,600. These are observed
single runs, not aggregate worker memory or general language rankings. Real
GPU execution was not available. Native portability of the preceding PR #4 was
validated on Linux x86-64/ARM64, Windows x86-64 and macOS ARM64.

## New work and acceptance criteria

- The four-accumulator unrolled row reduction from the first v0.0.15 commit is rejected. Its experimental patch is archived under `benchmarks/quality/rejected/`, outside the applied series; it is not a public production API.
- Patch 0024 tests iteration over the checked monotone-sort suffix instead of repeated scalar index access. The initial three-load unordered exit, ordering, reversal, and generic comparison semantics remain. The production baseline is measured separately; regressions must not be promoted.
- Native scorecard compares portable and explicit host-native Blood builds
  (BLOOD_CPU=native). Upstream default x86 target is x86-64-v3, not the host's
  complete feature set. Native-target artifacts are not portable by assumption.
  The scorecard compares the host-native candidate independently with each C
  comparator, checks every result and preserves all timings, binary sizes,
  compile wall times, and peak RSS. Only promote after repeated same-host wins.
- Patch 0023 adds exact signed int8 batched matrix contraction A * transpose(B),
  with padded row strides and i64 output. The absolute sum bound is
  k * 16384 <= INT64_MAX. The checked API reuses the proven integer dot core; it
  does not claim quantization is exact. GPU tile shares input rows across output
  lanes and safely handles nonmultiples of 8 and the zero-contraction case.
  CPU tiled model checks 42 shapes against Python integers (including >i32
  accumulation and output sentinel padding). A physical OpenCL GPU is a separate
  required test; no CPU fallback counts. A deterministic native Blood probe compares ten fixed shapes, including padding, to exactly the same Python oracle. The manual isolated GPU workflow uses this reference and performs all 42 physical-device checks.
- Incremental benchmark compiles 16 source helpers with isolated DB and cache
  roots, with the native object cache disabled and enabled. It records startup
  median, initial build, two unchanged rebuilds, body edit, signature edit,
  added/deleted file and revert. Every new executable is run and checked. It also rejects an unresolved reference after source deletion and collects phase traces on the enhanced compiler.
  This establishes a measured baseline for a compiler startup/latency redesign;
  it is not itself a rewrite of compiler internals.
- Production non-regression floor: the same compiler, same host, 14 full-output
  workloads, seven paired samples. Fail if a case is >15% slower in median AND
  in at least 80% of paired samples; record gate and raw evidence. This conservative
  noise tolerance is not the aspirational C parity criterion. Existing parity
  switch remains strict. Experimental API and host-target variants are reported
  but do not change the default path without a separate promotion decision.
- The ordinary project test entry point includes the new native tests and
  CPU model/quality contracts.

## First v0.0.15 screening results (released compiler)

Actions run 52886052073, commit fa9265b6734cc82ed79fbd8b4df7c2fb76429c4f.
All 96,528 values per execution matched; the production non-regression gate
passed across all 14 cases. On this host:

| Case | Portable generic vs best C | Host-native generic vs best C | Unrolled vs best C |
|---|---:|---:|---:|
| width 4 | 1.056x | 1.073x | not applicable |
| width 8 | 0.714x | 0.719x | not applicable |
| width 16 | 0.667x | 0.668x | 0.397x |
| width 64 | 0.836x | 0.843x | 0.226x |
| width 256 | 0.971x | 1.023x | 0.239x |
| width 4096 | 0.948x | 0.984x | 0.245x |

The width-four specialization reached 2.575x best tested C. Random sort reached
1.621x/1.566x C (256/16384); ordered sorting still lost. Unrolled was markedly
slower, so do not ship it. CPU target native improves some cases but not others;
keep the portable default. Timing varies across runner hardware.

The released compiler startup median was about 2.4 ms. Persistent DB warm
rebuilds were 212 ms (object cache off) and 187 ms (on). Fresh DB initial
builds were 11.50 s and 7.89 s respectively; these sequential observations
may include warmed OS files, so not an isolated object-cache speedup.
Body edit 244 ms, signature edit 267–272 ms, file addition 5.84–5.92 s,
deletion 5.64–5.70 s, revert 285–286 ms. Every executable returned the
independently expected value. The meaningful latency target is now file-set
edits and fresh dependency discovery, not an unmeasured compiler startup
rewrite. Peak compiler RSS is still above 2 GiB in fresh/file-set rebuilds.

## Exact matrix optimization

The integer Faddeev-LeVerrier path now computes only the final trace
`sum_i sum_j B[i,j]*M[j,i]`, not the whole final matrix. Earlier iterations
and rational fallback are untouched. This avoids at most n^3-n^2 dense
BigInt products and n^2 intermediate BigInt slots at that step, without
changing the exact coefficient or adjugate. Independent Python model
verified 78 matrices at dimensions 4–16, including singular matrices,
by rational determinant evaluations and adjugate identity. Dense-model
operation count saved 101,868 products over these fixtures; that number
is not a measured native speedup. Native solver test includes a known
16-by-16 rational diagonal matrix and the previous 60 rational comparisons.
The dedicated CI job compares full solver JSON of the previous and new
implementations, and records measured end-to-end wall time.

## Run

```sh
bash scripts/apply-patches.sh
python3 tests/quality_gate_contract.py
python3 tests/faddeev_trace_model.py
python3 tests/gpu_gemm_exact.py --model-only
clang -x cl -cl-std=CL1.2 -Wall -Wextra -Werror -fsyntax-only gpu/gemm_exact_bt.cl
python3 benchmarks/quality/incremental.py --out build/quality/incremental-local
python3 benchmarks/quality/build_native.py --label enhanced --out build/quality/local
# Real GPU only, requires pyopencl + numpy + device ICD:
bash scripts/build-probe.sh upstream benchmarks/gpu_gemm_probe.blood gpugemmproof "$PWD/build/gpu-gemm" blas
python3 tests/gpu_gemm_exact.py --blood "$PWD/build/gpu-gemm"
```

CI: quality-scorecard jobs publish release and enhanced native and incremental
JSON. On merge the production non-regression check runs on main; repository
branch-protection rules are not changed by this PR.

## Remaining work

Use incremental timings and compiler phase traces to identify actual hot phases
before changing core cache semantics. Measure aggregate RSS and executable
section sizes, and then choose memory/binary optimizations based on the data.
Expand exact solver coverage with independent algebraic or interval certificates,
not unsupported claims about decision problems. Compare additional algorithms
and languages under identical correctness and resource constraints. Validate
GPU kernels on actual GPUs and measure transfers separately. Finish all
cross-platform and bootstrap gates before promoting these candidates.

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

- Patch 0022 adds a four-accumulator exact u32 row reduction, an opt-in API.
  All terms are nonnegative; each accumulator and every combination is bounded
  by the validated total. No overflow or shape checks may be discarded.
  The generic production implementation is untouched. Native tests check tails,
  maxima, output padding, empty shapes and validation-before-write.
- Native scorecard compares portable and explicit host-native Blood builds
  (BLOOD_CPU=native). Upstream default x86 target is x86-64-v3, not the host's
  complete feature set. Native-target artifacts are not portable by assumption.
  The scorecard compares the unrolled candidate independently with each C
  comparator, checks every result and preserves all timings, binary sizes,
  compile wall times, and peak RSS. Only promote after repeated same-host wins.
- Patch 0023 adds exact signed int8 batched matrix contraction A * transpose(B),
  with padded row strides and i64 output. The absolute sum bound is
  k * 16384 <= INT64_MAX. The checked API reuses the proven integer dot core; it
  does not claim quantization is exact. GPU tile shares input rows across output
  lanes and safely handles nonmultiples of 8 and the zero-contraction case.
  CPU tiled model checks 42 shapes against Python integers (including >i32
  accumulation and output sentinel padding). A physical OpenCL GPU is a separate
  required test; no CPU fallback counts.
- Incremental benchmark compiles 16 source helpers with isolated DB and cache
  roots, with the native object cache disabled and enabled. It records startup
  median, initial build, two unchanged rebuilds, body edit, signature edit,
  added/deleted file and revert. Every new executable is run and checked.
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

## Run

```sh
bash scripts/apply-patches.sh
python3 tests/quality_gate_contract.py
python3 tests/gpu_gemm_exact.py --model-only
clang -x cl -cl-std=CL1.2 -Wall -Wextra -Werror -fsyntax-only gpu/gemm_exact_bt.cl
python3 benchmarks/quality/incremental.py --out build/quality/incremental-local
python3 benchmarks/quality/build_native.py --label enhanced --out build/quality/local
# Real GPU only, requires pyopencl + numpy + device ICD:
python3 tests/gpu_gemm_exact.py
```

CI: quality-scorecard jobs publish release and enhanced native and incremental
JSON. On merge the production non-regression check runs on main; repository
branch-protection rules are not changed by this PR.

## Remaining work

Use incremental timings and compiler profiles to identify actual hot phases
before changing core cache semantics. Measure aggregate RSS and executable
section sizes, and then choose memory/binary optimizations based on the data.
Expand exact solver coverage with independent algebraic or interval certificates,
not unsupported claims about decision problems. Compare additional algorithms
and languages under identical correctness and resource constraints. Validate
GPU kernels on actual GPUs and measure transfers separately. Finish all
cross-platform and bootstrap gates before promoting these candidates.

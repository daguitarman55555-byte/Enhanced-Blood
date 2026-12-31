# Next milestone: independent development checkpoint

Base: Claude PR #1 at `5a11e69`. Main is unchanged. This branch integrates only the separately validated exact int8 and code-index improvements; the parallel packed GEMM/static tiny-loop experiment remains separate until benchmark and self-hosted checks finish.

## Confirmed separately
- Exact i8 dot and row-parallel GEMV: workflow [52870572755](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52870572755), 5/5 native tests including 140 Python-generated dot assertions. The initial run refused one test due to the test helper's unit result type; corrected at `215020d`.
- On that Linux x86-64 four-vCPU runner, best of nine: for 4096 x 4096, checked scalar 8,855,904 ns, exact blocked serial 849,782 ns, row parallel 518,386 ns. These are not cross-language results. Each row was checked against the scalar reference.
- Code-index v2: workflow [52870805732](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52870805732) passed a deterministic cache model and existing real-compiler six-edit, eight bounded-execution and eight AI-task contract. Default full caller refresh on any change; unchanged sources reuse edges. Heuristic invalidation now explicit opt-in. Rebuild old v1 snapshots.

## Remaining
- Integrated full suite and fair same-host C comparison: workflow in this branch. No release claim until integrated tests pass.
- Independent three-stage rebuild of Claude base: [52869309173](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52869309173).
- Experimental parallel B packing and statically tiny-loop bypass: [52869949793](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52869949793).
- Dynamic tiny-loop FFT overhead, signed counters, closure borrowing gap, Windows/macOS/ARM64, GPU and full tensor inference remain open.
- Exact quantized contraction is exact for the supplied integers, not the original real-valued model. No universal best language or solver claim.


## Evidence update

- Integrated int8 and index candidate `7fcb6a6` passed [52871271535](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52871271535): 37 solver tests, 553 upstream selected tests, all external suites, 140 Python int8 dot assertions, and 2,391 checked-loop cases including 1,637 traps. Code map: 473 definitions, 2,295 valid edges. 40,003 logarithms had worst error 0.5018 ulp.
- Equivalent same-host C serial baseline, median of five processes (best of nine in each), 4,096 x 4,096: Blood checked 7,873,209 ns; blocked serial 592,316 ns; row parallel 304,160 ns; C serial 290,649 ns. Blood parallel is ~25.9x faster than its checked reference, but its serial is ~2x slower than C serial. Parallel versus serial is not equal-thread competition.
- Rational polynomial resultant and discriminant from `67c3f66` passed [52872103576](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52872103576): 39/39 exact native tests, 270 independent Python cases, 0 lint findings. The first run lacked the patched std store; fixed the workflow and reran. Integrated here and added to normal test script; combined run required.
- Explicit SDOT SIMD experiment `fe7efd1` passed [52872301097](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52872301097) but was slower than the automatically vectorized blocked kernel on all measured shapes. Do not promote.
- Experimental packing/tiny range patch built both baseline and candidate; 10/10 BLAS tests with released compiler and 16/17 targeted tests with built compiler passed. The remaining test explicitly requires Clang 23 on Linux and refused missing judge (runner only LLVM 19). Full paired optimization gate stopped; no promotion. Separate packing-only benchmark is staged.
- Review: draft [PR #2](https://github.com/daguitarman55555-byte/Enhanced-Blood/pull/2), stacked on Claude's branch; [PR #1](https://github.com/daguitarman55555-byte/Enhanced-Blood/pull/1) has handoff. No change to main.

# v0.0.16 candidate: quality, exactness and performance

Status: experimental draft, not a release. No claim of universal superiority
or of a 100 ms edit rebuild. Baseline is PR #6 at 86d3b77b.

## Confirmed baseline and root cause

PR #6 latest quality run 52887214462: native, incremental and index jobs passed.
The exact-matrix measurement failed because it used the released standard
library, not the patched standard library providing the new gcd function.
The independent standard test job 52887220633 passed. This candidate constructs
a patched standard store for the matrix comparison.

Enhanced compiler trace artifact 18298971601, enabled object-cache profile:
cold 12.014 s; warm no-change 266–268 ms; add 9.312 s; delete 9.090 s.
GNU time peak RSS: cold 1,993,120 KiB; add 2,187,228 KiB; delete 2,143,040 KiB.
The full-stage fallback took 7.616/7.649 s for add/delete, including binding
3.894/3.867 s, import 1.482/1.586 s, parse 1.439/1.411 s. These are inclusive
trace phases, not additive independent times. Checkout publish cost 478/492 ms.
The full fallback, not just catalog allocation, must be eliminated safely to
reach the 100 ms target. Prior runs on other hosts are not controlled comparisons.

## Changes and acceptance criteria

* Patch 0025: parallel exact i8 GEMM across disjoint output chunks, including
  one-row inference, arbitrary validated strides and untouched output padding.
  Model: 980 partitions and 128 exact contractions. Native correctness and
  OpenBLAS comparison pending. OpenBLAS float64 represents every integer
  product/sum for these bounded fixtures exactly; conversion separately measured.
* Patch 0026: reuse one allocation for checkout catalog assembly. Local
  survivors and newly born declarations are sorted before the mounted base
  suffix, in the same pre-sort order as the old algorithm. Model: 5000 layouts.
  The compiler's full native build and incremental correctness gate are required.
  Does not remove the full-stage fallback.
* Patches 0027/0028: opt-in SIMD exact u32 row reduction and sorted-array
  detection/reversal. Scalar/generic production defaults remain in effect.
  Independent models: 39 reduction cases, 2121 sort cases. Native comparisons
  must demonstrate equality and real wins before default promotion.
* Generalized CRT: signed residues, positive moduli, 4096-bit per-input
  bound, independently checkable Bezout/gcd/lcm and canonical-class certificates
  or mathematical inconsistency certificates. Native tests and Python oracle
  are required. This is a new supported domain, not a universal solver.
* Seven-language measurement: Blood, C (GCC/Clang), C++, Rust, Zig, Julia,
  Python. Identical input fixtures, full result comparison (96,528 values per
  execution), separate compile/process/kernel timing; library sorts are
  implementation baselines. GCC, C++ and Python have passed locally; remaining
  toolchains must pass on CI. No Blood speedup numbers are inferred.
* ELF size inspection plus optional debug-stripped copy: validate full outputs,
  never modify original. Local C++ fixture 25,832 to 25,680 bytes; Blood size
  result pending. Debug/source diagnostics are not certified for the stripped
  copy; not the default distribution.
* Native portability gate re-enabled on this draft (native ARM Linux, macOS,
  Windows, and strict LLVM x86 Linux; ordinary quality on x86 Linux). CI is
  required; no unsupported targets silently counted.
* Existing exact GPU OpenCL implementation has model and syntax validation.
  Real GPU execution/performance remains pending a native GPU runner; no
  extrapolation from CPU or OpenCL compile-only measurements.

New candidates require native confirmation. Keep main unchanged. Before
promoting: compare same-host candidates, preserve exact output/error behavior,
collect cross-platform outcomes, and fix failures rather than skipping them.

### Isolated workspace profile

A separate benchmark now builds an immutable patched standard store once and
measures a small application outside the upstream compiler/stdlib source tree.
It keeps independent object-cache profiles, fresh persistent databases, full
output verification and deleted-reference rejection. Standard-store preparation
is not counted as application build latency; report it separately from the
source-tree build. This tests whether mounting the prebuilt standard library
avoids the expensive full-source fallback without changing compiler semantics.

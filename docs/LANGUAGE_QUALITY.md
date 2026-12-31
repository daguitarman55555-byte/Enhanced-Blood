# Enhanced Blood language-quality scorecard

The target remains faster than optimized C, ideally by a large margin, while making Blood more useful and efficient across many independently measured dimensions. The aspirational goal is that Blood is the compelling default, not a universal superiority claim.
This is a multi-objective program, not one weighted ranking. No dimension can conceal a regression
in another. Comparisons require equivalent inputs and outputs, safety semantics, compiler flags,
hardware and concurrency. Report every workload, including losses.

| Dimension | Evidence / measurement | Acceptance direction |
| --- | --- | --- |
| Exact arithmetic | independent Python integer/rational oracles, certified solver output | zero mismatches; explicit unsupported answers |
| Native throughput | per-shape median versus faster of GCC and Clang | aim >=1.0x; report every miss |
| Peak memory | per-process RSS measured by a fresh GNU time launcher | reduce; no claim about aggregate worker memory |
| Build latency | elapsed build with fresh Blood DB, observed OS cache | lower, measure repeat builds separately later |
| Binary size | executable bytes | reduce without stripping necessary capabilities |
| API code size | source bytes and lines | descriptive; not a proxy for correctness |
| Safety | range-guard fuzz, checked numeric and ownership tests | zero differences, no skipped required tests |
| Diagnostics | debug planted-fault benchmark (line, values, cause, output bytes) | locate more faults with less output |
| AI query speed | persistent batch index, unchanged single-query output | increase throughput, independently verify responses |
| AI repair | frozen hidden-test tasks, reference/start self-check | model scores only with a matched real model experiment |
| Portability | real native jobs for each architecture and GPU | no emulation substituted for native evidence |
| Reproducibility | byte-equivalent stage-2/stage-3 compiler builds | maintain |
| Developer workflow | incremental build/test/index wall times | reduce after measuring baseline |

## New native measurement

`benchmarks/quality/native.blood` and `native.c` run six sizes of exact full-range u32 row
reductions and eight uint32 sorting cases (random, duplicate-heavy, presorted, reversed; two sizes).
The C reduction validates the shape and proves the same overflow bound; the C sort uses radix sorting
and an already sorted fast path, not a deliberately slow quadratic reference. GCC and Clang use
-O3 -march=native; the Blood compiler uses its native build defaults. This is not the strongest
possible C implementation, and the boundary guarantees of general Blood code are not represented by
this benchmark. No claim that source lengths are semantically equivalent or that smaller is better.

The Python harness checks all 96,528 output integers per execution against an independent oracle.
Each executable runs seven interleaved processes, each reporting nine calls per workload. It records
sample timings, per-case medians, per-case ratio to the faster C compiler, process wall time (includes
serialization), peak RSS (maximum individual process via a fresh GNU time launcher; null if unavailable), binary bytes, compile command/version and
observed build time. Compile-time samples are descriptive single builds with a fresh Blood database,
not cold-machine reproducibility claims. The runtime scorecard can require per-case C parity using `--require-parity` (it writes the report before failing); the exploratory CI records misses without treating them as correctness failures. The runtime scorecard does not certify exact floating point,
concurrency or arbitrary math. C reference and Python verifier passed locally; Blood validation runs
in CI. CI preserves release-screen and enhanced-compiler JSON artifacts separately.

Run on Linux after applying upstream patches and installing verified Blood, GCC and Clang:

~~~sh
python3 benchmarks/quality/build_native.py --label enhanced --out build/quality/enhanced
python3 tests/code_index_batch_contract.py
python3 benchmarks/quality/index_batch.py
~~~

Do not promote a performance candidate solely from this report: inspect small and large workloads,
rerun noisy or unexpected results, and retain checked semantics. The existing LLVM, platform,
exact solver and GPU gates remain independently required. The 10x across all C workloads goal
has not been achieved; even universal parity remains unproven.

## Local batch evidence

Synthetic query workload: 180 mixed queries, five interleaved paired samples each.
502 symbols: 38.76 ms -> 2.69 ms (14.39x).
5,002 symbols: 586.05 ms -> 12.87 ms (45.53x).
20,002 symbols: 2,934.25 ms -> 66.92 ms (43.85x).
Graph construction memory is measured separately with Python allocation tracing, excluded from timings. All outputs equal to the prior single-query algorithm, and 272 valid contract requests passed.
These are local timing observations on synthetic graph snapshots, not a measured full compiler index,
model intelligence score or comparison against another language's tooling.

## Additional experimental optimizations

Patch 0019 specializes the monotonic radix scan after the first strict comparison and removes
per-row slice creation for contiguous four-wide u32 reductions. The previous implementation remains
available in PR #4. These are **candidates** until the same-host paired benchmark and native tests
succeed. The monotonic scan is independently modeled across exhaustive small alphabets and random
word sequences; the width-four branch follows the existing validated matrix-span and overflow proof.

The initial release-screen report used direct wait4 for RSS, which inherited the larger Python
launcher's RSS floor for small binaries. Its RSS results are not valid for ranking. The revised
measurement uses a fresh GNU time launcher and records an unavailable RSS as null instead of
inventing a number. The first release-screen throughput measurements remain informative; the revised
scorecard reruns all cases with the same input oracle. Compact batch lookup stores only one name
entry per symbol and uses qualified-name fallback; this reduces graph-construction allocation
by approximately 54–57% versus the first batch implementation in local paired measurements.

Independent monotonic-scan model completed 379,504 classifications and reversals with zero discrepancies. Native execution and paired performance remain required.

## First paired native candidate results and next revision

On the same host patch 0019 improved four-wide reduction 3.28x, presorted 256/16384 items 1.29x/1.52x,
and reversed 256/16384 items 1.43x/1.71x relative to prior Blood. All full outputs matched.
However width 8 was 0.83x, and random 256-item sorting 0.94x; these misses are not hidden.
Patch 0020 isolates the fixed-width kernels and adds an eight-wide specialization. It remains an
unverified performance candidate. The scorecard adds a stricter comparator: GCC and Clang now each
build both simple and adaptive C radix variants (adaptive detects descending input and skips uniform
byte lanes). The original 15.27x reverse-sort advantage was over the simple comparator, and must not
be extrapolated to adaptive C. Both C variants passed the independent Python oracle locally.
A `--require-no-regression` option rejects greater than 5% per-case slowdowns relative to
`blood-before` after preserving the report; exploratory CI logs the raw ratios for review.

## Regression decision after stronger C screening

Patch 0020 was not accepted as a default dispatch change: paired speed versus prior Blood for width
four was 3.156x, but width eight was 0.754x. With adaptive C, width four was 2.565x C and several
sorting ratios previously above C parity fell below it. All 96,528 output integers per execution
still matched. Patch 0021 restores the exact original generic reduction body, retains four-wide
arithmetic as explicit `blas.row_sums_u32_exact_contiguous4`, and removes the automatic width-eight
experiment. The benchmark builds generic and opt-in Blood executables from equivalent source,
separately, so no generic speed is claimed from the specialized path. Final paired measurement
and native tests of patch 0021 are pending. No source changes touch main.

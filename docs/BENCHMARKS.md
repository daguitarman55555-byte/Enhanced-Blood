# BigInt exponentiation specialization

Measured 2026-12-29 on Linux x86-64, Intel Xeon Platinum 8573C, released Blood 0.0.26 compiler, same pinned upstream source and identical benchmark code. Baseline and patched executables independently built; the only source change between builds was the arithmetic patch. CPU affinity was pinned to logical CPU 8; five processes per executable interleaved ABBA, each giving seven observations per workload. Reported median of 35 per-operation timings. Full compiler rebuild was running in the shared environment during this test; noise remains possible. Raw CSVs included. Machine-local microbenchmark, not a claim about Fieldplay or general compiler speed.

| Magnitude | Exponent | Baseline ns/op | Patched ns/op | Speedup |
|---|---:|---:|---:|---:|
| 2 | 1024 | 369.73 | 42.11 | 8.78x |
| 2^64 | 128 | 2462.22 | 51.45 | 47.85x |
| 2^1024 | 128 | 70123.90 | 145.72 | 481.22x |
| 2 + 3 | 1024 | 697.42 | 714.85 | 0.976x |
| 2^64 + 3 | 128 | 4366.55 | 4219.03 | 1.035x |
| 2^1024 + 3 | 128 | 375465.75 | 380460.37 | 0.987x |

Dense/non-dyadic controls stayed within 3.5% of baseline. An earlier unpinned, noisy run showed a roughly 2x small dense regression; pinned interleaving did not reproduce it. The benchmark checksum measures bit length, not full equality; exact equality is covered separately by the upstream power tests. Do not interpret the large dyadic speedup as a universal speedup.

To reproduce after installing Blood 0.0.26:

```sh
# optional BENCH_CPU=<allowed logical CPU> on Linux
bash scripts/benchmark-pow.sh
```

The script creates and removes an isolated worktree and does not change your checked-out upstream files. Results land in build/benchmarks.

# v0.0.10 kernels

Measured 2026-12-29 on an AMD Ryzen 9 9900X3D (12 cores, AVX-512), Linux x86-64 under WSL 2, Blood 0.0.26
compiler, release builds. Nothing else of ours was running, but a desktop machine is never fully quiet.
Raw data is in `benchmarks/results/`. Reproduce with:

```sh
bash scripts/benchmark-kernels.sh
```

## Matrix products, GFLOP/s (n x n)

| | n | `blas.Ref` (upstream) | `blas.Fast`, 1 thread | `blas.FastPar`, 12 cores | Speedup, 1 thread / parallel |
|---|--:|--:|--:|--:|--:|
| `sgemm` | 16 | 3.44 | 24.2 | - | 7.0x |
| `sgemm` | 64 | 3.60 | 110.7 | - | 31x |
| `sgemm` | 256 | 3.37 | 232.1 | 400.6 | 69x / 119x |
| `sgemm` | 1024 | 0.98 | 278.6 | 1080.3 | 283x / 1098x |
| `dgemm` | 256 | 2.58 | 125.8 | 195.4 | 49x / 76x |
| `dgemm` | 1024 | 1.08 | 140.3 | 594.3 | 130x / 551x |

The very large factors at n = 1024 combine three gains: a cache-friendly order (the old loop strides
through `B`), vector instructions, and threads. `Ref` remains the reference, not a tuned rival.

External comparison: NumPy 2.5.5 with its bundled OpenBLAS on the same CPU, but as a native Windows
process, so scheduling differs. An earlier run gave OpenBLAS 2169 and 819 on 12 threads, so treat the
parallel columns as rough. GFLOP/s at n = 1024:

| | OpenBLAS, 1 thread | `blas.Fast` | OpenBLAS, 12 threads | `blas.FastPar` |
|---|--:|--:|--:|--:|
| `sgemm` | 305 | 279 (91%) | 1552 | 1080 (70%) |
| `dgemm` | 121 | 140 (116%) | 700 | 594 (85%) |

`FastPar` packs `B` on one thread and starts workers once per block; that is the known gap.
`Fast` below 1,000 multiplications uses the loops of `Ref`, so n = 8 is unchanged.

## Large integers, patched against pinned upstream

Median of five alternating runs pinned to one core; both builds must report equal checksums.

| 64-bit limbs | multiply | square | divide | to decimal | parse |
|--:|--:|--:|--:|--:|--:|
| 8 | 0.96x | 0.94x | 0.93x | 0.94x | 0.99x |
| 60 | 1.16x | 0.97x | 1.04x | 1.56x | 1.00x |
| 400 | 1.12x | 0.98x | 1.44x | 3.95x | 0.99x |
| 1,600 | 1.52x | 1.45x | 2.22x | 6.21x | 1.37x |
| 6,400 | 1.49x | 1.44x | 4.25x | 9.02x | 2.24x |

Eight-limb operands are 1-7% slower (about 5-10 ns). An earlier run on the same machine measured up to
4.1x for multiplying and squaring 50,000 limbs.

The v0.0.2 power benchmark reproduces here: 9.7x, 55.5x and 420x for powers of two; dense controls
0.94x, 1.00x and 1.00x.

## Exact solver

| Real roots of | v0.0.5 | v0.0.10 |
|---|--:|--:|
| Wilkinson, degree 40 | 332 ms | 30 ms |
| Wilkinson, degree 64 | `RESOURCE_LIMIT` | 108 ms |
| Chebyshev, degree 64 | 585 ms | 15 ms |
| random, degree 64 | `RESOURCE_LIMIT` | 257 ms |

Times include process start.

## Rejected experiments

- One crossover to the number-theoretic transform at 1,200 limbs: 0.75-0.83x near 1,700 limbs.
- Recursive decimal parsing from 3,000 digits: 0.75-0.88x at 200-400 limbs. From 8,000: 0.92x at 600.
- AVX-512 tile for results under 12 rows or one tile width: 0.58x for `sgemm` at n = 16.

## Greatest common divisor and rationals (patch 0007)

Best of 25 (gcd) or 40 (rational) runs, old and new interleaved, on a busy machine: differences of a few percent are noise.

| `gcd`, 64-bit limbs | `pkg/rational` before | `BigInt.gcd` |
| --: | --: | --: |
| 1 | 29 ns | 31 ns |
| 8 | 838 ns | 745 ns |
| 64 | 13.5 us | 9.1 us |
| 256 | 156 us | 74.6 us |
| 1,024 | 2.19 ms | 0.99 ms |
| 8,192 | 132 ms | 39 ms |

Adding a small rational to a two-limb one went from 64 to 32 ns and a 64-limb product from 31.0 to 21.8 us. One-limb gcd is about
2 ns slower. `std.u64.pow_mod` with a 64-bit exponent takes about 280 ns, against 1,310 ns by repeated `mul_mod`.

## Integer sort and `ln` (patch 0009)

`benchmarks/sort_ln.blood`, one core of a busy machine, best of 5 (sort) and 7 (`ln`) rounds, the slower of two runs. Random items, nanoseconds per item:

| `Vec.sort`, items | `u64` before | after | `i32` before | after | `u8` before | after |
| --: | --: | --: | --: | --: | --: | --: |
| 100 | 7.9 | 2.4 | 8.0 | 2.5 | 8.0 | 7.3 |
| 10,000 | 19.4 | 1.6 | 18.9 | 1.6 | 17.7 | 0.30 |
| 1,000,000 | 50.0 | 5.8 | 42.9 | 2.3 | 38.0 | 0.25 |

`f64.ln` over [1, 2): 4.70 ns before, 2.92 after, with a largest error of 0.502 instead of 1.02 ulp. Floats and types with their own `Ord` sort as before.
Already sorted `u64` lists of 33 to 128 items were up to 0.5 ns per item slower in the author's measurement.

## Failure reports (patch 0009)

`benchmarks/debug/bench.py`: one planted bug in each of 37 programs, 139 runs over the engines. "Before" is the released compiler.

| | Before | After |
| --- | --: | --: |
| Exact failing line | 76 of 139 | 137 of 139 |
| Column | 0 | 134 of 139 |
| Compared values | 63 of 115 | 106 of 115 |
| Where a returned error was raised | 0 of 8 | 8 of 8 |
| Text, all runs | 68,602 B | 55,202 B |
| JSON, all runs | 270,765 B | 166,260 B |
| Bug elsewhere than the failing line: named as first suspect | 0 of 112 | 44 of 112 |

Suspects are printed in 66 of those 112 runs. On the 55 runs held out from tuning the first suspect is right in 20, of 24 with suspects.
A failing run takes about 0.2 to 0.4 s longer; passing tests and compiled programs do not change. The two missing lines are crashes inside C under `--release`.

## Loops with checked indexes (patch 0012)

`benchmarks/loop_ranges.blood`, one core of a busy machine, best of 15 rounds, the slower of two runs. Both sides are self-built compilers with
Clang 23.1.8; the only difference is patch 0012. Picoseconds per inner step, equal results:

| Inner steps | Heat, before | after | FFT pass, before | after | Row sums, before | after |
| --: | --: | --: | --: | --: | --: | --: |
| 4 | 735 | 691 | 1,133 | **1,423** | 262 | 179 |
| 8 | 652 | 381 | 951 | 778 | 217 | 169 |
| 16 | 606 | 286 | 1,050 | 539 | 204 | 123 |
| 32 | 584 | 208 | 904 | 418 | 200 | 109 |
| 256 | 577 | 191 | 904 | 356 | 217 | 158 |
| 4,096 | 559 | 194 | 874 | 340 | 197 | 186 |

Loops of only a few steps can lose: the FFT pass at 4 steps is 26% slower, because the range test runs at every entry. The patch's author measured
5 to 17% on whole programs made of such loops, and programs 3 to 8% larger. By the author's measurement the 1000 by 1000 heat step now equals C
(10.1 ms each, 27.9 before) and an FFT of 65,536 points is within 5% of it.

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

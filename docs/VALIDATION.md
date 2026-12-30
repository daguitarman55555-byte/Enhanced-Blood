# Milestone 0.0.10 validation

Run date: 2026-12-29. Ubuntu 24.04 under WSL 2, AMD Ryzen 9 9900X3D, 31 GB, Clang 18.1.3, Blood 0.0.26.

## From a clean checkout

With patches 0001 to 0011, on 2026-12-30 with Clang 23.1.8 and the released compiler: 37 of 37 native `packages/exact` tests, 549 of 549 tests of the
changed upstream parts, and all 22 external suites passed. The same run with the self-built stage 3 as compiler
passes too, with the four tests of newly accepted programs on both engines.
The list below is from before the merge.

`bash scripts/test-enhanced-toolchain.sh` builds a new std store from the patched source (390 files) and runs, with that store:

- 24 of 24 native tests of `packages/exact`; 357 of 357 native tests of the changed upstream parts (`blas`, `sync`, `bigint`, `rational`).
- 515 rational, 900 polynomial and linear, 10 JSON, 23 boundary, 552 division/GCD/fraction, 229 quadratic and 211 real-root checks.
- 150 square-free factorizations and 600 inequalities; 200 factorizations, 126 complex-root isolations, 224 matrices, 200 limits; about 6,800 symbolic values, 19 antiderivatives and 375 enclosures. The oracles are Python `fractions`, `decimal` and integers, written apart from the Blood code.
- 1,782 large-integer results against Python; 14 further seeds outside the script also passed.
- `--batch` against single runs: 3,972 commands, same bytes.
- Code map, incremental index (six edits, equal to a fresh build), bounded execution, eight benchmark tasks, audit checkpoint.

## Self-hosted compiler

All five patches, `BLOOD_OBJ_CACHE=0`, a new database per stage:

| Stage | Built by | Time | Peak memory |
| --- | --- | --: | --: |
| 1 | released 0.0.26 | 65.0 s | 8.56 GiB |
| 2 | stage 1 | 68.3 s | 8.29 GiB |
| 3 | stage 2 | 68.7 s | 8.30 GiB |

All three files have SHA-256 `0474252fee01e1fc6173225a0782970197b3e35bb686b08aaab7654aefc54b78`. Reproduced on one machine only.

```sh
cd upstream
export BLOOD_OBJ_CACHE=0
blood build blood.drive.main --db /tmp/db1 -o ../build/s1
../build/s1 build blood.drive.main --db /tmp/db2 -o ../build/s2
../build/s2 build blood.drive.main --db /tmp/db3 -o ../build/s3
sha256sum ../build/s1 ../build/s2 ../build/s3
```

### With the compiler patches (2026-12-30)

Patches 0001 to 0011, Clang 23.1.8:

| Stage | Built by | Time | Peak memory | SHA-256 |
| --- | --- | --: | --: | --- |
| 1 | released 0.0.26 | 73.4 s | 8.46 GiB | `94157347e979...` |
| 2 | stage 1 | 82.5 s | 8.30 GiB | `d5897f30429d434512f9549f446ac6b0b244a987944de45e6fd765be8994660c` |
| 3 | stage 2 | 77.8 s | 8.44 GiB | the same as stage 2 |

Stage 1 differs because the released compiler built it. Other programs were running, so the times are no comparison with the table above.
GitHub Actions run 52834396251 also built identical stages 2 and 3 from patches 0001 to 0008, on another machine with LLVM 19.

| Suite, run with stage 3 | Run | Failed | Cause |
| --- | --: | --: | --- |
| `std` | 5,616 | 2 | `CStr` timeouts, also on pristine upstream |
| `pkg` | 14,075 | 1 | `quic.live ... MAX_STREAMS` is flaky: earlier, 1 of 6 failed patched and 2 of 6 pristine |
| `compiler` | 19,123 (12 skipped) | 17 | see below |

Of the 17: six also fail on pristine upstream (`resolve_elf_lld`, C23 `#embed`, `darwin shim` aliases, `allow_ffi` confinement, `musl c_sources`, and a
stack overflow in `flat chains`); eight exceeded 30 s on the busy machine and pass with a limit of 100 s; three test files still expected the old
`--json` or a hidden borrow, were corrected, and pass. The whole suite was not run again after those three corrections, which touch tests only. `blood check` of the whole workspace with stage 3 (apps, tools and benchmarks
included) reports no problem.

Stage 3 then linted, checked and tested the tree; see [the audit](AUDIT_010.md) for the failures it shares with pristine upstream.

## WebAssembly

`exact` built for `wasm32-wasi` answers the 3,972 recorded commands with the same bytes as the native build (Node 26 on Windows):

```sh
blood build exact.main --target wasm32-wasi -o "$PWD/build/exact.wasm"
python3 tests/batch_cases.py build/exact build/cases.json
node --no-warnings tests/wasm_parity.mjs build/exact.wasm build/cases.json
```

## Not validated

Windows, macOS and ARM64 builds; real GPUs. See the audit for the Clang 23 results.

# Milestone 0.0.1 validation

Run date: 2026-12-29. Linux x86-64, Intel Xeon Platinum 8573C environment. Bootstrap: Blood 0.0.26 (`#9278c48e`, store vintage `#33f2e756`). Official Linux archive SHA-256: `48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6`.

## Verified

- Upstream pinned source staged successfully with `blood load --stage-only .`.
- Native exact package typechecked and built with the released compiler.
- Two Blood-native tests passed.
- 500 deterministic independently computed Python Fraction results matched exactly; all 12 fixed status/precedence cases passed. Test seed is 73513.
- Patched upstream BigInt: new signed-dyadic regression passed; the upstream tests matching `pow` passed (8 total, including the new test). The regression exercises positive and negative bases, multiple limb boundaries and odd/even exponents.
- The patch preserves existing BigInt.pow input contracts. For |base| = 2^k, exponentiation is exactly a single left shift by k*exp, with sign determined by exponent parity. General base exponentiation uses the existing implementation.

## Outstanding

- Full compiler self-hosted build was killed by the environment after roughly 120 seconds; no successfully self-hosted Enhanced Blood executable has been produced.
- Exact evaluator was built with the official compiler's bundled std library, not the patched compiler. The patched standard-library tests are separate evidence.
- No committed speedup measurement yet. A one-shift specialization is an algorithmic improvement on dyadic powers, not evidence of a general runtime speedup. Dense-base regression benchmarks and broad compiler tests are required.
- Exact results are currently provided for bounded rational arithmetic, not the full mathematics domain; Python oracle is a differential test, not a formal proof checker.

## 0.0.2 follow-up

- Fixed CPU-affinity, interleaved benchmark: targeted dyadic speedups 8.78x, 47.85x and 481.22x. Non-dyadic control medians within 3.5%. See BENCHMARKS.md for methodology and raw data; this supersedes the earlier "no committed speedup" note.
- Full upstream BigInt test file: 56/56 passed. Upstream rational package: 20/20 passed.
- Exact library: 5/5 native tests, 500 expression oracle cases, 12 boundary/precedence cases, 600 polynomial oracle cases, 300 linear certificates (25 unique, 146 affine, 129 inconsistent), 10 JSON contract cases. Zero lint findings.
- AI inspection command successfully returned structured check, lint and map results for the exact package.
- Second full self-host attempt with BLOOD_JOBS=1 was killed after 6m23s (exit 137); no compiler executable. A measured source patch and passing standard-library tests do not substitute for a self-hosted compiler.
- Patched standard-library store build succeeded: 388 source files sealed in a K2 sysroot. The released bootstrap plus patched store is a working integrated toolchain. Using BLOOD_STD_STORE pointed at that fresh store and a separate compiler cache, the exact package typecheck, all five native tests, native build and all 1,422 external cases passed again. This does not establish full compiler self-hosting.

## 0.0.9 follow-up

Both native store gates passed: 25/25 native tests, 3,222 independent external cases each, zero exact lint findings, 319 definitions and 1,459 valid relationships. Compiler audit checkpoint 61/2,384 (partial); 39 new files. Hermite benchmark and limitations in [AUDIT_009.md](AUDIT_009.md). Stage one store validation now successful; stage two pending.

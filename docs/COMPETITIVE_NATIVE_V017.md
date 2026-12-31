# v0.0.17 follow-up: observed evidence and regression corrections

Parent: a52a9d3. Evidence: workflow 52890600058; mounted artifact
18300950036; full-source artifact 18300526132; native artifact 18299887297;
OpenBLAS and ELF artifacts 18298889808; same-host screen 18299074510.
Ordinary full test run 52890606065 passed. Native Linux ARM64, macOS ARM64 and strict
LLVM 23 succeeded on c2a9dcb. Linux ARM64 and LLVM 23 also passed a52a9d3;
the latest macOS job was cancelled. Windows native arithmetic tests passed but
the CRT batch oracle encountered a response without a kind field.
Python's Windows text pipes translate LF to CRLF. The exact solver batch
reader now handles both explicitly, and the oracle exercises both encodings
on all hosts (including final unterminated lines). Zig 0.14.1 requires
`zig version`, not `zig --version`; corrected the multi-language harness.

## Measured compiler improvement (same job, different workspaces)
| Object cache enabled | Upstream source workspace | Standalone, prebuilt std |
|---|---:|---:|
| Cold build | 11.563 s | 705.9 ms |
| Warm unchanged | 255–258 ms | 122.7–124.3 ms |
| File addition | 8.424 s | 794.1 ms |
| File deletion | 8.288 s | 769.6 ms |
| Cold peak RSS | 2,057,576 KiB | 191,500 KiB |
| Addition peak RSS | 2,191,736 KiB | 303,832 KiB |
| Deletion peak RSS | 2,029,324 KiB | 246,808 KiB |

These are measured, not compiler-wide guarantees. Mounting the prebuilt
standard store avoids most source analysis but creation of the store is
separate and full-stage fallback remains. A second isolated profile uses
a globally rare added symbol to distinguish collision-sensitive fallback.
No checked semantic guard is removed. A 100 ms edit target is not achieved.

## Native SIMD and matrix results
The host-target SIMD sorted candidate improved sorted u32 arrays by
1.44x (256) and 2.48x (16384); reverse by 1.30x and 1.70x versus the
same-host generic host-target build. At 16384 the candidate was 1.93x
and 1.58x faster than best tested C, respectively. Random/tied arrays
roughly unchanged. The split SIMD sum was slower than generic host
(0.58–0.64x across widths 16–4096); it remains opt-in. Default target
code generation needs its own sort-only screening; no default promotion
until it wins and architecture coverage is established.

Serial exact i8 contraction beat OpenBLAS f64 kernel by 2.37x on
1x512x1024 and 1.73x on 8x128x1024, but was slower on 32x128x512.
The newly measured parallel overhead made tiny cases slower. Patch 0029
raises the serial/parallel crossover to 2,097,152 scalar products, preserving
bounds and output semantics. Larger shapes are added for measurement.
The benchmark distinguishes BLAS conversion costs and kernel time.

ELF debug stripping saved only 8 bytes (174560 to 174552), so it is not
a useful default and does not certify debugging fidelity. Physical GPU
scorecard added with exact comparisons, explicit device filtering,
separate kernel and transfer timing and native BLAS comparator. Run on
real hardware: OPENBLAS_NUM_THREADS=2 python3 benchmarks/quality/gpu_scorecard.py
--out build/quality/gpu.json. No local GPU was available.

## Mathematical and capability improvements
Diophantine ax+by=c returns all integer solutions as an affine lattice,
all pairs for 0=0, or certified inconsistency. Positive gcd, divisibility,
Bezout and primitive null direction verify the result. Independent Python
model checker: 319 certificates including signed/zero and 4096-bit cases.
Native Blood and cross-platform oracle tests are required.
Capability scorecard records native checked arithmetic, borrow/failure
diagnostics, synchronization, exact oracles, AI code-map and index contracts.
Not a cross-language ranking until equivalent competitor suites are added.

No universal performance or full solver claim. Main remains untouched.

### Patch 0030: safe captured-source rebinding

The existing `qv2_born_fresh` proof rejects a born declaration when unedited
files share its namespace, even if its spelling is unique. The new candidate
rebinding includes available, already captured unchanged sources belonging to
a package with an added source file. It never trusts omitted text and does
not relax any catalog freshness, shadowing, ownership or mounted-library
check. If all needed sources are not captured the old fallback remains.
The benchmark now additionally rejects a duplicate declaration and verifies
recovery from the rejected edit using the same database. The independent
selection model exercises 20,000 layouts. Actual avoided fallbacks and the
100 ms target must be determined by native traces; no speedup is assumed.

### Executable size and link-time optimization

The measured executable has 152,464 bytes of .text (about 87% of its
174,560-byte size); the custom .blood_loc and .blood_blame sections total
10,102 bytes and must be preserved. Removing debug metadata barely saved
space. The new same-host build variants use supported off/thin/full LTO
policies, measuring actual code size, build time/RSS and every output.
A second native failure probe requires identical exit behavior and
source-located bounds diagnostics plus both Blood diagnostic sections before
a smaller binary is marked as an eligible candidate. Default policy remains
unchanged until broader diagnostics and performance checks pass.

# Enhanced Blood v0.0.4 — continuation of the upstream audit and certified algebra

## Reproducible environment

Fresh checkout of Enhanced-Blood 6a02b14ecdb5f251a343ad3545baadb2494e4a58 with Blood v0.0.26 source 5e39bf1df33b6f948a10ad29dc8060682bf0233d. Released compiler executable reports #9278c48e, store vintage #33f2e756. Linux x86_64 release archive SHA-256 matched 48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6. LLVM/Clang/LLD 19.1.7. No new general performance multiplier measured in this release.

## Completed standard-library audit

- 673/673 selected lintable Blood source files in std, 43 batches (16 files per batch; final partial batch).
- 0 lint errors; 7 warnings and 699 advice-level items. All seven warnings are test-only: two conditional assertions (POSIX-only host load average and optional spin-step instrumentation), five sleep calls (actual clock behavior, task-worker capability use, nonpositive-duration edge behavior, and external child-process synchronization). These warrant review, not blanket suppression; changing them solely to eliminate warnings could weaken intent. Advice items remain triage work, not proven bugs.
- Full compact portable audit checkpoint: [std-v4.json](audits/std-v4.json). It retains all source-file coverage and warning/error details and aggregates advice by rule. This is lint completion for the selected source files, not formal verification, a test of every path, or a full performance audit.
- Previously reported BigInt test-copy warnings and advice were removed (patch 0003). Existing sign-matrix and bitwise tests now borrow array elements, and division test calls use borrowed values. Native BigInt tests 56/56 passed; rational tests 21/21 passed. The BigInt test file now has zero lint findings. This is test-code allocation cleanup, not a claimed new production runtime speedup.

## Compiler source audit

Broader compiler source lint is still incomplete. The full compiler inventory contains 2,384 selected source files. Initial 32-file batches timed out at 90 seconds; targeted single-file batches successfully linted compiler/drive/read/map.blood and compiler/drive/read/query.blood with zero findings. See checkpoint snapshots in docs/audits. Completed source ranges must not be inferred from timed-out batches.

The audit runner now supports compact, portable checkpoints, preserves full warning/error evidence and advice counts, and prioritizes never-attempted batches before retrying failed batches. Synthetic contract tests verify warning retention, retry fairness, resume, completion and fingerprint rejection. Synthetic results are not upstream audit evidence.

To resume the compiler-wide attempt in an unchanged checkout (same compiler version, no changed out-of-scope dependencies or std-store):
~~~sh
mkdir -p upstream/build
cp docs/audits/compiler-v4.json upstream/build/compiler-audit.json
python3 scripts/audit-source.py --root upstream --scope compiler --batch-size 32 --timeout 180 --max-batches 6 --compact --out build/compiler-audit.json --resume
~~~
For smaller scopes, use an independent output/checkpoint file and --batch-size 1. Full compiler lint and additional package tests remain open.

## New exact mathematics

Native Blood implementations: Euclidean polynomial quotient/remainder, extended polynomial GCD with Bézout and divisibility certificates, rational-function simplification preserving the original excluded denominator roots, and rational/real-radical/complex-radical quadratic solutions with completed-square certificates. These do not depend on external CAS calculation or floating point.

Validation on released compiler (full suite independently rerun successfully against the rebuilt patched K2 standard-library store, containing 388 sealed source files):
- 11/11 native exact tests; exact package lint zero findings.
- 500 arithmetic oracle + 15 boundary/status + 600 polynomial calculus + 300 linear certificate + 10 JSON + 14 maximum-size/status cases.
- 552 independently calculated polynomial division, GCD and rational-function results (including zero cases), validated via independent Fraction arithmetic and certificate identities.
- 229 independently evaluated quadratic root sets, including rational roots, complex/real radicals, repeated/degenerate cases and a large exact rational square.
- Total **2,220 external mathematical/JSON cases**; all passed. Code map contract: 262 unique definitions and 1,073 valid edges in this snapshot. Audit resume contract passed.
- Mathematical limitations remain explicit: degree-two equation solving, bounded rational coefficients and polynomial degree, no arbitrary algebraic numbers or general symbolic functions, no universal exact solver.

## Remaining release gate

Self-hosting attempt with BLOOD_JOBS=1, --dev --opt 0 --lto off exited 137 (killed) at 5m54.640s; no self-hosted compiler executable. The previous two full-build failures were also resource-related. Self-hosting and stage-two verification are not established. The patched standard-library store and native exact package are separate reproducible components; they do not establish a self-hosted compiler. Continue improving the remaining scoped release gates; do not mark the entire language finished on the basis of lint or these math tests.

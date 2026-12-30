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

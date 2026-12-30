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

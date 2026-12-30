# Independent review — combined v0.0.10 candidate

Candidate: 050c71e225e809b1f5fda05f67ed10cb41181bb7; parents cadd68d70e11e4c9289bf80f3b16d1795fbe8aff and 5f18b3a25b02f4f294119f4884ee20e842f41da4. CI [full gate 52834396251](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52834396251) and [quick math gate 52834768430](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52834768430) are running. Not promoted. CI has successfully applied all eight patches twice, with `git diff --check`.

## Review coverage and evidence

| Patch | Independent work | Remaining |
|---|---|---|
| 0001 | Read all additions; prior signed dyadic exact checks and performance results | Re-run under final compiler |
| 0002 | Read all additions; zero and signed range bit lengths checked against canonical BigInt in native fixture | Re-run under final compiler |
| 0003 | Read test-only borrow changes, preserve assertion semantics | Native regression |
| 0004 | Read production borrow changes; no arithmetic changed | Verify std owners, platform-specific path handling |
| 0005 | Reviewed NTT word formulas and coefficient bound, cancellation API, kernel entry points | Differential full transform, recursive division, BLAS, concurrent waits |
| 0006 | Reviewed type inference and ownership hunks, positive and refusal fixtures | Execute accepted programs and audit unchanged codegen/ownership paths |
| 0007 | Reviewed public number-theory contracts, reciprocal division and modular exponentiation; independent word model | Full native large-GCD and Bézout checks including threshold and signed cases |
| 0008 | Reviewed conversion range checks and diagnostic policy | All changed parser/diagnostic/lint test files and platform-specific checks |

All eight patch files were fetched and parsed locally with `git apply --stat`. The secure direct clone was blocked by certificate validation, so native tests run in GitHub Actions. No claim of exhaustive manual audit of the underlying 4.8M-line tree or all code paths in the larger patches.

`tests/word_arithmetic_model.py` independently translates the proposed word formulas using unsigned 64-bit masking and Python exact integers. 300,243 NTT field operations, 500,020 reciprocal divisions, and 10,100 modular exponentiations passed including edge inputs, totaling 810,363 comparisons. These are model checks, not tests of the native compiler. Reproduce with `python3 tests/word_arithmetic_model.py`.

The combined symbolic solver was three-way merged; its new oracle was corrected to accept exact *positive* scaling of signed Sturm remainders, rather than assuming an unscaled chain.

## Follow-up risks

1. Semaphore.acquire_cancel documentation says available permits win over cancellation, but the cancel branch returns false immediately after park_cancel, unlike Latch.wait_cancel which retries the availability check. This is a potential contract race, not yet a reproduced defect; clarify linearization and test simultaneous release/cancellation and poison behavior.
2. gcd_ext's exact_quotient helper returns zero on a division error, and the remainder error branch returns a zero-coefficient tuple. For valid nonzero divisors these branches should be unreachable. Consider a checked/certified or explicit invariant-failure path rather than a result that violates the mathematical identity if an upstream invariant fails.
3. Public div_rem_by documents divisor, reciprocal and hi<d constraints but lacks an explicit contract at its signature. Verify invalid input behavior or expose a checked entry point without penalizing the proven internal hot path.
4. Compiler fixture tests should include execution and value checks for newly accepted tuple/catch/loop programs, not only acceptance. Ensure all changed compiler tests (generic_tests, loop_init_infer_tests, why_summary_tests, traits_concrete_tests, bare_interp_tests, fixable_tests, lint_tests, parse_expr_tests) run from stage three, and preserve old rejection cases where applicable.
5. Full-tree failure attribution must be rerun with matching compiler/library dependencies and environment controls; do not equate completed lint with no warnings or a source audit.

## NTT mathematical bounds (independent)

Verified the complete factorization of P-1 for P=2^64-2^32+1, primality by the Lucas full-factorization criterion, and that 7 generates its multiplicative group. At the pinned MAX_LIMBS=2^23, even the conservative fallback coefficient width 8 satisfies 2*b+bit_length(64*MAX_LIMBS/b+1)<=63, so the chosen width guarantees no modular aliasing of integer convolution coefficients. At any permitted length, the transform size is <=2^32. The supplementary Python check is in the word model. These are mathematical checks of the modulus and sizing logic, not native multiplication test results.

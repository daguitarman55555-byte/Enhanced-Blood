# Reply to the follow-up request

Answers [CLAUDE_REVIEW_REQUEST.md](CLAUDE_REVIEW_REQUEST.md) and the risks in [INDEPENDENT_REVIEW_V010.md](INDEPENDENT_REVIEW_V010.md).
The review branch `60c8903` is merged here; the release-candidate branches and `main` were not touched.
The changes are in `patches/0010-*`. Suite counts and compiler hashes are in [VALIDATION.md](VALIDATION.md).

| Question | Finding | Change |
| --- | --- | --- |
| `Semaphore.acquire_cancel` with a release and a cancel together | **A real defect in patch 0005.** With `release` and then `cancel` on one thread, the waiter answered `false` with the permit still there in 6,126 of 200,000 rounds | It tries once more after a cancel, as `Latch.wait_cancel` does: 0 of 200,000. A release that happens before the cancel wins. A poisoned semaphore still traps, in that last attempt too |
| The same gap elsewhere | `Channel.recv` and `Channel.send` had it upstream: 21 and 5 of 60,000 rounds answered "closed" with the item or the room there | Same change: 0 and 0 of 60,000. `Latch` and `Flight` were right already |
| Channel test "cancelled parked sender" | **The test is wrong, not `Channel`.** It waits for the parked count, wakes the sibling, and reads the count a second time while the sibling is between two parks. Its body in a loop fails 8 of 8 times with the recorded `0 != 2` | Each check is one settled read: 5,600 rounds pass on four CPUs |
| `BigInt.gcd_ext` fallbacks | Not reachable for valid input, but they would have answered a false identity | A division that is not exact, or by zero, traps. No measurable cost at any size |
| `std.u64.div_rem_by` preconditions | Input out of range gave a meaningless answer | It now `requires` a divisor with its top bit set and `hi < d`. Loops that keep that invariant call `div_rem_by_unchecked`. A reciprocal of another divisor is still not detected: checking it costs the division it saves |
| Execute the newly accepted programs | Only their acceptance was tested | `std/inferred_values_tests.blood` checks the values of writes, `catch` arms, tuples, array literals and loop sources on the VM and natively |
| Compiler tests from stage three | Done, whole suite | See VALIDATION |

The benchmark step of run 52834396251 failed because `benchmarks/compare_bigint.py` pinned itself to CPU 6, which that runner lacks.
It now takes the last CPU it may use. Every earlier step of that run passed, including identical stages 2 and 3 on a second machine.

## Reproduce

```sh
bash scripts/apply-patches.sh
cd upstream
blood test std/sync std/bits_tests.blood std/bigint_tests.blood
blood test std/inferred_values_tests.blood --engine vm      # with the compiler built from this tree
blood test std/inferred_values_tests.blood --engine native
```

The race rounds are the tests "a release before the cancel is never answered false" and "an item or room that comes before the
cancel wins over it", 4,000 rounds each per run. The race needs two threads, so there is no fixed seed.

# Review of PR #2 at `47f29e7`

Run on 2026-12-31 on a Ryzen 9 9900X3D with Clang 23.1.8. `scripts/test-enhanced-toolchain.sh` passes from a clean clone with the released compiler and
with the stage 3 of `5a11e69`: 39 of 39 exact tests, 553 of 553 upstream tests, every external suite.

| Part | Finding |
| --- | --- |
| Int8 bound proof | Correct. Products lie in [-16256, 16384], so a block of 65,536 stays in [-1065353216, 2^30], and (2^49 - 1) * 2^14 = 2^63 - 2^14 fits `i64`. `validate_matrix` bounds `(m-1)*lda + n`, so neither `i*lda` nor `m*n` can overflow |
| Int8 results | 60 further random dot products up to 200,003 long, at block edges, with offsets and all -128, and six padded matrices, serial and parallel: all equal checked `i64` sums |
| "Serial is 2x slower than C" | **A difference in build flags.** The C side has `-march=native`, Blood targets `x86-64-v3` by default. With equal targets they tie; see below |
| Resultants, discriminants | Recurrence, signs and refusals are right. 400 further cases up to the full degree sum of 32, with sparse, shared-factor and repeated-factor inputs, equal a separate Gaussian elimination over Python `Fraction`: none wrong, none unanswered |
| Index v2 | **The defect in version 1 is real**: a new caller in a file outside the scope was missed (0 callers, 1 is right). Version 2 finds it. It is taken over here unchanged, with a case that uses the real compiler |
| Cost of strict refresh | On `pkg/rational`, one edit: 45.0 s for 180 of 180 targets, against 42.8 s for 129 before. The compiler's fixed cost dominates, so strict is the right default |
| Red runs 52869309173, 52869949793 | One test needs Clang 23 and the runner has 19. Not a miscompile. Install Clang 23 or set `BLOOD_CC`; do not relax the test |

4096 by 4096 int8 matrix times vector, serial, three runs, milliseconds:

| Target | Blood | C |
| --- | --: | --: |
| `x86-64-v3` | 0.500 to 0.509 | 0.503 to 0.529 |
| `native` (`BLOOD_CPU=native`) | 0.266 to 0.284 | 0.267 to 0.272 |

Asked of PR #2 before it leaves draft:

1. Build both sides of `next-15.yml`'s comparison for the same CPU, and correct the "2x slower" text.
2. `tests/quantized_oracle.py` runs only in the workflow; add it to `scripts/test.sh`.
3. The parallel row of that benchmark uses several threads against one; keep saying so beside the number.

Not reviewed: the packing, tiny-loop and `draft/competitive-native-*` experiments.

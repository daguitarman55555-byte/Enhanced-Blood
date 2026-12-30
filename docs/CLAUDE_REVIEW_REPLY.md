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

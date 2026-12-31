# v0.0.10 - independent audit

Start: `4193fdbe193ed3b5c27a8056d0fc626feb9c8ff9` (v0.0.5); merged with main at v0.0.9 (`bf7bb162412127f968432471c6154cdda1386b95`). Upstream pin: Blood 0.0.26,
`5e39bf1df33b6f948a10ad29dc8060682bf0233d`. Host: Ubuntu 24.04 under WSL 2, x86-64, Clang 18.1.3.

## Coverage, stated plainly

The workspace holds about 4.8 million lines in 7,200 files. Nobody has read them all. The ledger
(`docs/audits/ledger.json`, `python3 scripts/audit-ledger.py summary`) records for each file what was
done to exactly its current content:

- **Read line by line:** `packages/exact`, all scripts, tools, tests and patches of this repository (as of v0.0.5 and this branch; the files main added in v0.0.6 to v0.0.9 were merged and tested, not read line by line) except
  the code-map viewer page, the large-integer sources, `blas.Ref`, and the latch.
- **Lint and type check completed, no human reading:** all of `std`, `compiler`, `pkg`, `apps`, `tools`, `bench`.
- **Run by tests:** `std`, `pkg`, `compiler`.

A clean lint or a passing test is not an audit of the algorithm inside. The compiler front end, IR,
optimizer and back end were **not** read.

## Previous claims, checked again

| Claim | Result |
| --- | --- |
| Patches 0001-0004 apply to the pin | confirmed |
| 14 native and 2,431 external exact checks | confirmed |
| Power-of-two speedups 8.8x, 47.9x, 481x | confirmed: 9.7x, 55.5x, 420x here |
| Patched std store builds and passes | confirmed, now with 0004 and 0005 |
| Compiler-wide lint | was incomplete; now complete: 0 errors, 336 warnings, 18,938 advice |
| Self-hosted build | had never finished; now three stages, byte-identical |

## Defects found

| Defect | Resolution |
| --- | --- |
| The quadratic verifier accepted an answer with its rational roots left out | Fixed; tampering test added |
| Real-root isolation gave up (`RESOURCE_LIMIT`) on ordinary inputs, such as random degree 32 | Primitive remainder chains and integer sign tests; up to 39x faster |
| `0` and `+-1` refused exponents above the limit although the answer is trivial | Fixed |
| `linear` with a wrong number of entries reported a resource limit | Reports `INVALID` |
| `scripts/apply-patches.sh` and `benchmark-pow.sh` silently moved an existing upstream checkout off local commits | They no longer touch an existing checkout. This happened during the audit; the commit was recovered |
| `scripts/apply-patches.sh` failed when run twice once two patches touched the same lines | Rewritten; tested on fresh, partial, complete and foreign-edit checkouts |
| The README said the compiler rebuild was unvalidated and called the scope 0.0.4 | Rewritten |
| Upstream: `Latch.wait` and `Semaphore.acquire` ignore cancellation, so `with_timeout` hangs | Added `Latch.wait_cancel`, `Semaphore.acquire_cancel`. The old calls keep their meaning, so upstream's four skipped tests stay skipped |
| Upstream: large-integer division, conversion to text and parsing took quadratic time | Recursive division, number-theoretic transform, divide and conquer |
| Upstream: matrix products were a scalar triple loop | `blas.Fast`, `blas.FastPar` |
| Patch 0005: `Semaphore.acquire_cancel` could answer `false` although a permit was released before the cancel (3% of forced races). Found by the independent review | One more attempt after a cancel; `Channel.recv` and `send` had the same gap upstream and got the same fix |
| During development: modular remainder left a short dividend unreduced, so some reducible polynomials were called irreducible | Found by the independent oracle before any release; fixed |

## Compiler patches 0006 to 0008

Four agents wrote programs in Blood and recorded where the language got in the way. These patches fix the first causes.

- **0006.** `for x in xs` took `xs` at its last use and so refused programs that still held a view of it; it now always borrows,
  and `for x in move xs` takes. Literals in tuples, `catch` arms, paired loop variables and an array passed for `Vec<T>` wait for
  the use that types them. Three existing test rows recorded the old refusals and now expect acceptance, with new refusals beside them.
- **0007.** `BigInt.gcd`, `gcd_ext`, limb access and one-word updates; `std.u64.gcd`, `mul_mod`, `pow_mod`. `pkg/rational` no longer
  passes through hexadecimal text to compute a gcd. Fuzzing found wrong results in about 0.05% of cases in a first version, from error
  bounds that ignored alternating signs; the fix has a regression test.
- **0008.** Hints on mixed integer widths suggested `.to_u32()` on the wide side, which silently drops bits. They now widen the narrow
  side or name a checked conversion; 38 `to_*_checked` functions fail with `Overflow`. New lint `brace_name_literal`.

## Compiler patches 0009 to 0012

- **0009.** A failed test names its exact line, the compared values, the locals, the calls that led there and, when one small change
  makes it pass, the suspect lines. Failures alike share one block. `blood --json` answers `{"ok":..,"diagnostics":[..]}` with one
  object per problem; the work counters moved behind `--counters`. One run reports every missing failure type and one syntax error per
  item. Twelve messages now name the fix. `.to_owned()` copies any cloneable value and slices have `contains`. Integers of
  every width sort by counting or radix. `f64.ln` rounds to within 0.51 ulp instead of 1.02.
- **0010.** The changes from [the independent review](CLAUDE_REVIEW_REPLY.md).
- **0011.** Borrowed returns are explicit. A `-> str` function whose result borrows a parameter is refused, and so is a `view str` that
  used to be copied without a word at the end of such a function. The message offers `-> view str` (no copy) first, then `.to_owned()`
  (one copy). 17 functions of the compiler, apps and `pkg/regex` changed, 14 of them to lend; `std` needed none. Known gap: a closure
  `|| -> str` that returns a slice of something it captured is still accepted. Also fixes a regression inside 0009, where the built-in
  `.to_owned()` hid a type's own.
- **0012.** Before an innermost counted loop, one flag says whether every covered index and unsigned `+`, `-`, `*` stays in range for the
  whole loop. Each check becomes `flag ? false : failed`, and LLVM splits the loop on the flag. A false flag leaves the old checks, so the
  result, the trap, its line and the writes before it do not change; no float operation is touched. The argument is in the docs of
  `compiler/llvm/body/range_guard.blood`. Left alone: loops with calls or inner loops, wrapping arithmetic, signed values, `wasm32`,
  step-counted builds. Release builds pass `-unswitch-threshold=200` to LLVM, which rebuilds cached release objects once.

Still refused: `r.1` on a tuple whose other item has no type yet, `let (a, b) = (0, 3)`, and `for p in all { if p < lo { lo = p } }`.

## Test failures that remain, and why

The section below is from before patches 0006 to 0008; [validation](VALIDATION.md) has the current counts.

The failing sets on the patched and the pristine tree were compared by name.

| Suite | Run | Failed | Pristine upstream |
| --- | --: | --: | --- |
| `std` | 5,585 | 6 | the same causes; see below |
| `pkg` | 13,884 (191 refused) | 95, all in `ui` | the same 95 |
| `compiler` | 19,094 | 662 cases, 648 names | the same 648 |

The table is from Clang 18 without extra libraries. The causes became clear once Clang 23.1.8 and the missing
development libraries were installed:

- `compiler`, all five patches, Clang 23: 19,094 run, 44 failed (43 names). 33 of the 43 were caused by `BLOOD_STD_STORE`
  pointing at a custom store during that run. Rerun without it, 7 failed on the patched tree and 10 on pristine
  upstream, and the 7 are among the 10. No failure is caused by the patches. Five of the ten exceed a 30 second limit;
  the others inspect how the Clang binary or its headers are found, and Clang is behind a launcher script here.
- `ui`: an earlier version of this report blamed a missing display. That was wrong: the tests need `clang-23`,
  `pkg-config` and the Wayland, FreeType, HarfBuzz, Fontconfig and xkbcommon development files. With them the two test files
  that still failed pass, 105 of 105.
- The 191 refusals needed blst, secp256k1, OpenBLAS, OpenSSL 3.5 and ngtcp2 1.16 or later. With them `bls` and `kzg` pass
  34 of 34, `quic` and `http/h3` 114 of 114, `tls` and `crypto` 584 of 584.
- `std`: three needed libc headers and pass with them, two `CStr` tests time out under the WSL crash handler, and
  `term_wake_open ... (b994)` is flaky. Repeated alone it failed 4 of 40 times on pristine upstream and 0 of
  40 patched; under load 6 of 25 and 5 of 25. It compares process-wide descriptor counts while
  other threads run.

**An intermittent failure, explained.** `std.sync.Channel<u64>: cancelled parked sender decrements full_wake_pending and relays
room to sibling` failed once in a clean checkout (`channel_tests.blood:3565`, `0 != 2`). The test read the parked count again right after
waking the sibling it counts. Looped, it fails every time; corrected, it passes 5,600 rounds. See [the reply](CLAUDE_REVIEW_REPLY.md).

## Not investigated further

- 13 `silent_catch`/`empty_catch_swallow` and similar warnings outside tests were looked at only where noted:
  the gRPC case closes the connection on a connection error, which is intended.
- 82 non-test `needless_clone` advice items in the compiler. None can be fixed automatically and none was profiled as hot.

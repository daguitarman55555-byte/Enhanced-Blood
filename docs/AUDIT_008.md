# v0.0.8 — certified root details and first successful self-host build

Source validated: e96eef059c47563cd717477c24076ff46545fc60 (root details draft). Pinned upstream 5e39bf1df33b6f948a10ad29dc8060682bf0233d and Blood 0.0.26. GitHub-hosted Ubuntu 24.04 x86_64 runner with LLVM/Clang/LLD 19 and checked bootstrap archive. Main promotion only changes documentation and evidence beyond tested sources.

## Exact package native validation

[CI run 52671640892](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52671640892), job 163004092625: both baseline and rebuilt patched K2 store integration gates completed successfully.

- 23/23 native tests, including two new root-detail tests and tamper rejection.
- 3,222 independent mathematical/JSON comparisons per gate: 3,134 previous + 88 detailed multiplicity, width and limit cases.
- Exact package lint count=0, errors=0, warnings=0, advice=0.
- 388 sealed std source files; code map 314 unique definitions, 1,428 valid edges. Existing map, inventory and audit runner contracts passed.
- Exact Yun square-free factor decomposition and refinement of Sturm intervals to certified width <= 2^-bits, bits 0..256. Factor certificate reproduces entire polynomial including complex factors; labels apply to real intervals only. See EXACT_API.md for bounds.
- No new speed multiplier measured.

## Self-host milestone and remaining failure

[CI run 52670507245](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52670507245), job 163000383857, source workflow commit 3693889b866589b9addccdff4c03b89b5fdf85a3. Full stage-one build with BLOOD_JOBS=1 and `blood build --dev --opt 0 --lto off blood.drive.main` succeeded, elapsed 5m11.77s, peak RSS 7,809,868 KiB (as reported by GNU time), and the resulting executable reported Blood 0.0.26 with store vintage #33f2e756. This is the first verified full self-host build of the patched source in this project.

The stage-one integration gate failed before tests because a standard-library store sealed by the released bootstrap compiler was incompatible with the new compiler's identity. The emitted diagnostic instructed rebuilding the store with the new compiler. This is not an exact-solver test failure, and stage two is not yet established. The corrected two-stage workflow [run 52671925443](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52671925443) rebuilds a distinct std store using each stage and attempts stage-two build/test; results pending at publication.

Compiler-wide audit remains open: [bounded audit run 52670904163](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52670904163) is resuming the previous checkpoint, results pending. Neither a pending audit nor a successful executable build proves compiler correctness, complete optimization or universal mathematical solvability.

# Portability, correctness and performance follow-up

Stack on PR #3 (f648ac86), not main. This is a candidate, not a finished release.

## Evidence captured before integration
- Baseline C loop comparison: https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52876398718 — all 21 shape/output fingerprints equal; row summation remains particularly slow (0.16–0.41 times C for widths >=8).
- Linux strict LLVM 23 gate: https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52878006375 — the pinned installer and version checks succeeded; compiler and IR judge results must be checked separately.
- First Linux ARM64 run: actual aarch64 host and verified 0.0.25 seed; compiler rejected upstream qv2 evidence ownership construct. Updated all native seeds to official 0.0.26 assets (release API digest pinned). First Windows run applied patches twice; shell resolution picked WSL. Corrected PowerShell; second run exposed Windows drive-letter handling in Git tar; now use explicit System32 tar. Neither failure counts as a native pass.
- Reduction candidate: https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52878343588 — new native row-sum tests passed using the released compiler; enhanced compiler and timing gates pending at integration.
- GPU proof: https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52878721886 — OpenCL 1.2 syntax gate passed, native Blood matches independent Python, 40 CPU workgroup model cases passed. No real GPU validated.
- No general compiler tiny-loop change was promoted: the previous candidate improved FFT but regressed row summation.

## Integrated gate requirements
Require native stage-2 compilation and arithmetic oracles on each indicated platform, a successful LLVM 23 IR judge and fuzzer, and matching output fingerprints on every C comparison. Review the measured per-shape results (no aggregate-only claim). The new reduction API proves the maximum possible sum before using wrapping addition, and the parallel INT8 fallback avoids unvalidated dimension multiplication. Row slicing benchmark variants remain experimental.

GPU requires a trusted physical GPU runner or local invocation; see REAL_GPU_VALIDATION.md. It is not a native Blood backend. All timing claims must identify workload, machine, flags, and equivalence assumptions. Ten times optimized C universally is not established or a realistic guarantee on hardware-bound equivalent workloads.

No main merge; retain draft until failures are investigated and evidence reviewed.

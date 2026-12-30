# Release gates and roadmap

## Phase 0 — reproducible baseline
- Pinned source and bootstrap version.
- Record native compiler and standard library test results; self-hosted build and stage-two verification must succeed before a compiler release.
- Run upstream correctness, ownership, capability, lint and performance ratchets.

## Phase 1 — language and numerical runtime
- Validate BigInt power specialization against general arithmetic; benchmark dense and sparse inputs, signs, and allocation pressure.
- Profile actual compiler frontend, incremental dependency invalidation, IR optimization, vectorization, memory layout and parallel scheduling; ship only measured improvements with differential tests.
- Preserve overflow, ownership, effect and capability checks. Never silently approximate exact arithmetic.
- Cross-target native and WebAssembly test matrices, repeatable compiler builds, fuzzing and minimized regression witnesses.

## Phase 2 — AI-oriented developer tooling
- Structured compiler diagnostics, stable source ranges, machine-readable type/effect information, programmatic symbol search, deterministic builds and incremental edit/check.
- Capability-constrained execution and resource budgets for generated code.
- Agent-friendly documentation, API contracts and regression fixtures.
- Evaluate on frozen code-generation and repair tasks; measure correctness and end-to-end latency, not marketing claims.

## Phase 3 — exact mathematical substrate
- Canonical rationals, polynomials, algebraic numbers and isolating intervals, symbolic expressions with explicit domains, exact matrices.
- Exact polynomial division/GCD, fraction-free linear algebra and verified simplification.
- Independent result checking, including residuals, polynomial certificates and interval/sign certificates.
- Benchmark against established mathematics systems on equivalent workloads.

## Phase 4 — solver
- Exact algebra and equation solving, multivariable derivatives, integrals for supported classes, limits, linear differential equations, and provable inequalities.
- Separate answers, assumptions, domain restrictions, certificates and unsupported cases.
- Status taxonomy: EXACT, UNDEFINED, INVALID, UNSUPPORTED, RESOURCE_LIMIT; PROVEN_UNSAT; future CONDITIONAL and UNKNOWN.
- Never claim a universal solver. General theorem proving and arbitrary equation solving have undecidable domains; elementary closed forms do not always exist. Exact representations may require unevaluated integrals or special functions, with proofs and explicit conventions.

Release criteria: documented supported semantics, independent differential and property tests, compiler bootstrap, bounded failure modes, performance evidence, and a reproducible build. The current milestone is a development snapshot, not completion.


## Midpoint checkpoint (requested stopping point)

- [x] Pinned upstream source, tested released bootstrap, sealed patched standard-library store, and passed integration tests with that store.
- [x] Measured isolated runtime optimization, exact parity and non-dyadic controls.
- [x] Bounded exact rational arithmetic, arbitrary supported polynomial-order calculus, and certified rectangular linear systems.
- [x] JSON exact results, native compiler diagnostics inspection and reproducible test/benchmark commands.
- [ ] Self-hosted compiler rebuild and compiler-stage verification: environment has killed three builds (including one worker and explicit opt=0, lto=off).
- [ ] General symbolic algebra, algebraic numbers, automated calculus, and performance changes to the compiler's own frontend/backend remain later work.

This is a scoped engineering milestone, not a claim of completion or a measured percentage of all possible language/solver functionality.


## v0.0.4 continuation

- [x] All 673 selected standard-library source files linted in bounded batches; compact evidence retained in docs/audits.
- [x] Removed all previously identified BigInt test-copy findings and reran native arithmetic tests.
- [x] Exact Euclidean polynomial division, extended GCD, rational-function cancellation with original domain restrictions, and quadratic root-set certification.
- [ ] Complete compiler/package audits and triage; compiler source lint requires smaller scopes/longer runs.
- [ ] Self-hosting with stage-two verifier still blocked by process termination.
- [ ] General algebraic numbers, multivariate symbolic solver, calculus beyond current supported classes, and compiler frontend/backend performance release gates.

## v0.0.5 continuation

- [x] Distinct real algebraic roots via exact Sturm isolation (degree <=64), verified certificates and independent oracle tests.
- [x] All six remaining non-test standard-library needless-clone findings addressed; affected upstream tests passed.
- [x] Smaller-first lint scheduling; nine more compiler files checked.
- [ ] Rebuild patched store including 0004; re-audit and benchmark.
- [ ] Complete compiler audit and self-host gates; general symbolic algebra, complex algebraic roots and multiplicity remain open.

## v0.0.6 continuation

- [x] Rebuilt the patched standard-library sysroot including patch 0004; full exact integration suite passed.
- [x] Native symbolic rational grammar, domain-preserving simplification and exact differentiation/evaluation/equation solving.
- [x] Repeated derivative recurrence with fallback; independently validated and benchmarked against stepwise reduction.
- [x] Complete tracked Blood source inventory and lexical candidate report, with historical lint coverage distinguished from semantic proof.
- [ ] Complete compiler-wide native lint and upstream package triage.
- [ ] Self-hosted compiler and stage-two verification; general symbolic calculus and algebraic/complex arithmetic.

## v0.0.7 continuation

- [x] Certified exact rational Hermite integration and algebraic-logarithm RootSum representation.
- [x] Independent 125 reference integrations and additional domain/status assertions; native bootstrap and rebuilt patched store validated via GitHub Actions.
- [x] Bounded native CI fallback when interactive executor is unavailable.
- [ ] Benchmark rational integration against equivalent exact workloads.
- [ ] Full compiler-wide semantic audit, hotspot profiling and self-host/stage-two gates.
- [ ] General symbolic integration, multivariate algebra and higher-degree complex root isolation.

## v0.0.8 continuation

- [x] Native exact root multiplicities, verified square-free factor reconstruction and interval width refinement.
- [x] Both baseline and rebuilt patched-store test gates passed via CI.
- [x] First full stage-one self-host compiler executable successfully built in CI.
- [ ] Stage-one test gate with compiler-specific rebuilt store; stage-two build and verification. A corrected run is underway.
- [ ] Compiler-wide audit resumed on separate bounded CI branch; await checkpoint.
- [ ] Full performance validation, multivariate/special-function math and complex root isolation.

# v0.0.7 — exact rational integration and CI recovery

Validated source: draft commit 53e47e7971b0d419e09145a57958556000f1365e (native implementation e4ccf2921be2fd22aa2acbccaac212d71cf526f1). Pinned upstream 5e39bf1df33b6f948a10ad29dc8060682bf0233d and official Blood 0.0.26 executable (#9278c48e, store vintage #33f2e756). Linux x86_64 GitHub-hosted Ubuntu 24.04; bootstrap archive SHA-256 verified against 48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6.

Interactive executor was disconnected. A draft-only bounded GitHub Actions workflow provided native validation; initial workflow run failed before job execution, then runner-local cache setup was corrected. Successful run: [52669473287](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52669473287), job 162996944013. Both baseline exact package gate and rebuilt patched K2 sysroot integration gate succeeded.

## Native and external evidence

- 21/21 native tests passed in both gates (18 previous + 3 new).
- 3,134 independent mathematical/JSON comparisons passed in each gate: 3,003 previous plus 131 native integration certificate, domain and limit oracle cases.
- Exact-package lint returned count=0, errors=0, warnings=0, advice=0.
- Patched standard-library store rebuilt (388 sealed Blood source files) and full suite rerun against it.
- Code map: 304 unique definitions, 1,355 valid edges; focus, HTML, compiler relations, audit resume and source inventory contracts passed.
- Upstream compiler-wide lint and self-host/stage-two build gates are still incomplete. The CI workflow is an alternate execution path, not evidence those gates passed.
- No rational-integration speed multiplier yet measured. Previous derivative and runtime benchmarks remain separate.

## New exact capability

Hermite rational integration for univariate rational expressions with a certified RootSum of algebraic logarithms. The verifier checks the original derivative identity, domain restrictions, squarefree factor, residue and GCD certificates. Independent fixtures include repeated poles, irrational/complex algebraic poles, rational coefficients, removable singularities and limits. Three new native tests include tampered residue and removed-domain exclusion rejection. See EXACT_API.md and RATIONAL_INTEGRATION_DESIGN.md.

Main promotion changes only release documentation and CI evidence beyond tested source. No universal solver or completed full compiler is claimed.

# Historical draft handoff — now validated

The draft described below passed native compiler, exact tests, lint and rebuilt patched-store integration on [GitHub Actions run 52669473287](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52669473287). See AUDIT_007.md for current evidence. Earlier pending-execution statements are historical, not the current release status.

# Native integration draft — not release validated

This branch is based on main commit d8cb831a73ddaf5cf4f54cd43e8f879ec3aa152c. Native execution was unavailable (connection check did not recover), so this branch intentionally is **not merged into main**. The previous 125 independent exact reference reconstructions were validated through a separate algorithm; they are not evidence that this Blood implementation compiles or passes.

## Changes

- packages/exact/hermite.blood: proposed native rational integrator using a certified modular linear Hermite reduction, square-free denominator, residue polynomial for exact RootSum of logarithms, and independent cross-multiplied derivative verifier.
- packages/exact/main.blood: draft symbolic-integrate command and structured certificate output.
- packages/exact/hermite_tests.blood: three native tests, including a corrupted residue and dropped domain-constraint rejection.
- tests/hermite_oracle.py: independent Python Fraction checker of 125 previously generated references, two removable-domain cases, and four explicit status/limit cases (131 cases total), wired into scripts/test.sh.
- tests/fixtures/hermite_reference.json: unchanged verified reference data. All fixture expressions fit within the existing 1024-byte source budget (maximum 583 characters using Horner form).

## First execution tasks

1. Fetch/check out this branch in a separate clean workspace. Ensure the pinned upstream submodule and patches are applied. Do not overwrite unrelated changes on main or force-push.
2. Run blood check exact.main, blood test packages/exact, blood --json lint packages/exact, then bash scripts/test.sh with the pinned bootstrap and matching patched standard-library store. Resolve any compiler/ownership/type diagnostics with minimal changes; no check has yet run on the draft.
3. Re-run bash scripts/test-enhanced-toolchain.sh. Confirm the old 3,003 oracle cases and 18 native tests are not regressed, all new tests pass, all map/coverage contracts pass, and no lint errors/warnings are introduced.
4. Independently inspect the verifier: especially the polynomial-only path, zero remainder, monic GCD, square-freeness, S' inverse, degree limits, malformed witnesses, canceled-domain behavior, and original-exclusion equality.
5. Profile/benchmark against equivalent supported exact integration workloads. Do not report a speedup until measured.
6. Update the API and audit report with actual results only, then merge if validated; preserve main otherwise.

See docs/RATIONAL_INTEGRATION_DESIGN.md for the derivation. This draft does not resolve the full compiler audit, self-host build, or arbitrary symbolic integration. There is no new native test or performance result.

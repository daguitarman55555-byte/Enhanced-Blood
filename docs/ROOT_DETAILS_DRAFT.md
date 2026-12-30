# Validated root-detail development record

This draft passed both native bootstrap and rebuilt patched-store gates in [CI run 52671640892](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52671640892). See AUDIT_008.md. The original text below is historical.

# Root details draft (pending native CI validation)

Proposed real-roots-details bits c0 c1 ... extends the existing exact Sturm root isolation with width at most 2^(-bits), 0<=bits<=256, while keeping exact half-open intervals. Yun square-free factorization over Q gives a certified exact factor multiplicity representation. The verifier reconstructs the original polynomial with its leading coefficient; checks each factor is square-free and coprime to earlier factors; verifies the original root certificate and each narrowed interval width; and determines the multiplicity of each isolated root using Sturm counts of the factors. This represents exact roots, not decimal approximations.

Bound: 65 coefficients, existing 8192-bit intermediate arithmetic limits, 32768 refinement steps, distinct real roots only. Nonreal factors appear in the multiplicity certificate, but their individual complex roots are not isolated. Zero polynomial has ALL_REAL status and no finite root list.

The test gate adds two native tests (including tamper rejection) and 88 independent generated/known root, width, domain and limit comparisons. This branch must pass native CI before promotion. No new measured speed or compiler-wide audit claim is made by this draft.

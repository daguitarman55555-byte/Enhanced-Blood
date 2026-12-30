# Exact rational-function integration (design and validated implementation)

Baseline: Enhanced Blood v0.0.6, commit 15ffb1b4f4ffe8b80f088da12f02b3888fac54d3. This proposal and its reference fixtures were developed while the native executor was disconnected. The subsequent v0.0.7 native implementation was validated on GitHub Actions; see AUDIT_007.md. The original design notes below retain their original proposed resource limits and verification strategy.

## Goal and representation

For a reduced rational function N(x)/D(x) over Q with D monic, use Hermite reduction to output an exact antiderivative on each connected component of the original real domain:

P(x) + U(x)/V(x) + sum over roots a of S of C(a) L_a(x) + arbitrary constant.

Here S is square-free, V*S=D, U/V is proper, P(0)=0, W/S is the simple-pole part of the derivative and C is the residue polynomial. For real a, L_a(x)=log|x-a|. For nonreal a, choose the principal complex logarithm of x-a for real x; conjugate-pair contributions sum to a real value. Its derivative is 1/(x-a) everywhere on the original real domain. The formal RootSum representation does not require numerical approximations, radical formulas, or a factorization into elementary functions. For S=1 the sum is empty; for polynomial-only input V=1, U=W=C=0. Different integration constants may be chosen on different connected domain components. Reuse the original symbolic exclusions, even if cancellation removed a pole.

The planned initial resource limits are numerator and denominator degree <=64, deg(V)<=16 for the existing certified linear solver, and 8192-bit coefficient/intermediate budgets. The polynomial-only path can reuse the broader polynomial integration budget. Report RESOURCE_LIMIT for supported mathematics beyond the configured bounds, UNSUPPORTED for expressions outside the rational grammar.

## Constructive algorithm

1. Divide N by D to obtain polynomial quotient q and proper remainder R. Set P=integrate(q,1), with zero constant. Use the existing polynomial division certificate.
2. Compute V=gcd(D,D') (monic); S=D/V. Verify the GCD witness, exact division, monicity, and squarefreeness of S. If D=1, return the polynomial-only result.
3. T = S*V'/V. This is a polynomial: V is a product of powers of factors of D, and S contains one copy of each such factor. Verify the division has zero remainder.
4. Solve the linear congruence S*U' - T*U = R mod V, with deg U < deg V. For each monomial basis x^j, build one column of the linear map by reducing j*x^(j-1)*S - x^j*T modulo V. Solve the resulting deg(V) by deg(V) rational system via solve_linear, verify the linear certificate and uniqueness. For V=1 use U=0. Use exact bounded arithmetic; no numerical pivot tolerance.
5. W=(R - S*U' + T*U)/V, with zero remainder. Verify deg W < deg S (or W=0).
6. Since S is square-free, S' is invertible mod S. Get an inverse I with the existing extended GCD certificate for S' and S. C=(W*I) mod S. Verify W=(C*S') mod S. For S=1 set C=0.

At the root a of S, C(a)=W(a)/S'(a), the residue. A proper rational function with simple poles equals sum W(a)/(S'(a)*(x-a)); thus derivative of the proposed RootSum equals W/S. Combined with the exact identity in the next section this establishes a complete antiderivative for the supported domain.

## Certificate and independent checking

Proposed native command:
```sh
./build/exact --json symbolic-integrate '1/(x^2+1)^2'
```

Return status EXACT, kind rational_antiderivative, original reduced numerator and denominator, polynomial, rational_numerator, rational_denominator, squarefree_denominator, simple_numerator, residue_polynomial, and excluded_polynomials. Coefficients are ascending canonical rational strings. Preserve the existing status conventions. No floating-point evaluation of logarithms in the exact path.

Verifier checks:
- D=V*S, monicity, gcd(S,S')=1, proper degrees, and polynomial constant P(0)=0.
- S*V' divisible by V.
- Independent cross-multiplied derivative identity:
  N*V = P'*V^2*S + (U'*V-U*V')*S + W*V^2.
- W=(C*S') mod S, with deg C < deg S, and W=0,C=0 if S=1.
- Original domain constraints unchanged.
- Invalid or malformed witnesses are rejected or hit explicit resource limits. Test forged coefficients, non-squarefree S, dropped domain exclusions and malformed arrays.

The identity is intentionally different from the linear-system construction and can be checked without recomputing the solve. The residue-polynomial representation is exact even when S has roots not expressible by radicals. Optional simplified displays such as log|x| or arctan(x) are secondary to the exact certificate; no universal symbolic integrator is implied.

## Reference fixtures

`tests/fixtures/hermite_reference.json` contains 125 constructed rational integrands plus expected canonical certificates, using fixed-seed exact BigInt rational arithmetic. Each was independently checked by a cross-multiplied derivative identity and by reconstructing the certificate from N/D with a separate exact polynomial Euclidean and modular-linear Hermite solver. All 125 certificates reconstructed successfully; maximum denominator degree 20, maximum linear-system dimension 12. These are reference-algorithm checks, **not** native Blood tests. When the executor returns, implement the native API and add a Python Fraction oracle to validate the returned identities and fixture certificates against native output. Include canceled-domain examples, malformed inputs, degree and resource limits, and performance measurements.

## Compiler audit recovery note

With the existing warm store, `blood load --stage-only .` refused to replace an existing head with unchecked source changes and directed use of `blood load .` or `blood check`. A subsequent `blood --read-only-store --json lint compiler/drive/read/map.blood` refused because the checkout differed from the accepted head. These are legitimate consistency refusals; do not bypass them and do not infer any extra audit coverage.

When native execution returns, preserve the existing audit checkpoints; try a fresh separate cache directory on the same pinned patched checkout and run stage-only preparation according to upstream docs. Only use read-only lint if the compiler accepts the resulting head. Otherwise continue bounded small-first scans; no repeated identical full build until profiling or available resources justify a different approach. No compiler source or native solver changes were made in this checkpoint.

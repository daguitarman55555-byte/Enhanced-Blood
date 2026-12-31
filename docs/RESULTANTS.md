# Exact polynomial resultants and discriminants (development candidate)

Coefficients are ascending-order rationals; e.g. `exact --json resultant 3 -2 0 1 -3 1` computes Res(x^2-2,x-3)=7. `exact --json discriminant 1 0 1` returns -4.

The resultant uses the Euclidean remainder recurrence, then independently checks the result against a rational Sylvester determinant. A zero resultant of nonzero polynomials establishes a shared complex root; the discriminant vanishes exactly when a polynomial of positive degree has a repeated complex root. Constant/constant uses the empty determinant convention 1; zero polynomial inputs and constant discriminants are rejected. Combined resultant degree is at most 32, discriminant degree at most 16, and the existing rational bit-size limit applies. No approximation is substituted for an exceeded resource bound.

The command's EXACT status requires the independent verifier to agree. Python Fraction oracle tests use permutation determinants and factored-polynomial evaluations.

# Exact algebra and certificate protocol

Every CLI scalar is parsed and evaluated over Q by the native Blood evaluator. Results are canonical rational strings ("3/10", "-2", etc.), never IEEE-754 approximations. --json as the first argument selects JSON; all rational values are string encoded. Output includes status and kind on successful mathematical results. Error statuses include UNDEFINED, INVALID, UNSUPPORTED, RESOURCE_LIMIT, INTERNAL_ERROR. INVALID syntax reports a byte offset. PROVEN_UNSAT is reserved for a verified inconsistent linear system. Mathematical statuses currently use exit code zero; callers must check the status field. An actual process failure is distinct.

## Polynomial calculus

The input list [c0,c1,...,cn] represents sum c_i*x^i. Operations return coefficient lists or one rational value.

- **poly-diff order c0 c1 ...** implements exact falling factorial coefficient scaling. Differentiation beyond the degree returns zero.
- **poly-integrate order c0 c1 ...** implements rising factorial division with integration constants zero. For order m, the general family adds any polynomial of degree less than m (when m>0).
- **poly-at x c0 c1 ...** uses exact Horner evaluation.
- Maximum 257 coefficients, derivative/integration order 256, output length at most 257; intermediate numerator/denominator bit length at most 8192.

## Linear systems

**linear rows cols [augmented matrix in row-major order]** solves A*x=b, up to 16 equations and 16 variables. Rectangular, zero, singular and nonsingular systems are supported.

### Consistent

EXACT UNIQUE or EXACT AFFINE (JSON: status EXACT, kind linear, solution UNIQUE or AFFINE), with:

- particular: n entries of one particular solution p.
- pivots: r ascending zero-based pivot columns.
- basis: n*(n-r) entries; consecutive chunks of n are nullspace basis vectors v_j.
- witness: r*m entries; consecutive chunks of m are row combinations w_i.

Full solution family is x=p+sum(t_j*v_j), with arbitrary rational or real parameters over the corresponding field.

Verification does not rerun elimination. It checks A*p=b and A*v_j=0. On the (n-r) free coordinates, the vectors form the identity, proving n-r independent nullspace vectors. For pivot columns P, W*A[:,P]=I_r proves rank at least r. Rank-nullity then proves rank exactly r and completeness of the solution family; r=n implies uniqueness.

### Inconsistent

PROVEN_UNSAT (JSON: status PROVEN_UNSAT, kind linear), with a length-m witness w satisfying w^T*A=0 and w^T*b=1. Multiplying any hypothetical solution by this witness gives 0=1, contradiction.

Native verify_linear checks these equations over exact rational arithmetic before the CLI emits a successful result. The independent Python oracle checks the same certificate equations and independently computes rank by forward elimination.

## AI tools

~~~sh
python3 scripts/ai-inspect.py --entry exact.main --path packages/exact
~~~

Outputs the original compiler's machine-readable check, lint, module metadata and per-file symbol outlines. The wrapper never invokes shell commands or executes the compiled target; errors and unavailable fields are explicit. Use native Blood diagnostics to inform edits, and run exact solver JSON and differential tests to test mathematical correctness. This is initial tooling, not a trained AI model or proof of superior AI code-generation ability.

## Exact polynomial division, GCD and rational-function simplification (v0.0.4)

Supply ascending coefficient arrays separated by the first array's length:

~~~sh
./build/exact --json poly-div 3 -1 0 1 -1 1
./build/exact --json poly-gcd 3 -1 0 1 -1 1
./build/exact --json rational-simplify 3 -1 0 1 -1 1
~~~

Division produces quotient and remainder with A=BQ+R and deg(R)<deg(B), or UNDEFINED for a zero divisor. Zero is canonicalized as [0]; maximum input 257 coefficients each. The verifier independently reconstructs BQ+R. GCD yields a monic polynomial D (zero for two zero polynomials), cofactors A/D and B/D, and Bézout polynomials S,T satisfying SA+TB=D. The verifier checks both divisibility identities and the Bézout identity, which proves greatest-common-divisor completeness over Q[x].

Rational simplification returns reduced numerator and monic denominator, with the same GCD certificate and **excluded_zeros** (the original denominator, as a polynomial). The domain is all complex or real x for which that original denominator is nonzero, even when cancellation removes a factor. The verifier checks the original domain restriction as well as the certified rescaling of coprime cofactors. For (x²-1)/(x-1), numerator [1,1], denominator [1], excluded_zeros [-1,1], i.e. x+1 with x != 1.

## Exact quadratic roots

~~~sh
./build/exact --json quadratic 1 0 -2
# REAL_RADICAL, center "0", radicand "2"
./build/exact --json quadratic 1 0 1
# COMPLEX_RADICAL, center "0", radicand "-1"
./build/exact --json quadratic 1 -5 6
# RATIONAL, rational_roots ["2","3"]
~~~

The solution set over C is center ± sqrt(radicand), with principal complex square root; repeated zero radicand represents one root. Perfect rational squares are detected by exact integer Newton square root and simplified to rational roots. The verifier checks the completed-square coefficient identity a*((x-center)^2-radicand)=a*x^2+b*x+c, and rational root completeness when supplied. Degenerate a=0 handles linear, identity (ALL_COMPLEX) and inconsistent constant (PROVEN_UNSAT). All arithmetic uses exact rationals, bounded by the same 8192-bit budget; general algebraic numbers, arbitrary symbolic functions and higher-degree roots are not yet implemented.

## Exact real algebraic roots (v0.0.5)

```sh
./build/exact --json real-roots -2 0 0 1
```

For nonzero polynomials of degree at most 64 (up to 65 supplied coefficients), returns a defining square-free polynomial and sorted, disjoint rational half-open isolating intervals (lo, hi], each containing exactly one distinct real root. This is an exact algebraic number representation, not an approximation to the root. Repeated roots are represented once; `multiplicities` gives the multiplicity of each; for nonreal roots see `complex-roots`. The zero polynomial returns ALL_REAL; nonzero constants and polynomials with no real roots return an empty interval array. Isolation is bounded by 4096 worklist steps and the existing 8192-bit arithmetic budget.

The certificate contains a GCD/Bézout witness for the input and its derivative, the square-free cofactor, a Sturm signed remainder chain, the strict global root bound, and intervals. The native verifier checks these identities, verifies that each interval contains exactly one root, and checks total count against global Sturm variations. Independent Fraction tests verify the identities and known root sets, including rational roots, irrational roots, repeated roots, close roots and nonreal factors.

Since v0.0.6 the Sturm chain is primitive: each element is a positive multiple of the signed remainder,
and the root bound is a power of two. Verifiers must accept any positive scaling.

## v0.0.6 commands

Status words, all machine-readable:

| Status | Meaning |
| --- | --- |
| `EXACT` | exact value or set, verified before printing |
| `CONDITIONAL` | equal wherever every listed condition holds |
| `PROVEN_EQUAL`, `PROVEN_UNSAT` | proven |
| `CERTIFIED_INTERVAL` | rational endpoints that contain the exact value; never presented as the value |
| `UNDEFINED`, `INVALID`, `UNSUPPORTED`, `RESOURCE_LIMIT` | no answer, and why |

`equal` that finds no proof says so; it never claims inequality of two symbolic expressions.

~~~text
$ exact inequality ge -2 0 1                 # x^2 - 2 >= 0
EXACT endpoints_included=true between_roots=[[-inf,0],[1,inf]] roots=[(-4,0],(0,4]]
$ exact factor -1 0 0 0 1                    # x^4 - 1 over Q, irreducible factors
EXACT content=1 factors=[[-1,1],[1,1],[1,0,1]] multiplicities=[1,1,1]
$ exact complex-roots 1 0 1                  # boxes [re_lo,re_hi,im_lo,im_hi], one root in each
EXACT squarefree=[1,0,1] boxes=[[-1/4,4,-4,-1/4],[-1/4,4,-1/4,4]]
$ exact matrix 2 2 1 1 2
EXACT determinant=3 trace=4 charpoly=[3,-4,1] inverse=[2/3,-1/3,-1/3,2/3] real_eigenvalues=[(0,2],(2,4]] multiplicities=[1,1]
$ exact rational-limit 1 3 -1 0 1 -1 1       # (x^2-1)/(x-1) at 1
EXACT left=2 right=2
$ exact simplify 'x^2/x'
CONDITIONAL x where [x != 0]
$ exact diff x 'x*sin(x)'
EXACT sin(x) + x*cos(x)
$ exact integrate x 'x*exp(x)'
EXACT -exp(x) + x*exp(x)
$ exact integrate x 'exp(x^2)'
UNSUPPORTED no antiderivative found by the supported rules
$ exact series x 0 4 'exp(x)'                # coefficients of (x - 0)^k
EXACT [1,1,1/2,1/6,1/24]
$ exact enclose 30 'sqrt(2)+pi'
CERTIFIED_INTERVAL [4.5558062159628882872643321074892, 4.5558062159628882872643321074893]
~~~

In `inequality`, `between_roots` numbers the open gaps between consecutive roots (`-inf`, 0, 1, ..., `inf`),
and `roots` isolates those roots in order. Also available: `square-free`, `simplify`, `expand`, `equal`,
`gradient`, `hessian`, `jacobian`, `divergence`, `curl`, `substitute`.

Method and check behind each answer:

| Command | Method | Checked by |
| --- | --- | --- |
| `square-free` | Yun | product, and a Bezout witness that the radical is square-free |
| `factor` | degree patterns modulo word primes, then Cantor-Zassenhaus modulo one large Mersenne prime with exhaustive recombination | exact product; each factor irreducible because no recombination within the coefficient bound divides it |
| `complex-roots` | argument principle with exact Cauchy indices on rational boxes | counts of the disjoint boxes add up to the degree of the square-free part |
| `matrix` | Faddeev-LeVerrier | independent eliminations at n points, `A * inverse = I`, and the real-root certificate |
| `integrate` | table, linearity, substitution of linear arguments, parts | derivative of the answer must cancel exactly against the input |
| `enclose` | fixed-point series, every step rounded outward | Python `decimal` at higher precision in the tests |

Limits: `factor` degree 32 and 65,536 recombinations; `complex-roots` degree 24; `matrix` 16 x 16;
`enclose` 1,000 digits; `series` order 32; the 8,192-bit budget elsewhere. Functions: `sin`, `cos`, `exp`,
`ln`, `sqrt`, and the constant `pi`, over the reals. `sin(x)^2 + cos(x)^2` is not reduced to 1.

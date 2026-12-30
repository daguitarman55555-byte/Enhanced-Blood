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

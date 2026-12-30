# Enhanced Blood

Experimental extension of the Blood language for rigorous scientific computing and AI-assisted programming. The complete upstream source is pinned as a Git submodule; enhancements are maintained as reviewable patches until their test and release gates pass.

## Current scope (0.0.9, development)

- Blood 0.0.26 baseline, upstream commit `5e39bf1df33b6f948a10ad29dc8060682bf0233d`.
- Native Blood exact rational expression evaluator; uses upstream `rational` and `std.bigint` rather than floating point.
- Measured signed power-of-two BigInt exponentiation optimization (8.78–481.22x on three targeted workloads; non-dyadic controls within 3.5%).
- Exact polynomial calculus, division and extended GCD; domain-preserving rational function simplification; exact rational and radical quadratic roots; rectangular linear systems and independently checkable certificates.
- AI-friendly JSON result protocol, batched compiler inspection, and a compiler-resolved code map with an offline interactive viewer.
- Allocation-free rational size checks and sparse linear-algebra fast paths.
- Native tests and an independent deterministic Python Fraction oracle.

This is not a finished compiler or general-purpose mathematical solver. The supported arithmetic subset is evaluated exactly; other forms must not be presented as proven answers. See [roadmap](docs/ROADMAP.md), [validation](docs/VALIDATION.md), [benchmarks](docs/BENCHMARKS.md), and [certificate protocol](docs/EXACT_API.md).

See [v0.0.9 audit](docs/AUDIT_009.md), [v0.0.8 audit](docs/AUDIT_008.md), [v0.0.7 audit](docs/AUDIT_007.md), [v0.0.6 audit](docs/AUDIT_006.md), and [v0.0.3 benchmarks](docs/AUDIT_003.md) for validation and measured optimization evidence.

## Getting started

Install the official Blood 0.0.26 compiler and its matching toolchain from upstream. Use a supported shell with Git and Python 3.

```sh
git clone --recurse-submodules https://github.com/daguitarman55555-byte/Enhanced-Blood.git
cd Enhanced-Blood
bash scripts/test.sh
./build/exact '1/3 + 0.125'
# EXACT 11/24
./build/exact '2^3^2'
# EXACT 512
./build/exact '2^(1/2)'
# UNSUPPORTED non-integer exponent
```

The tests above use the installed compiler's bundled standard library. To test our language patch against upstream source:

```sh
bash scripts/test-upstream.sh
```

For a compiler rebuild (stage one validated in CI; stage two still under validation, see the audit reports):

```sh
cd upstream
BLOOD_JOBS=1 blood build --dev blood.drive.main -o ../build/enhanced-blood
```

The submodule keeps its upstream license and notices. Licensing of original additions is pending the repository owner's decision.

## Exact expression contract

ASCII integer and finite decimal literals, parentheses, unary plus/minus, addition, subtraction, multiplication, division, and integer exponentiation. Powers associate to the right and bind more tightly than unary signs; `-2^2 = -4`. Inputs are never converted to floating point. `0^0 = 1` follows the underlying rational library's algebraic convention. Division by zero and negative powers of zero are undefined; non-integer powers are unsupported. No implicit multiplication, scientific notation, radicals, functions, general symbolic expressions or natural-language questions yet. Polynomial calculus and linear systems are supported through explicit coefficient/matrix commands. Input length, literal length, parse depth, exponent magnitude and intermediate bit size are restricted to prevent unbounded resource use. Limits are conservative. Status prefixes are machine-readable; CLI process exit is currently zero for mathematical status results.

## Exact algebra and AI tools

Coefficients are supplied in ascending order (constant first). Numbers or rational expressions may be used as scalar arguments.

~~~sh
./build/exact poly-diff 2 1 2 3 4
# EXACT COEFFS [6,24]  (6 + 24*x)
./build/exact poly-integrate 1 1 2 3
# EXACT COEFFS [0,1,1,1]  (x + x^2 + x^3)
./build/exact poly-at 1/2 1 2 3
# EXACT 11/4
./build/exact linear 2 2 1 2 5 3 -1 4
# EXACT UNIQUE particular=[13/7,11/7] ...
./build/exact --json '1/3'
# {"status":"EXACT","kind":"rational","value":"1/3"}
python3 scripts/ai-inspect.py
bash scripts/benchmark-pow.sh
~~~

Matrix input is row-major, with the final entry of each row the right-hand side. The solver verifies every certificate against the original input before emitting EXACT or PROVEN_UNSAT. All exact numeric JSON values are strings so that AI tools and JavaScript clients preserve arbitrary precision. Integration returns the canonical antiderivative with integration constants set to zero; its general family adds a polynomial of degree less than the integration order.

To build and validate an Enhanced Blood toolchain using the baseline compiler and patched standard-library source (rather than rebuilding the entire compiler):

~~~sh
bash scripts/test-enhanced-toolchain.sh
~~~

It stages a new sealed standard-library store and runs the exact library tests using that store. Full self-hosting of the compiler is still a separate release gate.


## Code map

~~~sh
./blood-map --html
# Open build/code-map.html; AI-readable graph is build/code-map.json.
./blood-map --focus exact.solve_linear --depth 1
~~~

The map uses Blood compiler bindings, includes private functions and tests, labels conservative call candidates, and provides source paths, signatures, file/module dependencies and compiler hotspot hints. Focus queries read the existing graph snapshot instantly without another compiler invocation. See [code map usage and scope](docs/CODE_MAP.md).

For a resumable compiler-lint audit with per-file coverage counts:

~~~sh
python3 scripts/audit-source.py
~~~

See the audit document for full upstream batch options and execution limits.


### Certified exact algebra (v0.0.4)

~~~sh
./build/exact --json poly-gcd 3 -1 0 1 -1 1
./build/exact --json rational-simplify 3 -1 0 1 -1 1
./build/exact --json quadratic 1 0 -2
~~~

The first command emits Bézout and divisibility witnesses; the second simplifies while preserving excluded denominator roots; the third represents both exact roots of x²-2. These commands extend the existing rational expression grammar rather than changing it.

Exact algebraic real roots: `./build/exact --json real-roots -2 0 0 1` returns a certified defining polynomial and rational isolating interval (not a decimal approximation). See [exact API](docs/EXACT_API.md).

Symbolic rational functions: `./build/exact --json symbolic "(x^2-1)/(x-1)"`, `symbolic-diff 2 "1/(1+x^2)"`, and `symbolic-solve "(x-1)^2/(x-1)*(x+2)"` (safely excludes x=1, returns -2 as an exact isolated root). To inventory all tracked Blood sources and generate lexical hotspot candidates, run `python3 scripts/source-inventory.py`. This is not semantic lint.

Exact rational integration: `./build/exact --json symbolic-integrate '1/(1+x^2)^2'` emits a certified polynomial + proper rational + exact algebraic logarithm RootSum representation. See [integration design](docs/RATIONAL_INTEGRATION_DESIGN.md) and [API](docs/EXACT_API.md).

Certified root details: `./build/exact --json real-roots-details 128 -2 0 1` returns exact algebraic root representations, intervals no wider than 2^-128, and certified multiplicities. Higher-degree nonreal root isolation is still pending.

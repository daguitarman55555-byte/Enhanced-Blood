# Enhanced Blood

Experimental extension of the Blood language for rigorous scientific computing and AI-assisted programming. The complete upstream source is pinned as a Git submodule; enhancements are maintained as reviewable patches until their test and release gates pass.

## Current scope (0.0.1, development)

- Blood 0.0.26 baseline, upstream commit `5e39bf1df33b6f948a10ad29dc8060682bf0233d`.
- Native Blood exact rational expression evaluator; uses upstream `rational` and `std.bigint` rather than floating point.
- Experimental signed power-of-two BigInt exponentiation patch.
- Native tests and an independent deterministic Python Fraction oracle.

This is not a finished compiler or general-purpose mathematical solver. The supported arithmetic subset is evaluated exactly; other forms must not be presented as proven answers. See [roadmap](docs/ROADMAP.md) and [validation](docs/VALIDATION.md).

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

For a compiler rebuild (not yet validated in this environment):

```sh
cd upstream
BLOOD_JOBS=1 blood build --dev blood.drive.main -o ../build/enhanced-blood
```

The submodule keeps its upstream license and notices. Licensing of original additions is pending the repository owner's decision.

## Exact expression contract

ASCII integer and finite decimal literals, parentheses, unary plus/minus, addition, subtraction, multiplication, division, and integer exponentiation. Powers associate to the right and bind more tightly than unary signs; `-2^2 = -4`. Inputs are never converted to floating point. `0^0 = 1` follows the underlying rational library's algebraic convention. Division by zero and negative powers of zero are undefined; non-integer powers are unsupported. No variables, implicit multiplication, scientific notation, radicals, functions, symbolic calculus or natural-language questions yet. Input length, literal length, parse depth, exponent magnitude and intermediate bit size are restricted to prevent unbounded resource use. Limits are conservative. Status prefixes are machine-readable; CLI process exit is currently zero for mathematical status results.

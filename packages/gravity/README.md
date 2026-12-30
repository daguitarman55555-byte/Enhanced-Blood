# Relativistic gravity development package

Native Blood 0.0.26 simulator, validated on the pinned compiler with Clang 19.
This feature branch does not modify main.

## Build and run

From the repository root (initialize the pinned upstream submodule first):

```sh
blood check packages/gravity
blood test --release packages/gravity
mkdir -p build
blood build gravity.main -o "$PWD/build/gravity"
./build/gravity --precision-benchmark 100000
./build/gravity --precision-1pn-benchmark 100000
./build/gravity --solar-system 365 > build/solar-system.json
```

The last command emits a complete 366-frame JSON trajectory for the web viewer.
The initial state contains 10 bodies (Sun, eight planets and Moon), from
JPL Horizons at JD 2460676.5 TDB, in the Solar System barycentric J2000
ecliptic frame in SI units. Giant planets use planetary-system barycenters.
The bundled snapshot was retrieved by the existing fetch script on 2026-12-30.
GM values are approximate constants from that script; initial states are
rounded to f64. This is not a validated replacement for DE ephemerides.

## Two numerical paths

- FP64: direct Newtonian and harmonic-coordinate EIH 1PN accelerations,
  scalar/two-lane/four-lane SIMD, adaptive persistent Dormand–Prince,
  Newtonian Taylor integration, dense output, tangent mechanics, diagnostics,
  and exterior Schwarzschild/Kerr test-particle expressions.
- High precision: signed dyadic fixed point with **448 fractional bits**
  (lattice spacing 2^-448), using the upstream optimized 64-bit-limb BigInt.
  The arithmetic has exact additions/subtractions and sub-ulp scalar rounding
  for multiplication, division and square root. Directed interval operations
  support independent reference enclosures.
- The precision Taylor graph builds once from masses and evaluates nonlinear
  coefficients in topological order. Pair distance jets are shared between
  the Newtonian and velocity-dependent 1PN interaction; convolution is
  incremental and symmetric squares avoid duplicate products. Order 3–64,
  1–64 bodies, reusable coefficient storage and step factors. The interval
  benchmark is independent of the integrator.
- A separate exact Schwarzschild equatorial Binet differential equation
  integrates inverse radius and its derivative with respect to azimuth,
  for timelike or null geodesics (geometric units). Not a Kerr or full
  spacetime field solver.

For high precision choose characteristic length L and time T. Supply
position x/L, velocity v*T/L, gravitational parameter GM*T^2/L^3 and
inverse light-speed square (L/(c*T))^2. State has six entries per body,
[x,y,z,vx,vy,vz]. Zero inverse light-speed square selects Newtonian forces.
Use rational/BigInt constructors, not f64 input. Keep characteristic
quantities O(1); fixed point is an absolute-grid format, not arbitrary
relative precision.

## Measured gate (local x86-64, 2026-12-30)

Blood 0.0.26, bootstrap archive verified against the pinned SHA-256,
Clang/LLD 19.1.7. 11 native release regression tests passed, covering
arithmetic, SIMD/EIH parity, adaptive rejection, Taylor dense interpolation,
Newtonian and 1PN circular analytic references, Schwarzschild circular and
noncircular invariant diagnostics, limb carry/borrow/full product, and solar
trajectory generation.

| Benchmark | Accepted steps | h | Taylor order | Final component error upper bound | Wall time |
|---|---:|---:|---:|---:|---:|
| Newtonian circular test-particle orbit | 100,000 | 2^-16 | 24 | 5177163 / 2^448 (~7.123e-129) | 21.665 s |
| Harmonic central 1PN circular test-particle orbit | 100,000 | 2^-16 | 24 | 5176193 / 2^448 (~7.122e-129) | 68.356 s |

These are actual accepted steps, not interpolated samples. The final
normalized component-wise absolute error is bounded against independently
enclosed closed-form sin/cos reference states using directed interval
arithmetic and 128 terms with an explicit one-ulp alternating-tail bound.
Newtonian circle: radius and frequency are both 1. For the 1PN test,
epsilon=2^-14, omega^2=(1-4*epsilon)/(1-epsilon), with the initial speed
rounded to the lattice. The 1PN reference is the exact circular solution of
the *truncated* 1PN equation; it is not the exact relativistic two-body solution.
The acceptance gate is stricter than 10^-100 (2^-340). Tests also confirmed
366 finite solar-system frames across 10 bodies. Timing is a single run on
the execution host, not a general performance promise.

A CSE/dead-node-elimination/zero-product optimization experiment was rejected:
five alternating 3,000-step runs showed slower median wall times vs baseline
(Newtonian 0.6758 s vs 0.6364 s; 1PN 2.1455 s vs 2.0770 s).

## Limits and open validation gates

- The Taylor tail used for step acceptance is a heuristic, not a rigorous
  a priori enclosure of general trajectories. The analytic-reference results
  above are endpoint checks for two specified workloads only. No universal
  10^-100 global-error guarantee for arbitrary trajectories, large N, close
  encounters, or a longer physical interval is claimed.
- General relativity model error (omitted higher PN orders, spin/multipoles,
  tides, radiation and other physics) is separate from numerical error.
  Neither 1PN nor any finite decimal ephemeris is exact physical reality.
- Newtonian/1PN point masses require weak fields and noncoincident bodies;
  the precision solver rejects zero distance at jet initialization but does
  not yet certify separation throughout a step. FP64 kernels require validated
  inputs. No numerical-relativity Einstein field-equation solver is included.
- The viewer's texture source returned a site-verification response rather
  than images during this run. No fabricated textures were committed.
- Remaining research: adaptivity with rigorous defect enclosure and
  amplification bounds, verified close-encounter regularization, strong-field
  Kerr integration, broader multi-body long-horizon convergence, multi-core
  benchmarks, and comparison against withheld Horizons observations.

Branch-only CI runs the compiler, native tests, both full precision gates,
and the solar-system output contract.

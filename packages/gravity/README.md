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
./build/gravity --certified-benchmark 100000
./build/gravity --certified-1pn-benchmark 100000
./build/gravity --certified-3body-benchmark 1000
./build/gravity --solar-system 365 > build/solar-system.json
```

The solar-system command emits a complete 366-frame JSON trajectory for the web viewer.
The initial state contains 10 bodies (Sun, eight planets and Moon), from
JPL Horizons at JD 2460676.5 TDB, in the Solar System barycentric J2000
ecliptic frame in SI units. Giant planets use planetary-system barycenters.
The bundled snapshot was retrieved by the existing fetch script on 2026-12-30.
GM values are approximate constants from that script; initial states are
rounded to f64. This is not a validated replacement for DE ephemerides.

## Numerical paths

- FP64: direct Newtonian and harmonic-coordinate EIH 1PN accelerations,
  scalar/two-lane/four-lane SIMD, adaptive persistent Dormand–Prince,
  Newtonian Taylor integration, dense output, tangent mechanics, diagnostics,
  and exterior Schwarzschild/Kerr test-particle expressions.
- High precision: signed dyadic fixed point with **448 fractional bits**
  (lattice spacing 2^-448), using the upstream optimized 64-bit-limb BigInt.
  The arithmetic has exact additions/subtractions and sub-ulp scalar rounding
  for multiplication, division and square root. Directed interval operations
  support independent reference enclosures and verified integration.
- The precision Taylor graph builds once from masses and evaluates nonlinear
  coefficients in topological order. Pair distance jets are shared between
  the Newtonian and velocity-dependent 1PN interaction; convolution is
  incremental and symmetric squares avoid duplicate products. Order 3–64,
  1–64 bodies, reusable coefficient storage and step factors. Convolutions
  fuse integer products before rounding; interval multiplication selects
  exact extremal products by sign. The analytic interval oracle is independent
  of the point integrator.
- A separate exact Schwarzschild equatorial Binet differential equation
  integrates inverse radius and its derivative with respect to azimuth,
  for timelike or null geodesics (geometric units). Not a Kerr or full
  spacetime field solver. See the separate nonlinear field kernels below.

For high precision choose characteristic length L and time T. Supply
position x/L, velocity v*T/L, gravitational parameter GM*T^2/L^3 and
inverse light-speed square (L/(c*T))^2. State has six entries per body,
[x,y,z,vx,vy,vz]. Zero inverse light-speed square selects Newtonian forces.
Use rational/BigInt constructors, not f64 input. Keep characteristic
quantities O(1); fixed point is an absolute-grid format, not arbitrary
relative precision.

## Verified Taylor integration

`certified_taylor.blood` uses a strict Picard tube to establish existence
and containment across one step. A degree-(p+1) Taylor coefficient evaluated
on that entire tube encloses the Lagrange remainder; the degree-p coefficients
are evaluated on the incoming state enclosure. Outward-rounded interval
arithmetic propagates truncation, initial-condition uncertainty and arithmetic
roundoff together. Each accepted endpoint satisfies the caller's width limit.
It may return false or signal a singular interval rather than make an
unsupported precision claim. This enclosure covers the mathematical ODE
with exact dyadic graph parameters, not unknown physical or parameter error.
It does not use the point integrator's heuristic tail acceptance.

`certified_advance` adaptively subdivides an exact dyadic horizon on a
failed proof, with bounded depth and trial counts. Substeps sum exactly
to the requested horizon. It commits state only if all substeps succeed;
otherwise it rolls back both state and accepted-step count. Provisional
substeps are reported separately. This improves difficult-step handling
without promising that interval wrapping can always be overcome.

## New nonlinear mechanics and field evolution

- `binary_pn.blood`: comparable-mass harmonic-coordinate conservative 2PN
  relative motion, with optional leading dissipative 2.5PN radiation
  reaction and symmetric mass ratio 0 through 1/4. Source:
  [Blanchet & Iyer, 2003, Eqs. (3.16–3.18)](https://doi.org/10.1088/0264-9381/20/4/309).
  The 2PN radial velocity fourth-power term uses the primary reference's
  mass-ratio dependence (1-3 eta), not the conflicting secondary-review sign.
  It is a six-component relative orbit, not general N-body 2PN or an
  individual-body barycentric reconstruction.
- `schwarzschild_precision.blood`: exact exterior isotropic-coordinate
  Schwarzschild test-particle geodesic, with consistent isotropic 2PN
  truncation and an independently enclosed circular-speed formula.
  Horizon/interior is outside the coordinate chart's supported domain.
- `regularization.blood`: Levi-Civita planar Newtonian isolated two-body
  Sundman time transform. It integrates through a point collision in
  regularized coordinates and certifies elapsed physical time. Physical
  velocity is undefined at the collision itself; no relativistic N-body
  collision/merger model is implied.
- `adm.blood`: 3D periodic Cartesian nonlinear Einstein ADM evolution
  with six independent spatial-metric and six extrinsic-curvature
  components, in synchronous gauge, with optional coupled massless scalar
  matter. Fourth-order centered finite differences and RK4; Hamiltonian
  and momentum constraint diagnostics; rejection on invalid metric/CFL.
  Validated against Minkowski, Kasner, conformal Ricci curvature, and the
  homogeneous spatially flat scalar-field FRW solution.
- `gowdy.blood`: nonlinear unpolarized T^3 Gowdy vacuum waves in areal
  time, both polarization variables and metric constraint. Tested against
  an analytic inhomogeneous standing-wave solution and fourth-order
  refinement. See [Ringström, 2010](https://doi.org/10.12942/lrr-2010-2).

These are native Blood library APIs sharing the same high-precision jet
workspace for the particle models. The field kernels use FP64 and are
separate from the particle integration and solar viewer; they are not
coupled to the point-mass solar-system trajectory.

## Measured gate (local x86-64, 2026-12-30)

Blood 0.0.26, pinned compiler archive verified against SHA-256,
Clang/LLD 19.1.7. **28 native release regression tests passed.**

All particle precision gate steps use h=2^-16, Taylor order 24, a
448-bit dyadic lattice, and tolerance 2^-340 < 10^-100.

| Workload | Accepted steps | Final normalized component error or enclosure width |
|---|---:|---:|
| Newtonian point Taylor vs analytic circular reference | 100,000 | 5071882 / 2^448 (~6.978e-129) error |
| Harmonic central 1PN point Taylor vs analytic circular reference | 100,000 | 5069977 / 2^448 (~6.975e-129) error |
| Certified Newtonian circular trajectory | 100,000 | 277948540147 / 2^448 (~3.824e-124) endpoint width |
| Certified harmonic central 1PN circular trajectory | 100,000 | 279361732171 / 2^448 (~3.844e-124) endpoint width |
| Certified interacting noncoplanar 1PN three-body system | 1,000 | ~4.542e-124 maximum endpoint width; 165082984973 / 2^448 (~2.271e-124) final midpoint error |

The nominal benchmarks use an independent directed-interval sin/cos oracle.
The Newtonian radius and frequency are 1. In the 1PN test epsilon=2^-14
and omega^2=(1-4 epsilon)/(1-epsilon). The certified run encloses the exact
initial speed, whereas the point integrator starts from a rounded speed.
The 1PN reference is the exact solution of a truncated equation, not exact
general relativistic motion. The three-body run uses exact dyadic masses
and initial positions and velocities and no analytic-orbit assumption.

### Multiprecision optimization

Five alternating isolated runs, median elapsed wall time on the same host
and compiler; point tests 3,000 steps, certified tests 200 steps.

| Workload | Before | After | Speedup |
|---|---:|---:|---:|
| Point Newtonian | 0.6415 s | 0.5750 s | 1.116x |
| Point 1PN | 2.0617 s | 1.8979 s | 1.086x |
| Certified Newtonian | 0.5800 s | 0.4080 s | 1.422x |
| Certified 1PN | 1.8485 s | 1.1672 s | 1.584x |

Full-run timings depend on concurrent work and are not a universal
performance guarantee. The certified Newtonian 100,000-step run completed
in 240.819 s while other jobs were executing; the 100,000-step certified
1PN run completed in 679.160 s. Both covered 1.52587890625 normalized time
units with all 100,000 accepted endpoint widths below 2^-340.
The prior CSE/dead-node
experiment was rejected after slower measurements.

### Viewer assets

Eleven versioned realistic Solar System Scope maps (ten 2048x1024 body
maps and one 2048x125 transparent Saturn ring map) were retrieved from
Wikimedia Commons. The originals are CC BY 4.0 and their SHA-256 values,
source URLs and attribution are stored in `textures/manifest.json`.
The web viewer maps Saturn's radial UVs explicitly; see its README.
The renderer is the existing JavaScript/Three.js frontend; all new
physics kernels are written in Blood. The asset recovery script is tooling,
not a second physics implementation.

## Limits and remaining validation gates

- No universal 10^-100 guarantee for arbitrary chaotic N-body trajectories.
  The certificate bounds each accepted endpoint, and refuses if it cannot
  prove the requested enclosure. Interval wrapping and singularities can
  limit long integrations. Arbitrary real initial conditions and parameter
  uncertainties are not covered by silently rounding them to a dyadic grid.
- No finite PN order or finite-precision ephemeris gives exact physical
  accuracy; spin, multipoles, tides, radiation and additional bodies
  remain model choices. General N-body 2PN/2.5PN, higher radiation-reaction orders, and
  relativistic close encounters remain unimplemented.
- ADM is weakly hyperbolic in the implemented gauge. Its CFL guard is not
  a theorem of stability; long-running strong-field simulations need a
  well-posed formulation such as BSSN/CCZ4, constraint-satisfying compact
  object initial data, gauge control, mesh refinement and boundary handling.
  Gowdy has two Killing symmetries. Neither solver is a production merger
  simulator or a validated 3D Einstein–point-mass coupled solver.
- Field discretization error is FP64 and fourth order on tested solutions;
  the 448-bit particle certificates are not transferred to the PDEs.
- The real solar system remains an FP64 trajectory initialized from a
  finite-accuracy Horizons snapshot. Validate against withheld ephemeris
  epochs before navigation-grade use.

Branch-only CI validates native tests, the two 100,000-step point gates,
short certified regressions (full circular certificate gates on a manual
workflow run), asset checksums and the 366-frame solar output contract.

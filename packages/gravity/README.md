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

The solar-system command emits a complete 366-frame JSON trajectory for
the web viewer. The solver integrates **18 bodies**: Sun, eight planets,
Moon, Pluto, Ceres, Vesta, Pallas, Hygiea, Davida, Interamnia and Europa.
The first ten remain visible in the existing viewer output. Mars, giant
planets and Pluto use system barycenters. Initial vectors are geometric
SSB ecliptic J2000, JD 2460676.5 TDB, SI units, from JPL Horizons. Planetary
GM values use the published DE440 table, and asteroid GM values use the
NAIF `gm_de440.tpc` kernel. Pinned decimal records with source queries
are in `reference/horizons-validation.json` and `reference/perturbers.json`.

The extended FP64 model includes Sun and Earth exterior zonal J2 forces
with equal/opposite translational reaction, a fixed mean Earth pole
precessed to the initial epoch, and a fixed solar spin pole. The solar
quadrupole is approximate (2.2e-7); Earth uses the DE430 reference
J2=0.00108262545. These are finite physical models, not DE440 itself.

Command options (the optional final argument is SIMD width 1, 2 or 4):

```sh
./build/gravity --solar-system 365 2 > build/solar-system.json
./build/gravity --solar-system-refined 365 2 > build/solar-refined.json
./build/gravity --solar-system-fast 365 2 > build/solar-fast.json
./build/gravity --solar-system-point 365 2 > build/solar-point.json
./build/gravity --solar-system-no-asteroids 365 2 > build/solar-no-asteroids.json
python3 packages/gravity/reference/validate_ephemeris.py build/solar-system.json build/solar-refined.json
./build/gravity --adm-benchmark 16 100
```

Default: 1e-12 relative tolerance, max timestep 3600 s, two-lane SIMD
(the fastest median on this host). Refined: 1e-14, 1800 s. Fast preview:
1e-12, 10800 s. Point mode disables J2. No-asteroids mode excludes seven
perturbers but retains Pluto. These mode names describe the model, not
accuracy guarantees. The planetary point-mass acceleration follows
[Park et al. 2021 DE440/441, Eq. (27)](https://doi.org/10.3847/1538-3881/abd414)
with GR parameters beta=gamma=1 and Newtonian order reduction of source
accelerations. The physical model is not the full DE440 force model.
Sources: [JPL GM table](https://ssd.jpl.nasa.gov/astro_par.html),
[NAIF GM kernel](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/gm_de440.tpc),
[DE430/431 extended-body parameters](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/spk/planets/de430_and_de431.pdf).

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
  of the point integrator. Interval convolutions now accumulate exact
  unscaled endpoint extremes and round outward once. The integer square
  root uses an exact native-word upper seed and corrects by integer Newton
  iteration. Constant step factors and successful tube k=0 evaluation are
  reused. `precision_zero_subspace` proves exact invariant-zero components
  from the jet DAG and specializes the model without an approximate cutoff;
  any attempted off-subspace reuse is rejected. This is appropriate e.g.
  for planar or stationary components, not arbitrary small coordinates.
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
Clang/LLD 19.1.7. **36 native release regression tests passed.**

All particle precision gate steps use h=2^-16, Taylor order 24, a
448-bit dyadic lattice, and tolerance 2^-340 < 10^-100.

| Workload | Accepted steps | Final normalized component error or enclosure width |
|---|---:|---:|
| Newtonian point Taylor vs analytic circular reference | 100,000 | 5071882 / 2^448 (~6.978e-129) error |
| Harmonic central 1PN point Taylor vs analytic circular reference | 100,000 | 5069977 / 2^448 (~6.975e-129) error |
| Certified Newtonian circular trajectory | 100,000 | 277948271287 / 2^448 (~3.824e-124) endpoint width |
| Certified harmonic central 1PN circular trajectory | 100,000 | 279361428701 / 2^448 (~3.844e-124) endpoint width |
| Certified interacting noncoplanar 1PN three-body system | 1,000 | ~4.542e-124 maximum endpoint width; 165082984970 / 2^448 (~2.271e-124) final midpoint error |

The nominal benchmarks use an independent directed-interval sin/cos oracle.
The Newtonian radius and frequency are 1. In the 1PN test epsilon=2^-14
and omega^2=(1-4 epsilon)/(1-epsilon). The certified run encloses the exact
initial speed, whereas the point integrator starts from a rounded speed.
The 1PN reference is the exact solution of a truncated equation, not exact
general relativistic motion. The three-body run uses exact dyadic masses
and initial positions and velocities and no analytic-orbit assumption.

### Optimization pass 3: measured speed and accuracy

The following medians compare the previous branch revision (874902d) with
the new optimized builds on the same x86-64 execution host. Concurrent host
work caused timing noise, so these are workload-specific observations, not
universal speed promises. Particle runs use three alternating comparisons;
ADM and EIH backend comparisons use five. Raw timings and error outputs
are recorded in `reference/optimization-pass3-results.json`.

| Workload | Before | After | Speedup |
|---|---:|---:|---:|
| Point Newtonian (3,000 steps) | 0.868 s | 0.858 s | 1.01x |
| Point 1PN (3,000 steps) | 2.683 s | 1.723 s | 1.56x |
| Certified Newtonian (200 steps) | 0.582 s | 0.367 s | 1.59x |
| Certified 1PN (200 steps) | 1.395 s | 0.791 s | 1.76x |
| Certified interacting 3-body (50 steps) | 2.612 s | 2.088 s | 1.25x |
| ADM coupled FRW (16^3 grid, 100 steps) | 1.978 s | 0.832 s | 2.38x |
| Same extended solar model, 1,095 days, cached EIH speed squares | 0.980 s | 0.859 s | 1.14x |

The full 100,000-step certified Newtonian run measured 169.921 s
(previously 240.819 s); full 1PN measured 407.671 s (previously 679.160 s).
Both point gates retained exactly the same integer error numerators as
the preceding revision. All four long runs used the new arithmetic and
invariant specialization before the final mathematically equivalent
integer-square-root seed tightening; the final code passed its native
floor-square-root regression suite and certificate smoke tests.
These cover 1.52587890625 normalized time units, not 100,000 physical years.

The ADM benchmark retained identical numeric outputs
(maximal field error 1.4769435674466536e-14, Hamiltonian residual
2.3425705819590803e-14, momentum residual zero). Ricci symmetry now
reduces nine evaluations to six, traces and spatial stencils are cached,
and covariant derivatives are shared among momentum components.
Stencil cache costs additional O(grid cells) memory. A non-diagonal 3D
metric test compares the optimized Ricci to the original full tensor
calculation, and the fourth-order convergence tests remain in place.

The 1PN persistent integrator now rejects a calculation when local speed
exceeds 0.1c or total Newtonian potential exceeds 0.01c^2, or inputs or
forces are invalid. These are conservative engineering domain limits,
not certified physical error estimates. New regression tests compare EIH
tangent mechanics to a centered independent difference and verify the
leading relativistic perihelion advance of an eccentric test orbit.

### Independent Horizons comparison

These position errors at day 365 use the same geometric barycentric
TDB epoch and frame; the later Horizons observations are not used as
integration input or fitted to the model. During development they were
used for validation and model selection; they are not a blind final test.
The default model is compared with a more finely stepped run at every
daily output epoch. Their maximum separation was 0.471 m, much smaller
than the remaining physical-model discrepancies.

| Body | Previous model (m) | New model (m) |
|---|---:|---:|
| Sun | 153.896 | 19.832 |
| Mercury | 297.229 | 26.344 |
| Venus | 137.360 | 20.645 |
| Earth | 461.272 | 45.577 |
| Moon | 17011.708 | 661.935 |
| Mars | 3667.903 | 79.537 |
| Jupiter | 148.202 | 68.590 |
| Saturn | 41.576 | 4.094 |
| Uranus | 19.444 | 30.412 |
| Neptune | 64.077 | 72.405 |

Unweighted RMS position discrepancy over the ten visible bodies fell
from 5,506.57 m to 214.23 m (25.7x improvement); eight of ten improved.
Uranus and Neptune worsened slightly, and the Moon remains the largest
error. The new model adds eight gravitating bodies and tighter steps:
the previous one-year run median was 0.023 s; the new default median
was 0.409 s, fast preview 0.150 s and refined 0.713 s. The stronger model
is more costly, so the separate same-model EIH benchmark, not the old
10-body runtime, isolates the kernel speedup.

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
  accuracy; full spin dynamics, higher multipoles, lunar libration, tides,
  radiation, and remaining small-body perturbations are omitted. General N-body 2PN/2.5PN, higher radiation-reaction orders, and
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
  epochs beyond the three validation dates before navigation-grade use.

Branch-only CI validates native tests, the two 100,000-step point gates,
short certified regressions (full circular certificate gates on a manual
workflow run), asset checksums, external ephemeris/refinement comparison,
nonlinear ADM benchmark and the 366-frame solar output contract.

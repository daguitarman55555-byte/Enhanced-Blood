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

The default solar-system command emits one frame per simulated day for the
existing ten-body viewer. It now integrates **384 bodies**: the Sun, eight
planetary systems, the Earth-specific Moon, Pluto, and the complete
JPL 373-perturber catalog (343 main-belt asteroids + 30 KBOs).
A 36-point prescribed rotating ring represents remaining Kuiper Belt mass.
All Newtonian pair interactions are retained. The default four-lane mode
omits direct minor-minor 1PN interactions, retaining all major-major and
major-minor 1PN interactions and full Newtonian potentials/accelerations
in the EIH correction. Use `--solar-system-all-full-pn` for full EIH.
Mars, giant planets and Pluto are system barycenters, not individually
resolved satellites. The former 81/117-body models remain available.

Initial vectors are geometric SSB ecliptic J2000, JD 2460676.5 TDB, SI,
from JPL Horizons. The model includes:

- Harmonic-coordinate EIH 1PN gravity with GR parameters beta=gamma=1.
- DE440 exterior Sun J2; Earth J2--J5; lunar degree/order 2--6
  unnormalized spherical harmonics. Cartesian solid harmonics remain
  regular at the poles; a separate Legendre recurrence accelerates
  zonal-only fields. All figure forces include translational reactions.
- Earth degree-two tides from Moon and Sun in three response orders,
  each with its own orbital and rotational lag; lunar tide from Earth.
  Relative retarded positions are approximated by local second-order
  extrapolation, not a solved time-delay differential equation.
- Leading solar Lense--Thirring correction and solar radiation pressure
  on Earth and Moon, with the small DE440 radiation fractions.
- Lunar principal-axis attitude from the official DE440 type-2 binary
  PCK, evaluated in native Blood with Clenshaw recurrence and converted
  to the ecliptic frame. The 459 embedded eight-day records cover the
  supported 3660-day simulation window. The default uses prescribed PA for highest ephemeris fidelity.
  `--solar-system-rigid` instead initializes a quaternion and body angular
  velocity from the PCK (analytic Chebyshev derivative) and integrates both
  with Euler rigid-body dynamics at the same DP stages as translation.
  Figure and delayed-tide torque are equal and opposite to orbital torque.
  It is an approximation to the Moon's mantle/fluid-core dynamics, not an
  exact DE440 lunar rotation solver.

The constants are pinned in `reference/de440-physical-constants.json`,
`reference/main-belt-40.json`, `reference/kuiper-perturbers.json`,
`reference/lunar-pa-manifest.json` and the previous initial-state archives.
The native PA data can be regenerated from the original kernel with
`python3 packages/gravity/reference/extract_lunar_pa.py /path/to/moon_pa_de440_200625.bpc`.
The source hash is recorded; the generator copies binary64 coefficients
without curve fitting. Future Horizons position samples are never used as trajectory input.
The complete perturber catalog is in `reference/all-perturbers.json`,
including per-record SHA-256, original GM and byte ranges. Regenerate with
`python3 packages/gravity/reference/extract_all_perturbers.py /path/to/SB441_IOM392R-21-005_perturbers.pdf`.
It downloads only the required byte ranges from JPL's
[373-body SPK](https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/sb441-n373s.bsp)
and uses the [JPL GM memorandum](https://ssd.jpl.nasa.gov/ftp/eph/small_bodies/asteroids_de441/SB441_IOM392R-21-005_perturbers.pdf);
the source is DE441 small-body states with the same DE440/441 perturber
mass catalog, transformed to the pinned barycentric initial Sun state.

Command options (full EIH and legacy profiles allow SIMD width 1, 2 or 4; optimized 384-body profiles require width 4):

```sh
./build/gravity --solar-system 730 > build/solar-system.json
./build/gravity --solar-system-refined 730 > build/solar-refined.json
./build/gravity --solar-system-balanced 365 > build/solar-balanced.json
./build/gravity --solar-system-all-fast 365 > build/solar-all-fast.json
./build/gravity --solar-system-all-full-pn 7 > build/solar-full7.json
./build/gravity --solar-system-all 7 > build/solar-prefix7.json
./build/gravity --solar-system-rigid 30 > build/solar-rigid30.json
python3 packages/gravity/reference/validate_all_ephemeris.py build/solar-system.json build/solar-full7.json build/solar-prefix7.json build/solar-rigid30.json
./build/gravity --solar-system-pa 730 > build/solar-pa.json
./build/gravity --solar-system-pa-refined 730 > build/solar-pa-refined.json
./build/gravity --solar-system-pa-integrated 730 > build/solar-integrated-ring.json
python3 packages/gravity/reference/validate_physical_ephemeris.py build/solar-pa.json build/solar-pa-refined.json build/solar-integrated-ring.json
./build/gravity --solar-system-fast 365 > build/solar-fast.json
./build/gravity --solar-system-legacy 365 > build/solar-legacy.json
./build/gravity --solar-system-legacy-refined 365 > build/solar-legacy-refined.json
python3 packages/gravity/reference/validate_ephemeris.py build/solar-legacy.json build/solar-legacy-refined.json
./build/gravity --adm-benchmark 16 100
```

Default: 1e-12 relative tolerance, max timestep 3600 s, four-lane SIMD.
Refined: 1e-14, 1800 s. Balanced: all 384 bodies, 1e-13, 7200 s. All-fast: all 384 bodies, 1e-12, 10800 s. Legacy fast preview: 32 integrated bodies, approximate
IAU orientation, 1e-12, 10800 s maximum; it omits the full Kuiper ring.
Legacy and legacy-refined preserve the previous 18-body Sun/Earth J2
model and two-lane default. Point and no-asteroids retain their former
legacy semantics. Other diagnostic profiles: `--solar-system-figures`
(18 bodies), `--solar-system-physical` (32), `--solar-system-more-bodies`
(32, legacy forces), `--solar-system-kuiper` (57), `--solar-system-ring`
(93), `--solar-system-large-belt` (81), `--solar-system-large-ring`
(117), `--solar-system-prescribed-ring` (81), with IAU lunar attitudes
rather than the PA kernel. The `--solar-system-pa` mode preserves the previous 81-body default.

All force-law changes invalidate FSAL; time-varying forces use the
accepted TDB clock plus each RK stage's fractional time. Rejected
trials never advance that clock. Harmonic round-invisibility screening
uses conservative recurrence bounds and is regression-tested against
explicit FP64 additions. It is not an arbitrary accuracy cutoff or
an interval certificate.

Sources: [DE440/441 dynamics (Park et al. 2021)](https://doi.org/10.3847/1538-3881/abd414),
[DE440 raw constants](https://ssd.jpl.nasa.gov/ftp/eph/planets/ascii/de440/header.440),
[NAIF PCK documentation](https://naif.jpl.nasa.gov/pub/naif/toolkit_docs/C/req/pck.html),
[NAIF lunar PA kernel](https://naif.jpl.nasa.gov/pub/naif/generic_kernels/pck/moon_pa_de440_200625.bpc).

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

### Historical pass-3 Horizons comparison (legacy profile)

These position errors at day 365 use the same geometric barycentric
TDB epoch and frame; the later Horizons observations are not used as
integration input or fitted to the model. During development they were
used for validation and model selection; they are not a blind final test.
The then-default 18-body model is compared with a more finely stepped run at every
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

## Pass 4: higher-fidelity solar model and vacuum BSSN

The previous 81-body default, in addition to the 2025 start epoch and days 1, 30, and
365, was tested against new independent Horizons position observations
on days 7, 90, 180, and 730. These dates were consulted during physics
model selection; do not call them a blind holdout after development.
Representative results (unweighted RMS, meters) are in
`reference/physical-pass-results.json`. The PA attitude data come from
JPL independently of the propagated translational state, so this is
not a self-contained lunar rotational integration.

A separate experimental 3D nonlinear vacuum BSSN solver in
`bssn.blood` evolves conformal metric, trace-free extrinsic curvature,
conformal factor, trace K, independent contracted connection and 1+log
lapse in a zero-shift periodic chart. It includes connection-constraint
damping, determinant/trace projection, reusable RK4 buffers, a lapse
and light-speed CFL guard, and ADM Hamiltonian/momentum plus connection
diagnostics. Native tests cover non-diagonal ADM/BSSN round-trip,
algebraic projection, Minkowski, nonlinear Kasner, static nonuniform
flat chart, and a weak transverse-traceless wave. There is no shift
driver, matter coupling, open boundary, mesh refinement, puncture data
or strong-field merger validation in pass 4. The implementation is experimental,
not production-grade numerical relativity.

## Pass 5: full perturber catalog, independent spin, and parameter certificates

Measured on the same hosted CPU (single runs; some concurrent), the full
catalog reduced 365-day RMS from 30.477 m to 3.510 m and 730-day RMS
from 58.185 m to 6.262 m. Mars and Saturn one-year errors are 3.639 m
and 0.073 m. The 7-day optimized/full EIH visible positions were identical
in FP64 (not a universal truncation bound). Balanced and all-fast trade
steps for runtime; see `reference/full-catalog-results.json`.
Independent lunar rotation has a 365-day max axis chord of about
3.774e-6 (about 0.78 arcsec). PCK is used after initialization only as an
output validation reference in that mode.

`puncture.blood` adds analytic time-symmetric Brill–Lindquist vacuum
initial data for multiple punctures with derivatives, analytic constraint
residual and a single-hole areal-radius check. `bssn.blood` adds optional
sixth-derivative Kreiss–Oliger dissipation for its periodic fourth-order
scheme. This is initial-data and stability infrastructure, not a
validated puncture evolution or moving-puncture merger implementation:
the periodic, zero-shift evolution cannot be applied directly to isolated
asymptotically flat punctures.

`--certified-solar-reduced N` integrates a Sun–Mercury–Earth point-mass
EIH system in AU/day units, with mass and inverse-c² values as zero-RHS
jet inputs. The exact supplied decimal initial vectors and normalized
rational parameters are enclosed outward, not converted through FP64.
The certificate covers this reduced ODE only, not omitted planets,
real measurement uncertainty, or the 384-body production model.
The timestep is 2^-16 day and precision is 448 fractional bits.
The command caps N at 100000; a cap is not a demonstrated 100000-step proof.

Compatibility: pinned Blood 0.0.26 and isolated Enhanced-Blood v0.0.10
standard-library candidate (audit branch 189a4bcd) both build and pass
the native suite. No compiler pin or main branch is changed.

## Limits and remaining validation gates

- No universal 10^-100 guarantee for arbitrary chaotic N-body trajectories.
  The certificate bounds each accepted endpoint, and refuses if it cannot
  prove the requested enclosure. Interval wrapping and singularities can
  limit long integrations. Arbitrary real initial conditions and parameter uncertainties require explicit intervals; the new parameter-state graph supports outward enclosures of rational inputs.
- No finite PN order or finite-precision ephemeris gives exact physical
  accuracy. Full coupled spin/mantle/core evolution, additional multipoles,
  detailed Earth orientation and tide history, unresolved satellite dynamics and exact ring geometry are
  outstanding. General N-body 2PN/2.5PN, higher radiation-reaction orders, and
  relativistic close encounters remain unimplemented.
- ADM is weakly hyperbolic in the implemented gauge. Its CFL guard is not
  a theorem of stability; long-running strong-field simulations need a
  well-posed formulation such as BSSN/CCZ4, constraint-satisfying compact
  object initial data, gauge control, mesh refinement and boundary handling.
  Gowdy has two Killing symmetries. The experimental BSSN solver is a
  meaningful additional formulation but has not been established as
  production-grade. None is a validated 3D Einstein–point-mass coupled solver.
- Field discretization error is FP64 and fourth order on tested solutions;
  the 448-bit particle certificates are not transferred to the PDEs.
- The real solar system remains an FP64 trajectory initialized from a
  finite-accuracy Horizons snapshot. Eight position dates over two years
  are not a universal error guarantee or navigation-grade certification.

Branch-only CI validates native tests, the two 100,000-step point gates,
short certified regressions (full circular certificate gates on a manual
workflow run), asset checksums, external ephemeris/refinement comparison,
nonlinear ADM benchmark, experimental vacuum BSSN tests, the legacy
366-frame solar output contract and the high-fidelity 731-frame default,
refined and independently integrated ring comparison; full-catalog external accuracy, prefix/full agreement, independent spin, and rational-input certificate checks.

## Pass 6: large-N tree backend and offline observatory

The previous dense distance cache requires N² binary64 entries. The new
native sparse path stores only the M×N major-source rows plus linear-size
tree, state and stage arrays (M=11 for solar scenes). Its mass-stratified
binary spatial forest groups distant minor bodies; near interactions use
four-lane SIMD. Major-source Newtonian interactions and their reaction
forces are direct, and EIH includes all direct pairs having a major body.
The DE440 figures, delayed tides, prescribed PA, solar spin,
radiation and ring are retained via the sparse major-source cache.

Each node has a GM-weighted center and enclosing radius R. For distance
d>2R from its center, the acceleration and potential truncation estimates
are 16 GM R²/(d-R)^4 and 2 GM R²/(d-R)^3. They conservatively bound the
real-arithmetic Taylor remainder of a monopole with zero dipole;
the per-target sum is limited to the specified relative/absolute budget.
These are analytic spatial bounds evaluated in FP64, **not** directed
interval certificates, not full EIH error bounds, and not a guarantee
on trajectory error. Opening is disabled for nodes containing the target;
near sources resolve directly, without gravitational softening. Grouped
minor-minor forces are not exactly pairwise antisymmetric; a direct mode
is available for conservation-critical validation.

The tree has typical somewhat-subquadratic to near N log N work for
well-distributed, weak minor-body populations; worst-case traversal is
still quadratic. Small systems or tight tolerances can be slower than
dense SIMD. Only the sparse backend has linear-in-N workspace for fixed M.

```sh
./build/gravity --solar-large 384 365 > build/catalog.json
./build/gravity --solar-large 2048 14 > build/massive.json
./build/gravity --solar-large-strict 4096 1 > build/strict.json
./build/gravity --solar-large-direct 4096 1 > build/direct.json
./build/gravity --solar-tracers 20000 1 > build/tracers.json
```

The CLI supports 384–20,000 bodies, one-day samples and up to 800,000
body-frame records per export. The usual tree tolerance is 1e-9 of the
direct major-body Newtonian acceleration magnitude/potential; strict
selects 1e-12. The adaptive DP5(4) tolerance is 1e-13 with a 7200 s maximum
step and independent position/velocity absolute tolerances. The 384 JPL
catalog bodies are unchanged; additional massive bodies are deterministic
synthetic main-belt initial conditions sharing 1e9 m³/s² of GM. Additional
tracer bodies have zero GM, receive gravity, and exert none. Neither set
represents thousands of observed asteroids. To integrate user-supplied
same-epoch observations, append their SI `Body` states and GM values to
the catalog and call `large_solar_sampler_from_state`. For general scenes
use `persistent_tree_integrator` or `persistent_tree_with_floors`, supplying
a major prefix length and (for the latter) absolute acceleration and
potential floors. A zero major count gives Newtonian dynamics only.

See `viewer/README.md` for an offline visualization with all exported
bodies and embedded realistic textures, camera controls, focus/search,
timeline and trajectory import. The physical engine remains Blood;
JavaScript is presentation only. Benchmarks and direct-reference
comparisons are recorded in `reference/large-n-results.json`.

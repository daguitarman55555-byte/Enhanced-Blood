# Gravity prototype (unvalidated)

Native Blood FP64 force kernel and fixed-central-mass 1PN RK4 test-particle integrator.
SI units; mu = G M. No collision handling; inputs must be finite, noncoincident,
and in the weak-field slow-motion regime. The Newtonian kernel is direct O(N²)
for all bodies. The 1PN correction is NOT the full EIH system. The demo is a
Mercury-like orbit, not a JPL ephemeris.

Release gates: compile with pinned Blood 0.0.26, verify RK4 convergence,
Mercury perihelion advance, Newtonian limit, conservation and collision rejection.
Then implement full EIH, adaptive integration, barycentric ephemeris initialization,
Kerr/Schwarzschild geodesics and performance benchmarks. No measured speed or
accuracy claims yet. Main workspace remains unchanged pending validation.

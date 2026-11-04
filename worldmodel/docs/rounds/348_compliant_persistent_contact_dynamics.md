# Round 348: compliant persistent contact dynamics

## Result

Accepted: **PASS, 12/12 sealed gates**. Canonical evidence is
`data/round-348-compliant-persistent-contact-dynamics.json`.

## Model and certificate

ABI v18 evolves finite-duration contact in local contact coordinates using normal
deformation, tangential elastic displacement, cumulative plastic slip, stored
energy, and cumulative dissipation. The implicit update is coupled by ABI v17's
dense body-derived mobility `W = J M^-1 J^T`. A scale-dependent relaxed fixed-point
iteration closes the unilateral normal and Coulomb elastoplastic laws without heap
allocation; results are committed only after convergence and physics checks.

The normal force is a unilateral Kelvin-Voigt law. Tangential force is obtained by
projecting the elastic-viscous trial force onto the Coulomb disk. Tangential damping
acts on elastic deformation rate, not total slip velocity. With backward Euler, the
reported identity includes kinetic change, stored-energy change, viscous and plastic
dissipation, elastic discretization loss, and mobility-update loss. The independent
one-contact energy residual is `4.3845e-11 J`; dense two-contact reference error is
`3.8262e-11` and maximum coupled physics residual is `6.6002e-11`.

The sealed tests cover analytic one-contact response, stick/slip and reversal,
hysteresis, nonnegative dissipation, dense multi-contact coupling, monotonically
refining timestep subdivision, zero-duration identity, convergence toward the v17
rigid impulse as stiffness grows, 500-step equilibrium, contact permutation, stable
IDs, global rigid-frame covariance, deterministic bytes, solver exhaustion, and
invalid/nonfinite/unit/time/state failures without partial writes. Median/p99 sampled
evaluation time is `9.7 / 41.76 us`; this is not WCET.

Three fail-closed adapters establish the declared boundaries. Converged v17 impact
may initialize zero-energy v18 state. Feasible v18 results may populate v16 contact-
mode observations so v16 remains responsible for dwell and stable-support promotion.
Only support geometry already declared stable may convert v18 finite forces into
v14/v15-compatible contact/world wrenches; an unstable support request fails without
writing. These adapters do not themselves grant persistence or feasibility.

## Negative evidence and corrections

The first dense solve oscillated in a two-cycle under fixed 50/50 Picard relaxation.
A mobility/stiffness-scaled relaxation removed the cycle. Initial energy fields were
placeholders and were rejected before acceptance. A later slip test exposed a
non-passive damping interpretation, and the corrected law revealed a dimensional
factor error in the damping certificate. The warning-clean C consumer also exposed
a constant-condition warning, corrected with a C17 static assertion. Each failure
was preserved as diagnostic evidence; thresholds were not loosened to obtain PASS.

## Claim boundary

This establishes a deterministic finite-step lumped compliant-contact proposal under
declared parameters and a converged dense mobility certificate. It does not establish
material-parameter truth, continuum deformation, adhesion, rolling resistance,
terrain or sensor truth, controller tracking, closed-loop whole-body stability,
WCET, hardware safety, deployment, or authority. Runtime, hardware, and execution
flags remain false, and the project remains incomplete.

# Round 267 - Globally passive simultaneous friction ray

Date: 2026-08-11

## Result

PASS, 10/10 preregistered gates.

After the accepted passive normal-impact stage, this round constructs each
contact's world-coordinate tangent slip `g_i` and applies impulses
`tau_i=-beta g_i`. One graph-wide scale `beta` minimizes kinetic energy along
that ray, subject to every Coulomb bound and every coupled normal-nonpenetration
constraint.

Along the ray,

`Delta T_t=-beta sum_i ||g_i||^2 + 0.5 beta^2 K`.

The selected scale never exceeds its unconstrained minimizer, so the friction
stage cannot add energy. Because zero tangent impulse is feasible, cone and
normal caps can only reduce the dissipative step.

## Sealed evidence

- Random coupled graphs: `500`, through eight contacts.
- Coulomb-limited graphs: `474`.
- Normal-feasibility-limited graphs: `155`.
- Free-ray-minimum graphs: `11`.
- Maximum cone violation: `5.55e-17`.
- Maximum tangency residual: `1.67e-16`.
- Maximum post-friction normal penetration: `1.74e-13`.
- Maximum energy-identity residual: `2.01e-13`.
- Maximum positive total or tangential energy change: `0`.
- Classical decoupled single-contact error: `0`.
- Contact/body/world equivariance errors: `0`.
- Gates: `10/10`.

## Interpretation

Tangential impulses at one contact can change normal velocity at another through
shared rigid-body mobility. Clipping friction independently per contact is
therefore insufficient. The graph-wide normal cap is essential: it activated in
155/500 graphs and prevented a dissipative tangent step from reopening the
normal feasibility problem.

## Claim boundary

Demonstrated: a state-derived, simultaneous, world-coordinate friction law that
is tangent, Coulomb bounded, graph-wide nonpenetrating, and globally passive for
small supplied contact graphs.

Not demonstrated: maximum dissipation over the complete product of Coulomb cones,
arbitrary independent stick/slip directions, persistent friction memory, large-
graph iterative friction, collision discovery, hardware safety, or authority.

Artifacts:

- `src/globally_passive_friction_ray.py`
- `experiments/267_globally_passive_friction_ray_harness.py`
- `data/round-267-globally-passive-friction-ray.json`
- `docs/rounds/267_globally_passive_friction_ray_plan.md`


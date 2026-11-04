# Round 265 - Full-velocity passive simultaneous impact

Date: 2026-08-11

## Result

PASS, 10/10 preregistered gates.

This round repairs the failed energetic argument from Round 264. The inelastic
compression impulse is obtained from the complete pre-impact normal velocity:

`0 <= lambda_c perpendicular to A lambda_c + u >= 0`.

Complementarity therefore gives
`u^T lambda_c = -lambda_c^T A lambda_c`. Scaling the compression impulse by a
single expansion factor `alpha` changes kinetic energy by

`Delta T = 0.5 alpha (alpha - 2) lambda_c^T A lambda_c`.

The solver requests `alpha=1+e`, bounds it to `[1,2]`, and reduces it further
when necessary so every post-impact normal velocity remains nonnegative.
Consequently the accepted law is globally passive for `0<=e<=1`.

## Sealed evidence

- Random contact graphs: `500`.
- Bodies per graph: `2..5`; contacts: through `8`.
- Gates: `10/10`.
- Capped / uncapped expansion cases: `186 / 314`.
- Maximum compression complementarity residual: `0`.
- Maximum post-impact penetration velocity: `7.99e-15`.
- Maximum active-contact restitution residual: `3.38e-14`.
- Maximum energy-identity residual: `1.72e-13`.
- Maximum positive kinetic-energy change: `0`.
- Independent compression-QP gap: `1.78e-15`.
- Internal linear / torque residuals: `6.66e-16 / 4.44e-15`.
- Contact/body/world-frame errors: at most `1.33e-15`.
- Redundant-contact error: `0`.

On the identical seeded population, the Round 263 independent-Newton law gains
up to `118906.32` energy units. The corrected solver gains none.

## Interpretation

The important correction is not merely a numerical patch. Compression must
include all entries of `u`, including contacts initially separating in isolation,
because off-diagonal mobility can activate them through the coupled graph. Only
the complete LCP supplies the work identity used in the passivity proof.

A requested coefficient of restitution is achieved when the global scale is not
limited. When another contact would otherwise penetrate, the model reports a
smaller achieved restitution shared by the graph. It does not pretend that
independent per-contact Newton restitution is simultaneously attainable.

## Claim boundary

Demonstrated: a deterministic, state-derived, globally passive simultaneous
frictionless normal-impact law through eight supplied contacts, with exact
active-set enumeration under an explicit mode budget.

Not demonstrated: simultaneous friction, collision/contact discovery, persistent
contact integration, scalable large-contact optimization, learned perception,
hardware safety, control authority, or runtime execution authority.

Artifacts:

- `src/full_velocity_passive_impact.py`
- `experiments/265_full_velocity_passive_impact_harness.py`
- `data/round-265-full-velocity-passive-impact.json`
- `docs/rounds/265_full_velocity_passive_impact_plan.md`


# Round 273 - Persistent normal Moreau step

Date: 2026-08-11

## Result

FAIL, 9/10 preregistered gates.

The gap-aware persistent mechanics pass, but the zero-gap reduction gate compares
against the wrong temporal stage. The Moreau solver first applies external and
gyroscopic free evolution, then contact projection. The harness instead compares
its final state with an impact projection applied to the initial velocity. For
random full inertia and angular velocity, the omitted free gyroscopic change
produces `0.0464941` disagreement.

## Passing evidence

- Exact one/two/three-body supported stack loads; static velocity `1.39e-17`.
- Random populations: `500`, through eight contacts.
- Complementarity residual: `0`.
- Gap penetration: `2.93e-17`.
- Positive contact energy: `0`; identity residual `2.22e-14`.
- Free/contact momentum residuals: `2.58e-15 / 2.51e-15`.
- Internal/world-reaction torque residual: `2.66e-15`.
- Constant-force convergence ratios: `2.0 / 2.0`.
- Pose manifold residual: `1.44e-15`.

## Failure and next test

The failed gate does not establish a mechanics defect, but its preregistered claim
is not proven by this harness. Round 274 must leave the solver unchanged and
compare the contact stage against Round 265 initialized at `q_free`, not `q`.

Artifacts:

- `src/persistent_normal_moreau_step.py`
- `experiments/273_persistent_normal_moreau_step_harness.py`
- `data/round-273-persistent-normal-moreau-step.json`
- `docs/rounds/273_persistent_normal_moreau_step_plan.md`


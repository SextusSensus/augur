# Round 274 - Free-stage normal reduction

Date: 2026-08-11

## Result

PASS, 10/10 gates, with the Round 273 solver unchanged.

Round 273 still replays as 9/10. This round initializes the accepted inelastic
projection at the Moreau step's actual causal input, `q_free`, after external and
gyroscopic evolution. Across 500 full-inertia populations, post velocity, normal
impulse, contact mobility, and contact-stage energy match exactly.

## Sealed evidence

- Free-stage comparison populations: `500`.
- Post-velocity / impulse / mobility / contact-energy errors: all `0`.
- External/gyroscopic free-update error: `4.44e-16`.
- Direct spherical zero-gyro initial-state reduction error: `0`.
- Contact/body/world errors: at most `2.22e-16`.
- Historical Round 273 result: `FAIL`, `9/10`, preserved.
- Solver SHA-256: `79e1d15e...75b3705`.

## Claim boundary

Accepted: the unchanged gap-aware persistent normal contact stage is exactly the
accepted passive inelastic projection at its free-velocity input; together with
Round 273's other passing gates, this accepts the first-order frozen-configuration
normal Moreau transition under supplied geometry and gaps.

Not demonstrated: integration of elastoplastic tangent traction, changing-J
geometric gap recomputation, higher-order nonsmooth accuracy, CCD, hardware, or
execution authority.

Artifacts:

- `experiments/274_free_stage_normal_reduction_harness.py`
- `data/round-274-free-stage-normal-reduction.json`
- `docs/rounds/274_free_stage_normal_reduction_plan.md`


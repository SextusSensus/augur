# Round 576 two-embodiment grasp/place: plan

Status: preregistered  
Target ABI: v236  
Composition: public ABIs v196, v227, v228, v232, v235, v236

## Product gap

The existing runtime embodiment mapper is a bijective permutation/sign/scale map.
That is sufficient for renamed joints, but it cannot express a canonical body
velocity that drives two wheel actuators together. Calling two scaled copies
"different embodiments" would not satisfy the milestone. The missing boundary is a
declared, finite, rectangular linear map from canonical reasoning actions to physical
or virtual actuator coordinates.

## Adapter mathematics

For canonical action \(u\in\mathbb{R}^n\), target command
\(a\in\mathbb{R}^m\), and declared matrix \(M\), ABI v236 will compute

\[
a = Mu,
\qquad a^-_i=\sum_j \min(M_{ij}u^-_j,M_{ij}u^+_j),
\qquad a^+_i=\sum_j \max(M_{ij}u^-_j,M_{ij}u^+_j).
\]

Every active target row must depend on at least one canonical coordinate, every
canonical coordinate must influence a target, and the matrix must have full column
rank under a declared numerical tolerance. Bounds are fail-closed: the adapter
abstains and publishes no commands rather than clipping.

## Materially different embodiments

The exact Round 575 memory-driven phase controller and canonical transition providers
will run unchanged for both configurations:

1. **Cartesian prismatic gripper:** canonical linear velocity and gripper command map
   directly to a prismatic axis and gripper channel with a 2x2 identity map.
2. **Wheel-driven mobile gripper:** canonical linear velocity maps to two independently
   declared wheel angular-velocity channels using wheel radius \(r=0.25\) m, while
   the gripper uses the opposite sign convention:

\[
M_{mobile}=\begin{bmatrix}4&0\\4&0\\0&-1\end{bmatrix},
\qquad
v=\frac{r}{2}(\omega_L+\omega_R).
\]

Thus the embodiments differ in actuator count, command units, kinematic decoding,
channel identities, embodiment identity, action-space identity, and gripper sign.
Only adapter configuration and the virtual plant decoder may differ; the world-state
representation, controller, task goal, relation semantics, transition providers, and
success predicate may not be forked.

## Preregistered ABI gates

- Exact nominal/lower/upper rectangular interval transformation.
- Full-column-rank acceptance for both 2x2 and 3x2 maps.
- Deterministic replay and complete lineage for adapter/config/action identities.
- Bounds violation abstains with every output command cleared.
- Zero row, unused canonical coordinate, rank deficiency, NaN/nonfinite coefficient,
  invalid interval, unitless active channel, duplicate target channel, stale identity,
  reserved data, capacity overflow, and output aliasing fail atomically.
- No controller, safety, hardware, deployment, runtime, or execution authority.

## Preregistered task gates

- Both embodiments complete the same observation-backed reach -> close -> carry ->
  stop -> open task within five applied actions.
- Every canonical action is passed through ABI v236 before virtual application.
- Prismatic target commands are `[v, g]`; mobile commands are `[4v, 4v, -g]`.
- Independent plant decoding reconstructs the canonical physical effect for each body.
- Entity and support/attachment memory is refreshed from observations after every
  action; predicted worlds remain hypotheses.
- A mobile left/right wheel mismatch control must fail the independent decoder check
  and must not be counted as task success.
- Both traces replay byte-identically, while adapter, embodiment, action-space,
  channel, target-unit, and command traces remain observably distinct.
- Existing reach, push, obstacle, and Round 575 grasp/place regressions stay green.

## Milestone rule

The 50% milestone may be certified only if both configurations pass every positive
gate through one shared controller implementation and the negative mismatch control
fails closed. ABI conformance alone, two renamed IDs, or two identical plant decoders
is insufficient.

## Explicit non-claims

This is still exact deterministic virtual kinematics. It does not prove wheel slip,
steering, inverse kinematics, force closure, dynamic feasibility, collision freedom,
safe execution, perception quality, real hardware behavior, learned generalization,
or production readiness.

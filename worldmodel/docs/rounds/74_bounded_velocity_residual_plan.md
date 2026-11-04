# Round 74 Bounded Velocity Residual Plan

Date preregistered: 2026-08-09  
Status: **preregistered before scale selection or test inspection**

## Hypothesis

Round 73's deep unseen velocity error is an extrapolation-magnitude problem,
not a missing-direction problem. Convexly shrinking its predicted velocity
change toward persistence can improve transfer without changing the learned
direction or any already passing physical quantity.

## Frozen adapter

For current velocity `v_t`, frozen Round 73 velocity `v_73`, interaction regime
`r`, and source-selected scale `alpha_r`:

`v_74 = v_t + alpha_r (v_73 - v_t)`.

Each `alpha_r` is selected from `{0.25, 0.50, 0.75, 1.00}`. This makes the
output a convex point between persistence and Round 73 and prohibits
amplification or reversal. Selection minimizes the worst velocity RMSE ratio
over every populated source `(context, depth)` stratum, then the mean ratio,
then prefers the larger scale. Interpolation-test targets are never read.

The complete Round 73 model, router, support contract, temporal construction,
position, impulse, and contact outputs are frozen. Regime selection uses the
same observable Round 72/73 router. No new learned features are introduced.

## Frozen gates

1. exact Round 67-73 evidence and checkpoint lineage, adapter equation, scale
   grid, router, units, schema, and output completeness;
2. every selected scale belongs to the grid and exactly minimizes the frozen
   source criterion with deterministic tie-breaking;
3. no interpolation target, friction, role, context, depth, goal, utility, or
   future outcome enters inference or scale selection;
4. unchanged 100% calibration and at least 70% unseen support per depth;
5. unchanged position improvement at least `60%/40%` calibration/unseen at
   every depth, with predictions exactly equal to Round 73;
6. velocity improvement at least `40%/20%` calibration/unseen at every depth;
7. unchanged impulse improvement at least `30%/15%` at every depth, with
   predictions exactly equal to Round 73;
8. unchanged contact balanced accuracy at least `0.85/0.75`, finite complete
   outputs, and contact predictions exactly equal to Round 73;
9. unseen depth-2 velocity RMSE improves at least 10% over Round 73, every
   adapted component lies between persistence and Round 73, and source velocity
   RMSE at no depth degrades by more than 5% relative to Round 73;
10. invalid scale, changed base identity/router/schema, malformed temporal
    input, metadata injection, nonfinite/excessive input, incomplete output,
    and unsupported inference refuse; results reproduce in-process and in a
    child process while upstream remains unchanged.

## Claim boundary

Passing accepts teacher-forced observable-history transition authority on the
frozen benchmark. It still does not accept closed autonomous recursion,
planning, policy, hardware safety, broad robotics, or deployment.

## Planned artifacts

- `src/bounded_velocity_residual.py`;
- `configs/round74_bounded_velocity_residual.json`;
- `checkpoints/round-74-bounded-velocity-residual-v0_1.json`;
- `experiments/74_bounded_velocity_residual_harness.py`;
- `data/round-74-bounded-velocity-residual.json`;
- `docs/rounds/74_bounded_velocity_residual.md`.

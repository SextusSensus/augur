# Round 132 Plan: Balanced Lateral-Velocity Reflection Audit

Date: 2026-08-09  
Status: preregistered before execution

## Question

Does the isolated simulator itself satisfy lateral reflection on genuinely
matched `+0.06 m/s` and `-0.06 m/s` initial-velocity pairs, and which of the
accepted Round 126 model or rejected Round 131 equivariant model better predicts
and ranks those paired outcomes?

## Frozen inputs

- Round 126 accepted passive-decay checkpoint.
- Round 131 rejected equivariant checkpoint and evidence.
- Round 130 reflection-closed fifteen-program suite for structural audits.
- Round 113 mechanisms, friction values, geometry, action definitions, timing,
  and exact simulator initialization protocol.
- Existing physical error, normalized regret, Spearman, and objective formulas.

No parameter, feature, threshold, goal, program, or model may be selected using
the negative-lateral results.

## Matched intervention

For every audited context, construct an exact pair. Negate lateral object
position and velocity, lateral goal, and lateral action components; swap left
and right action/program semantics. Preserve longitudinal quantities, friction,
mechanism, surface gap, timing, initial physics substeps, and episode latent.
Generate both members through fresh simulator resets and require acknowledged
initial velocities exactly equal to the prescribed values.

## Measurements

1. Ground-truth terminal displacement, velocity, impulse, and objective
   reflection error for exact simulator pairs.
2. Round 126 physical prediction reflection error and paired cost/ranking
   equivariance.
3. Round 131 physical prediction reflection error and paired cost/ranking
   equivariance.
4. Per-mechanism, per-friction, per-goal, and per-program breakdowns so an
   aggregate cannot hide a directional defect.

## Gates

- Exact immutable lineage and deterministic child-process reproduction.
- Exact balanced counts: every positive-lateral case has one negative-lateral
  counterpart and no unmatched case is scored.
- Exact initialization acknowledgements and zero prebranch physics substeps.
- Objective and action/program reflection contracts pass independently.
- All reported arrays are finite and record hashes are stable.
- Diagnostic conclusions follow preregistered comparisons; no checkpoint is
  promoted and no controller is executed.

## Decision rule

- If substrate error is materially nonzero, localize simulator mechanisms before
  enforcing symmetry as physics.
- If substrate symmetry is tight but Round 126 error is not, train or constrain
  the predictor using balanced coverage.
- If Round 131 matches substrate symmetry but loses ranking accuracy, investigate
  calibration or objective composition rather than equivariance itself.
- Reopen controller testing only after a model passes frozen physical and ranking
  authorities on source, existing transfer, and the balanced paired population.

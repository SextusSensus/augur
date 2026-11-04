# Round 139 Plan: Source-Support Selective Uncertainty Authority

Date: 2026-08-09  
Status: preregistered before implementation

## Hypothesis

Round 138's bounded intervals are calibrated inside the observable source
support but fail under feature-support shift. A threshold fixed from source
data can distinguish states for which the model may issue intervals from states
where it must abstain and request more data, a safer controller, or a fallback
physics authority.

## Frozen model, data, and threshold

- Freeze the rejected Round 138 point model, quantile model, corrections, and
  physical radius limits; train no new outcome predictor.
- Use the immutable Round 135-138 factorial population and unchanged fit,
  calibration, and sealed-transfer roles.
- Define support distance exactly as Round 138 standardized distance to its
  nearest fitted radial center.
- Set the authority threshold to the finite-sample `0.90` quantile of support
  distance on the disjoint source-calibration role before opening transfer.
- Authority is binary and reflection invariant: issue the Round 138 interval at
  or below the threshold; otherwise return an explicit abstention.

## Frozen authorities

- authorized source-calibration minimum coordinate coverage `>=0.90`;
- authorized sealed-transfer minimum coordinate coverage `>=0.90`;
- authorized worst-solver transfer minimum coverage `>=0.85`;
- sealed-transfer retention `>=0.80` overall and `>=0.70` in every solver;
- exact authority-decision, point, feature, and interval-set reflection;
- exact lineage, role isolation, fail-closed schema/refusal behavior, and
  child-process reproduction;
- unchanged finite physical radius limits and zero controller execution.

Report retention and authorized coverage by solver, friction, program, contact
regime, and support-distance decile. Also report error-enrichment among
abstentions and the false-authority rate. No transfer target, solver identity,
friction label, or realized contact may set or alter the authority threshold.
If this selective claim fails, the next step must expand source physics coverage
rather than conceal support shift with wider intervals.


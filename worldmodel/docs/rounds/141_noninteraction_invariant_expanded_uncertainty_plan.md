# Round 141 Plan: Noninteraction Invariant and Expanded Uncertainty

Date: 2026-08-09  
Status: preregistered before implementation

## Hypothesis

An analytic zero-impulse composition for certified noninteraction will remove a
known mean violation, while adding the new low-friction source population to
conditional uncertainty training will repair the separate possible-contact
coverage gap.

## Frozen physical composition

- Use the accepted Round 140 certificate unchanged.
- For `certified_noninteraction` only, set predicted cumulative impulse and its
  interval endpoints exactly to zero. Leave displacement, velocity, and every
  indeterminate/possible-contact point prediction unchanged.
- Fail closed for unknown actions, invalid geometry, or certificate schema.
- Preserve exact reflection and expose the certificate decision with every
  inference result.

## Expanded training roles

- Quantile-fit source frictions: original `{0.10,0.55,1.10}` plus new `0.15`.
- Disjoint conformal-calibration frictions: original `{0.30,0.80}` plus new
  `0.25`.
- Do not train on the previously opened `0.20` outcomes.
- Fit only possible-contact and indeterminate residual uncertainty; certified
  noninteraction uses the analytic impulse contract.
- Retain the Round 138 invariant feature schema, bounded radial model family,
  source-only model selection, and physical radius limits.

## Newly sealed evaluation

Generate friction `{0.18,0.22}` only after the composition, roles, candidate
grid, and thresholds are frozen. Evaluate all six solvers, twelve geometries,
two signs, and fifteen programs. These targets may not influence training,
calibration, support thresholds, or model selection.

## Frozen authorities

- exact certified zero impulse and `100%` certified interval coverage;
- sealed pooled minimum coordinate coverage `>=0.90`;
- sealed worst-solver minimum coordinate coverage `>=0.85`;
- source-calibration minimum coordinate coverage `>=0.90`;
- exact feature, certificate, point, and interval-set reflection;
- finite radii within `[2,2,3,3,5]`;
- exact lineage, role isolation, fail-closed schemas, and independent-process
  reproduction;
- zero solver identity, friction label, realized contact, goal, or controller
  reads at inference.

Report certified, indeterminate, and possible-contact behavior separately. An
accepted result authorizes only one-step physical intervals inside this solver
family; it does not authorize recursive planning, control, or hardware use.


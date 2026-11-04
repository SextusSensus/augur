# Round 31 Invariant-Aware Source Support Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 31 result inspection**

## Question

Can source support be made coverage-valid without allowing constant diagnostic
coordinates to dominate distance, while retaining Round 30's independent
position and velocity authority?

Round 31 keeps the exact Round 28 model, dataset, source roles, and weights; the
Round 29 physical envelope; and the Round 30 10% per-quantity authority rule.
It does not retrain the forecaster or revise any prior evidence.

## Frozen estimator

Use the same twelve past-context summaries as Round 30. Fit feature statistics
on source selection only. A coordinate with source-selection standard deviation
at or below `1e-8` is classified as invariant and excluded from continuous
distance. This classification and threshold are serialized. At least one and
fewer than twelve coordinates must remain active.

For active coordinates, use scale `max(standard deviation, 1e-9)` and score an
episode by maximum absolute standardized distance. The dispatch threshold is
the maximum of:

- the source-selection 99th percentile (`method="higher"`); and
- the source-calibration 95th percentile (`method="higher"`).

Calibration may set coverage but may not select features or train weights. No
held-out regime, target, descriptor, or future telemetry enters the artifact.

## Frozen authority and dispatch

Recompute Round 30 authority from the same source calibration split and frozen
10% margin. Position is expected to be authorized and velocity denied, as
already known from Round 30. Per quantity, decision order remains malformed
input refusal, physical fallback, support fallback, insufficient-validation
fallback, then model dispatch. Every fallback must equal persistence exactly.

## Acceptance gates

Round 31 passes only if all ten gates pass:

1. exact Round 28-30 lineage, model identity, raw metrics, and envelope;
2. invariant classification uses source selection only and excludes at least
   the known zero-variance coordinate without using targets;
3. threshold uses only source selection and source calibration and is fixed
   before held-out scoring;
4. position is source-authorized and velocity is source-denied;
5. source-calibration position fallback rate is at most 5%, its wrapper RMSE is
   no worse than raw position, and velocity equals persistence within `1e-12`;
6. held-out combined position RMSE is at least 20% below persistence and
   velocity equals persistence within `1e-12`;
7. dispatched held-out position RMSE is at least 20% below persistence on the
   identical subset;
8. every raw catastrophic position is physically or support-fallback, no
   implausible learned quantity dispatches, and all fallbacks are exact;
9. malformed artifacts, masks, thresholds, authority, payloads, decisions,
   model identity, and data-role violations are refused;
10. artifacts, decisions, metrics, and evidence reproduce byte-identically in
    another process while Rounds 28-30 evidence remain unchanged.

Support AUROC is reported descriptively but is not an acceptance gate. Round 31
tests calibrated source coverage and containment, not whether this scalar score
is a general error-ranking model.

## Claim boundary

Passing supports invariant-aware, source-calibrated, quantity-specific forecast
dispatch in one deterministic simulation benchmark. It does not establish OOD
probabilities, causal identification, action authority, hardware safety, or
cross-robot generalization.

## Planned artifacts

- `src/invariant_support.py`;
- `configs/round31_invariant_support.json`;
- `experiments/31_invariant_support_harness.py`;
- `data/round-31-invariant-support.json`;
- `docs/rounds/31_invariant_aware_support.md`.

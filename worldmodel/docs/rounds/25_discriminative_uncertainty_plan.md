# Round 25 Target-Valid Shift and Discriminative Uncertainty Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 25 result inspection**

## Scientific Question

Can an uncertainty model, using only the current structured state and proposed
action sequence, rank which horizon-8 endpoint predictions will have larger
errors while preserving held-out marginal coverage?

Round 24 achieved global marginal calibration but its leverage width had
negative error association. Round 25 therefore treats sample-wise failure-risk
ordering as the primary question.

## Source and Six-Way Episode Boundary

Reuse the exact pinned Round 19 public Push-T keypoint source. No image or video
field is read. Episode identifiers deterministically define:

- base-model fit: first 120 original training episodes;
- base ridge selection: next 12 original training episodes;
- conformal calibration: final 12 original training episodes;
- risk-model fit: first 20 original validation episodes;
- uncertainty-method selection: final 11 original validation episodes; and
- final test: all 31 original test episodes.

The endpoint predictor is the frozen Round 24 horizon-8 model family. Risk
models may observe its errors only on the 20 risk-fit episodes. Candidate method
selection may inspect errors only on the 11 risk-selection episodes. Conformal
quantiles use only the 12 calibration episodes after the method is frozen. Test
targets are read only for final scoring.

## Candidate Uncertainty Scales

Every method returns one finite positive scale per prediction window while the
same frozen direct model supplies the endpoint center:

1. **Round 24 leverage baseline**;
2. **episode-group ensemble disagreement**, using nine deterministic models
   fitted on declared episode subsamples and the mean coordinate standard
   deviation as scale;
3. **local residual scale**, the distance-weighted mean realized endpoint RMSE
   among input-nearest risk-fit windows, with frozen neighbor counts 16 and 64;
4. **learned log-residual ridge**, predicting log endpoint RMSE from compact
   input-only risk features, with ridge candidates `0.01`, `1`, and `100`.

Risk features may contain initial-state standardized magnitude, ordered action
displacements, action roughness, action path length, direct-model leverage,
ensemble disagreement, and nearest-reference distance. They may not contain a
future observation, reward, success label, contact oracle, or realized error at
inference time.

Choose one method on the 11 risk-selection episodes by, in order: highest
Spearman scale/error association, highest AUROC for the worst-error quintile,
lowest retained-lowest-50% RMSE ratio, then stable method name. This selection
rule is frozen before results.

## Calibration and Risk Metrics

After method selection, compute a finite-sample 90% split-conformal quantile of
absolute coordinate error divided by the selected sample scale on calibration
episodes. On calibration and test report:

- marginal coordinate and complete-endpoint coverage;
- Spearman scale/error association;
- AUROC for membership in the worst realized-error quintile, whose threshold is
  computed within the scored partition;
- top-uncertainty-quintile divided by bottom-quintile endpoint RMSE;
- RMSE among the lowest-uncertainty 50% divided by overall RMSE; and
- risk-coverage values when retaining 25%, 50%, 75%, and 100% of windows.

These are ranking metrics, not safety guarantees.

## Target-Valid Input Shifts

Define thresholds exclusively on the 11 risk-selection episodes and apply them
unchanged to actual test windows with their genuine recorded targets:

1. high initial-state standardized norm: above selection 90th percentile;
2. high action path length: above selection 90th percentile; and
3. high action roughness: above selection 90th percentile.

For each subset report count, endpoint error, coverage, mean uncertainty scale,
and the same values for its complement. These are naturally occurring
covariate-tail subsets, not synthetic dynamics interventions or proof of broad
OOD behavior.

## Frozen Acceptance Gates

Round 25 passes only if all gates pass:

1. source checksum, schema, continuity, and original split counts exactly match
   Rounds 19, 23, and 24;
2. all six episode sets are mutually disjoint with frozen counts and lineage;
3. prediction and uncertainty inference accept only initial agent,
   initial environment, and ordered future actions, with zero future reads;
4. candidate selection uses only risk-selection labels and freezes the method
   before conformal calibration or test scoring;
5. test marginal coordinate coverage is between 87% and 100%, and calibration
   marginal coverage is between 89% and 100%;
6. selected test uncertainty has Spearman association at least 0.15 and AUROC
   at least 0.60 for the worst-error quintile;
7. test top/bottom uncertainty-quintile RMSE ratio is at least 1.25 and retained
   lowest-uncertainty 50% RMSE is at most 90% of overall RMSE;
8. all three target-valid shift subsets are nonempty and fully reported; mean
   selected scale is higher in the shifted subset than its complement for at
   least two of three definitions;
9. future-target injection, split overlap, test-based method fitting, test-based
   calibration, non-finite scale, zero scale, missing actions, transposed action
   horizon, and incompatible horizon are refused;
10. candidate artifacts, selected method, calibration, metrics, and refusals
    reproduce byte-identically in a separate process while Round 24 evidence
    remains byte-identical.

Gates 6-8 are intentionally substantive. If they fail, global calibration may
remain valid but discriminative uncertainty is not accepted; thresholds will
not be relaxed after inspection.

## Claim Boundary

Passing supports sample-wise risk ordering for naturally occurring input-tail
subsets on one simulated structured task. It does not establish causal shift,
novel dynamics detection, joint-state coverage, contact reasoning, autonomous
planning, real-world reliability, or safety qualification.

## Planned Artifacts

- `src/risk_uncertainty.py`;
- `configs/round25_discriminative_uncertainty.json`;
- `experiments/25_discriminative_uncertainty_harness.py`;
- `checkpoints/round-25-risk-uncertainty-v0_1.json`;
- `data/round-25-discriminative-uncertainty.json`; and
- `docs/rounds/25_discriminative_uncertainty.md`.

# Round 25 Target-Valid Shift and Discriminative Uncertainty

Date: 2026-08-09

## Decision

Frozen automated result: **9/10 — FAIL**  
Discriminative ranking gates: **pass**  
Preregistered generic-tail response gate: **fail**  
New accepted capability claim: **none pending replication with a valid shift
design**  
Project completion: **false**

## Method

Round 25 leaves the Round 24 horizon-8 endpoint predictor unchanged and learns
only a sample-wise risk scale. Six episode-disjoint roles separate base fitting,
base selection, risk-model fitting, uncertainty-method selection, conformal
calibration, and final test scoring.

Seven candidates were frozen before results: Round 24 leverage, nine-member
episode-group ensemble disagreement, local residual scales with 16 or 64
neighbors, and three learned log-residual ridge models. Only input-time
structured state and ordered actions are available to uncertainty inference.
The 16-neighbor local residual method was selected on the 11 risk-selection
episodes before calibration and test inspection.

## Risk-Ranking Results

| Metric | Round 24 leverage | Selected local-16 |
| --- | ---: | ---: |
| test Spearman scale/error | -0.0895 | 0.6584 |
| worst-error-quintile AUROC | 0.3715 | 0.8902 |
| top/bottom uncertainty-quintile RMSE ratio | 0.7468 | 3.1400 |
| lowest-risk 50% / overall RMSE | 1.0774 | 0.6095 |
| lowest-risk 25% RMSE | 15.0253 | 7.5447 |
| overall endpoint RMSE | 14.5886 | 14.5886 |

The selected scale strongly orders realized error without changing endpoint
predictions. The lowest-risk half has RMSE 8.8916 versus 14.5886 overall. Test
marginal coordinate coverage is 91.27% at a nominal 90%; complete endpoint
coverage is 59.33%. Calibration marginal coverage is 90.01%.

These ranking findings reproduce in a separate process and are materially
stronger than the Round 24 scale, but the round is not accepted because one
frozen gate failed.

## Failed Shift Hypothesis

The preregistered gate required at least two of three input-tail subsets to have
higher mean uncertainty than their complements.

| Input-only tail | Windows | Tail scale | Complement scale | Tail RMSE | Complement RMSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| high initial-state norm | 493 | 17.5468 | 12.6016 | 17.2773 | 14.1521 |
| high action path length | 583 | 10.3239 | 13.7507 | 10.4696 | 15.2049 |
| high action roughness | 498 | 10.1500 | 13.6899 | 10.6208 | 15.0878 |

Only initial-state extremity is a harder/riskier subset. Long and rough action
sequences are easier in this dataset, and the risk model assigns them lower
scales in the same direction as their lower realized errors. Thus the model's
behavior is sensible, but the frozen gate's assumption that generic covariate
tails should always increase risk is false. The threshold is not changed after
inspection, so Round 25 remains a formal failure.

This result teaches an important distinction: distributional extremity is not
equivalent to physical prediction difficulty. A shift benchmark must alter or
isolate a mechanism expected to affect dynamics—not merely select large input
values.

## Refusals and Reproducibility

All nine negative cases pass: future-target injection, split overlap,
test-based risk fitting, test-based calibration, non-finite scale, zero scale,
missing actions, transposed action horizon, and incompatible horizon.
Inference records zero future-observation reads.

Core SHA-256:
`29ef7d5d9c656fdd17742bb2d44ba3202cb3cc1e2bba5236d0e396492cfc4754`.
Evidence SHA-256:
`d05378ebb25b32d230ff5c37363292648f1e25dcc9909d41ae845ec46b584873`.
Round 24 evidence remains byte-identical.

## Critic and Claim Boundary

The local residual method relies on similarity to 20 labeled simulated
episodes. Its apparent strength may reflect repeated Push-T geometry and
overlapping temporal windows rather than transferable uncertainty reasoning.
The test episodes are disjoint, but windows within an episode are correlated.
No dynamics parameter, embodiment, object, contact regime, or real environment
is independently shifted.

Accordingly, Round 25 does not add an accepted capability claim. It supplies a
strong replicated candidate result and falsifies a poorly grounded shift
assumption. It does not prove OOD detection, causal uncertainty, joint-state
coverage, real-world reliability, or safety.

## Next Direction

Round 26 should construct target-valid mechanism shifts with known outcomes,
such as held-out simulated mass, friction, latency, actuation gain, contact
geometry, or embodiment parameters. Shift direction must be derived from the
physical mechanism, not assumed from feature magnitude. The local-16 risk model
should be frozen as a comparator and evaluated without retraining on those
shifted regimes.

## Artifacts

- `src/risk_uncertainty.py`
- `configs/round25_discriminative_uncertainty.json`
- `experiments/25_discriminative_uncertainty_harness.py`
- `checkpoints/round-25-risk-uncertainty-v0_1.json`
- `data/round-25-discriminative-uncertainty.json`
- `docs/rounds/25_discriminative_uncertainty_plan.md`

# Round 163: Prediction Submission and Metric-Only Evaluation

Date: 2026-08-10  
Decision: accepted, 9/9 gates  
Training calls: 0

## Result

Round 163 adds an evaluator-facing boundary above the sealed opening. A
candidate supplies its stable ID, checkpoint SHA-256, and exactly one prediction
for each of the 126 opened record IDs. Submission creation reads the opening
identity and record count but does not read `test_records.jsonl` or join targets.

The evaluator verifies both artifact manifests, requires an exact
order-independent ID join, and reports robot/object position RMSE/MAE in metres,
object velocity RMSE/MAE in metres per second, normal-impulse RMSE/MAE in
newton-seconds, and contact accuracy, precision, recall, and Brier score at a
frozen threshold of 0.5.

## Evidence

- candidate/opening: `external-oracle-reference-v0` / `ddbffa4b911a0e92`;
- submission/evaluation: `13bd893ae76c795b` / `6207e72dc521a49f`;
- predictions/targets joined: `126/126`;
- perfect-reference physical RMSE, MAE, and contact Brier: all `0`;
- contact accuracy/precision/recall: `1/1/1`;
- reversed prediction order: accepted with identical metrics;
- duplicate, missing, extra, malformed, and nonfinite predictions: rejected;
- opening/candidate/submission tampering and overwrite: rejected;
- reproduced submissions and evaluations: byte-identical;
- generated artifacts validate against Draft 2020-12 schemas;
- R154-R163 regressions: passed with zero training calls.

## Scientific boundary

The oracle fixture proves metric implementation identities and lifecycle
integrity. It is not evidence of learned-model performance. The
`externally_generated` assertion is a software protocol statement, not proof of
how another process produced predictions. Aggregate scores do not establish
subgroup robustness, calibration, rollout quality, simulation eligibility,
hardware approval, or safety.

Round 164 should preregister candidate-blind stratified metrics by mechanism,
contact regime, and rollout depth, with minimum-support rules and no
test-driven model selection.

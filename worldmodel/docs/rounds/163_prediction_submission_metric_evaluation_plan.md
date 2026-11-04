# Round 163 Plan: Prediction Submission and Metric-Only Evaluation

Date: 2026-08-10  
Status: preregistered; implementation in progress  
Training calls permitted: 0

## Question

Can an externally generated candidate submit complete predictions against one
sealed opening and receive dimensioned physical metrics without giving the
evaluation path any fitting, model-selection, deployment, or safety authority?

## Frozen contract

The submission binds candidate ID, checkpoint SHA-256, opening ID, reservation
ID, test SHA-256, record count, and exactly one prediction per test record ID.
Predictions contain post robot/object position, post object velocity, contact
probability, and normal impulse. Submission construction must not read targets.

The evaluator computes coordinate-level RMSE and MAE in metres, metres per
second, and newton-seconds, plus contact accuracy, precision, recall, and Brier
score at a frozen 0.5 threshold. Results remain metric-only and grant no
simulation, hardware, training, or safety authority.

## Acceptance gates

1. exact candidate/opening/submission lineage;
2. complete order-independent record-ID join;
3. finite, dimensioned physical metrics;
4. exact perfect-prediction reference metrics;
5. deterministic byte-identical reproduction;
6. refusal of missing, duplicate, extra, malformed, or nonfinite predictions;
7. refusal of substituted openings, candidates, submissions, and overwrite;
8. submission construction proves zero target reads;
9. CLI/source authority audit proves zero training or fitting commands.

This round evaluates infrastructure integrity, not learned-model quality.

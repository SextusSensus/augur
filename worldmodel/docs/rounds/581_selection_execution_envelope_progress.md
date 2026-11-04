# Round 581 validation-only selection envelope: sealed progress

Status: sealed on 2026-08-17

## Result

The pipeline can now prepare an immutable model-selection input from an exact
worker-ledger fit checkpoint. The package contains the two validation rows and the
checkpoint bytes. All four train rows, two calibration rows, and two test rows are
excluded; only their counts and hashes are exposed.

The verification checkpoint is the literal string `synthetic checkpoint fixture;
not trained model weights`, not learned parameters. Equivalent relocated runs yield
envelope `140cc8cec79bd5e0`. Ten lineage, dataset, ownership, lease, checkpoint,
path, and output controls plus package tampering fail closed.

## Verification and score

- `python experiments/581_selection_execution_envelope_harness.py`: pass.
- Selection rows: 2; withheld rows: 8.
- Backend, training, and selection calls: 0.
- Verification/governance: 72% -> 74% (+0.14 weighted).
- No-code training pipeline: 56% -> 62% (+0.18 weighted).
- Product onboarding: 43% -> 44% (+0.02 weighted).
- Overall: 53.74% -> **54.08%**; public shorthand remains 54%.
- Actual model training and learned validation remains **2%**.

The sealed package manifest is
`1e676f4bb80415628e5bff75980f414426e4c67d591944be37bd51c382a3fa3f`.

## Claim boundary

Passing proves validation-role and checkpoint lineage preparation only. It does not
prove trained weights, model-selection execution, generalization, calibration,
testing, simulation eligibility, hardware approval, or deployment.

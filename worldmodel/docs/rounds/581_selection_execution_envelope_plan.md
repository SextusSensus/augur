# Round 581 validation-only selection envelope: plan

Status: preregistered

## Objective

Prepare the least-privilege input for model selection after a fit checkpoint exists.
Bind the exact job, backend, live owner lease, validation rows, and fit-checkpoint
bytes. Withhold train, calibration, and test content. Use an explicitly synthetic
checkpoint in verification so no training claim is implied.

## Preregistered gates

- Require complete job/backend manifests and matching job, recipe, and authority.
- Require a running, same-job, owner-held, unexpired lease and a recorded latest
  `fit` checkpoint with a hash verified by the worker ledger.
- Copy exactly the selected checkpoint bytes and only `validation` dataset rows.
- Publish count/hash commitments—but no row content—for train, calibration, and test.
- Make scientific artifacts deterministic across relocated equivalent runs.
- Independently rehash the package and reject role leakage, checkpoint substitution,
  manifest tampering, wrong lineage/owner/tick/phase, unsafe paths, or existing output.
- Make zero backend, optimizer, fit, selection, or evaluation calls.

## Claim boundary

Passing proves selection-input preparation and isolation, not a trained checkpoint,
selection execution, validation performance, calibration, testing, or deployment.

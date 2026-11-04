# Round 583 single-use final-test envelope: plan

Status: preregistered

## Objective

Expose the held-out test partition exactly once, only after a calibration checkpoint
exists. Record the access irreversibly in the worker event hash chain before
publishing the package. Include only test rows and the exact calibration checkpoint.

## Gates

- Matching job, backend, recipe, worker, lease, and calibration-checkpoint lineage.
- One-time final-test claim bound to the deterministic envelope ID and request tick.
- A second access request and any later checkpoint mutation fail closed.
- Train, validation, and calibration bytes are absent from the test payload.
- Relocation determinism, atomic publication, independent hash inspection, worker
  claim cross-check, and substitution/tamper/path/ownership refusal pass.
- The disclosed checkpoint is synthetic; backend and evaluation calls remain zero.

## Claim boundary

Passing proves controlled test access, not final evaluation, useful model performance,
generalization, calibration validity, simulation eligibility, or deployment.

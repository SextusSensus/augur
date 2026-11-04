# Round 582 calibration-only execution envelope: plan

Status: preregistered

## Objective and gates

Prepare a lease-bound calibration package containing only calibration rows and the
exact worker-ledger selection checkpoint. Require matching job/backend/recipe
lineage, an owning unexpired lease, and latest phase `selection`. Withhold train,
validation, and test bytes behind count/hash commitments. Verify deterministic
relocation, atomic publication, independent inspection, checkpoint substitution and
role-leak rejection, and wrong lineage/owner/tick/path refusal.

Use a disclosed synthetic selection checkpoint. Make zero backend, training,
selection, calibration, evaluation, or deployment calls.

## Claim boundary

Passing proves calibration-input preparation, not that calibration ran or that any
uncertainty interval, coverage result, model quality, or deployment authority exists.

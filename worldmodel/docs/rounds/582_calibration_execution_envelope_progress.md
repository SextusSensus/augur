# Round 582 calibration-only execution envelope: sealed progress

Status: sealed on 2026-08-17

The pipeline now prepares a lease-bound package containing the two calibration rows
and exact ledger-verified selection checkpoint. Four train, two validation, and two
test rows are physically absent and represented only by hash/count commitments.
Relocated runs yield envelope `fc0b4c1a22117562`; ten controls and package tampering
fail closed.

The checkpoint is a disclosed synthetic fixture, not a selected or trained model.
Backend, training, and calibration calls are zero; `calibrated` and every authority
flag remain false.

Score change: verification/governance 74% -> 76% (+0.14 weighted), no-code training
pipeline 62% -> 68% (+0.18), product onboarding 44% -> 45% (+0.02). Overall moves
from 54.08% to **54.42%** (public shorthand 54%). Actual training remains 2%.

The package manifest is
`152a6d06964a846450d2f867c72bda3676c3e8788cfd31450c33e0568790f2e2`.
Passing proves input isolation, not calibration execution, interval validity,
coverage, generalization, evaluation, or deployment readiness.

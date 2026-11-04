# Round 587 self-contained user training launch: sealed progress

Status: sealed on 2026-08-17

Learned launch `5d76c300fb48440c` and hybrid launch `f705dea1acfe4fab` now package only
their four fit rows, exact trainer specification, initialized SafeTensors, and source
lineage. Each preflight reconstructs the real PyTorch graph, verifies every tensor
and fit row, and remains byte-identical after relocation.

`run_user_training.py fit` contains the actual learned/hybrid loss, backward,
gradient-clipping, AdamW-step, finite-loss, SafeTensors-result, and manifest logic. It
cannot begin unless the caller supplies `I_AUTHORIZE_MODEL_TRAINING`. Verification
uses an incorrect confirmation and proves refusal before output creation; it never
invokes a correct confirmation.

Eight cross-job/spec/binding, role-leak, checkpoint, status, path, and output controls
fail closed. Preflight verifies four rows per bundle but consumes zero rows in a
model and performs zero forward, backward, optimizer, or training calls.

Score change: verification 85% -> 87% (+0.14 weighted), no-code pipeline 94% -> 98%
(+0.12), and product onboarding 60% -> 68% (+0.16). Overall moves from 56.23% to
**56.65%** (public shorthand 57%). Actual training remains 2%.

Passing proves a user-runnable fit package and entrypoint, not that it has been run or
that trained weights, evaluation, calibration, export, or deployment exist.

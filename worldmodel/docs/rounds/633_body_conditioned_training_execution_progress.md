# Round 633 Body-Conditioned Training Execution Progress

Status: sealed; 10/10 gates pass  
Actual training: unchanged at 2%  
Physical execution authority: false

## Gate 1 — versioned training recipe — passed

- One JSON recipe binds the actual 893,476-parameter Round 631 initialized checkpoint,
  exact nine-term Round 632 loss, AdamW configuration, warmup/cosine schedule,
  batching, seeds, deterministic algorithms, clipping, and atomic checkpoint cadence.
- Validation selection uses preregistered position RMSE and an exact tie-break.
  Calibration occurs only after selection without changing model weights; final test
  is single-use and cannot change selection or hyperparameters.
- Twelve semantic/tamper controls and fifteen checks pass with zero rows, backward
  calls, or optimizer steps. Evidence identity:
  `00befa3fa0fe0edc746cf17a2404a4ee9ecfca53e8672cdf5bda9e2fed2b8af1`.

## Gate 2 — immutable execution bundle — passed

- The recipe, initialized model, train-only graph tensors, mapping, loss, provenance,
  and target-hidden validation/calibration/test requests compile into one relocatable,
  byte-deterministic package.
- The worker bundle deliberately excludes raw records, the all-role target package,
  and held-out target tensors. Its three train receipts are disjoint from every
  held-out request.
- Confirmation remains absent, launchability false, and authority false. Seven nested
  lineage and byte attacks fail closed. Fifteen checks pass. Evidence identity:
  `3c67dfa6a53bb11b66056df7fc0759ada3c2ad5f79b7d25e913e66658461f6f3`.

## Gate 3 — train-only normalization — passed

- Forty typed mean, scale, count, applicability, and constant masks cover body,
  relation, joint, contact, goal, action, duration, and analytic next-body inputs.
- Statistics use only the three train receipts and exclude padding. Quaternion
  components, joint axes, contact normals, opaque geometry, and unused channels remain
  on identity scale and cannot be normalized.
- Every feature has a name and declared unit; valid normalized dimensions reproduce
  zero mean and unit population variance. Fifteen checks pass. Evidence identity:
  `731672f8902c4a8940b057dc9fbc63156c1867b1733d4042028af66120ea5a1e`.

## Gate 4 — deterministic sampler — passed

- SHA-256 over recipe seed, epoch, and canonical receipt gives a library-independent
  order. Eight fixture epochs each cover every train receipt exactly once and produce
  at least three distinct deterministic permutations.
- Exact microbatch and four-step accumulation boundaries are materialized. Restart
  from every cursor reproduces the untouched suffix with no duplicate or omitted row.
- Invalid cursors, epochs, metadata, and status fail closed. Fifteen checks pass with
  zero training. Evidence identity:
  `bf92a5a502ff3f603dc967b201c656fe22ee4f717b0696398b533d5d48d9ac7f`.

## Gate 5 — optimizer and scheduler state — passed

- The complete 893,476-parameter graph maps into 123 named parameter tensors and
  two explicit zero AdamW moments per tensor. Seven runtime tensors bind optimizer,
  scheduler, accumulation, sampler, RNG, and disabled gradient-scaler state.
- Warmup starts at learning rate zero and every counter starts at step zero. The
  package binds the recipe, execution bundle, normalization, and sampler identities.
- Byte, metadata, status, authority, and rehashed nonzero-moment attacks fail closed.
  Fifteen checks pass without consuming data or performing backward or optimizer
  steps. Evidence identity:
  `79ab1647ac76517a63db11eaef6a86e78dd12570b284ed7ae3c2823d0a038f43`.

## Gate 6 — atomic resumable checkpoint — passed

- An atomic checkpoint binds exact initialized model, optimizer, normalization,
  sampler, and empty metric-history payloads to one run and checkpoint sequence.
  Resume reconstructs the exact unopened state at sequence zero.
- Cross-run resume, rollback, wrong-parent lineage, payload truncation, missing
  payload, cross-payload substitution, and rehashed optimizer-step escalation all
  fail closed. Repeated builds are byte deterministic and leave no temporary commit.
- Sixteen checks pass with zero rows, backward calls, optimizer steps, training, or
  physical authority. Evidence identity:
  `74e9b8faae800032577becb52e52c62a95f16c56299181e90575eb3402714775`.

## Gate 7 — validation selection boundary — passed

- Selection consumes only preregistered validation `position_rmse_m`, minimizes it,
  and resolves exact ties by lowest optimizer step and then checkpoint SHA-256.
- The dry-run package contains no weights, raw predictions, or targets. Candidates
  are visibly synthetic, untrained fixtures and do not claim an actual selected model.
- Fit, calibration, extra-metric, role, report-identity, duplicate, nonfinite, and
  payload attacks fail closed. Fifteen checks pass with zero training or authority.
  Evidence identity:
  `c5b8587a60df60afbc9b0b8aa401b73983bf478f0c92716930bbddf9b1da1965`.

## Gate 8 — calibration and final-test lifecycle — passed

- A receipt-bound state machine requires validation selection before calibration and
  calibration before final test. The final-test token is consumed exactly once.
- Calibration changes only temperature and aleatoric scale. Checkpoint, weights,
  recipe hyperparameters, normalization, and selection remain immutable, while both
  role reports exclude raw predictions and targets.
- Phase skipping, report-role and authority escalation, token misuse/reuse, state
  mutation, and payload tampering fail closed. Fixtures explicitly claim no actual
  calibration or test execution. Fifteen checks pass. Evidence identity:
  `48f28e5a1287b03a7dd9f5ac6cc22388126e1a89de8a2c3eb71d7e23b3143b4b`.

## Gate 9 — export preparation — passed

- Exact initialized SafeTensors, a model card, runtime manifest, status, and eight-gate
  lineage compile into a byte-deterministic export fixture. Optimizer state is excluded.
- An Ed25519 signature verifies the signed export manifest, but its key is explicitly a
  development fixture and is not production trusted.
- Weight, manifest, signature, card, upstream-gate, and authority attacks fail closed.
  The package is untrained, unevaluated, non-activatable, non-deployable, and has no
  simulation, hardware, or execution authority. Fifteen checks pass. Evidence identity:
  `06808f83955adeda55da4f5713131b8e60a6b972aa0127f5bc976223a04fd2ea`.

## Gate 10 — packaging and regression — passed

- All nine earlier gate identities replay exactly for 136/136 focused checks. Fourteen
  installed Python modules and nine installed CLIs match their source bytes, and
  source/installed signed-export inspection has the same functional digest.
- Python compilation and the warning-as-error native build pass. The sealed Round 632
  predecessor remains exact, and the complete registered suite passes 393/393 with
  zero failures, errors, or skips in 827.24 seconds.
- Gate 10 evidence identity:
  `500fad59c8b94e069759a336b4116f7ce9aa986ef65446c17c4e44f77118c9fc`.

## Sealed claim and score

Round 633 proves a deterministic, resumable, held-out-role-isolated, signed export
protocol ready for separately authorized training data and compute. It does not prove
that training occurred, that weights improved, that metrics generalize, or that a
model may control a simulator or robot. Actual training remains 2%, physical execution
authority remains false, and evidence-gated overall completion remains 92.72% (public
shorthand 93%).

# Round 633 Body-Conditioned Training Execution Protocol Plan

Status: preregistered before implementation  
User-data training execution: forbidden in this round  
Physical execution authority: false

## Purpose

Connect the sealed Round 631 graph model and sealed Round 632 portable dataset to the
existing resumable worker infrastructure through one immutable, no-code execution
protocol. A future explicitly authorized user must be able to start, pause, resume,
select, calibrate, test, and export without changing model, loss, optimizer, or
mathematical source code.

This round builds execution machinery and lifecycle proofs. It does not consume train
rows, update weights, open held-out targets to users, claim learned quality, or grant
simulation or hardware authority.

## Frozen gates

1. **Versioned training recipe:** one strict JSON recipe binds model, loss, optimizer,
   scheduler, clipping, batching, seeds, checkpoint cadence, selection metric,
   calibration rule, final-test policy, export format, and false authority.
2. **Immutable execution bundle:** onboarding, initialized checkpoint, batch, loss,
   recipe, embodiment, and held-out request identities copy into one self-contained,
   content-addressed package with no source-location dependence.
3. **Train-only normalization:** statistics are computed from train inputs only with
   named units, masks, zero-variance handling, exact receipts, and no held-out access.
4. **Deterministic sampler:** epoch/seed/receipt permutations and microbatch boundaries
   reproduce exactly across restart without duplicate or omitted train rows.
5. **Optimizer and scheduler state:** a typed AdamW/schedule state contract binds every
   trainable parameter, step, RNG state, gradient-scaling state, and recipe identity.
6. **Atomic resumable checkpoint:** model, optimizer, scheduler, sampler, normalization,
   metric history, and lineage commit atomically; truncation, substitution, rollback,
   and cross-run resume fail closed.
7. **Validation selection boundary:** validation metrics may select a checkpoint under
   the preregistered metric and tie-break only; they cannot fit, calibrate, alter the
   recipe, or expose targets.
8. **Calibration and final-test lifecycle:** calibration opens only after selection;
   final test is single-use after calibration and cannot change checkpoints,
   hyperparameters, thresholds, or normalization.
9. **Export preparation:** a selected/calibrated checkpoint can produce a signed,
   non-authorized SafeTensors/model-card/runtime manifest only after all lineage gates;
   dry-run fixtures are visibly untrained and undeployable.
10. **Packaging and regression:** installed/source behavior, all prior evidence,
    adversarial lineage, strict builds, and the complete registered suite pass.

## Claim boundary

Passing proves that the project has a body-conditioned training execution protocol
ready for separately authorized data and compute. It does not prove training happened,
that weights improved, that metrics generalize, or that a model may control a robot.


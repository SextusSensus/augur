# Round 640 — Built-in No-Code Training Backend Plan

Status: frozen before implementation  
Predecessor: sealed Round 639  
Overall completion at entry: 94.40%

## Motivation

Round 639 correctly translated measured model failures into a differentiable objective,
but its final handoff requires users to implement five callbacks. That is a backend
integration contract, not the no-code product promised in
`docs/36_self_service_training_platform.md`. A supported robotics user must be able to
select a versioned platform architecture, provide data semantics and compute, and run
the provided trainer without implementing a neural network, loss, optimizer, projection,
metrics, or checkpoint loop.

## Ten gates

1. Freeze and compile one platform-owned recurrent physical-state architecture.
2. Tensorize canonical histories, actions, horizons, masks, causal pairs, and bodies.
3. Implement the recurrent state/event/aleatoric/epistemic model and shape invariants.
4. Implement the platform-owned optimizer, seven-term loss, conflict projection, and metrics.
5. Add atomic non-executable checkpoints, exact resume, RNG, sampler, and lineage state.
6. Enforce train/validation/calibration/single-use-test isolation and frozen evaluation.
7. Verify deterministic CPU execution and declared accelerator compatibility/refusal.
8. Compile one declarative job into validate, train, evaluate, calibrate, and export stages.
9. Prove a supported user journey requires zero callbacks and zero source edits.
10. Replay focused evidence, install source/CLI parity, strict build, and full regression.

## Boundaries

This round builds executable infrastructure but does not run a training job, update a
checkpoint, access a hardware device, claim improvement, or authorize deployment. Real
training remains user/external work and must later pass blind held-out evaluation.

# Round 33 Dedicated Residual-Velocity Head Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 33 result inspection**

## Question

Can a velocity-specific residual model earn independent forecast authority where
the Round 28 joint position/velocity regression did not?

## Frozen model

Use the exact Round 28 context input available before the forecast horizon:
seven initial-state values, 72 diagnostic-context values, and sixteen future
command values. Do not use mechanism descriptors, targets at inference, future
telemetry, images, or video.

Fit a ridge regression on source fit data to predict final planar velocity
change relative to forecast-start velocity. Standardize inputs using source fit
only. For each ridge in `[1e-8, 1e-6, 1e-4, 1e-2, 1, 100, 10000]`, evaluate
blend factors `[0.25, 0.5, 0.75, 1.0]`, where the blend scales the learned
velocity change and zero would equal persistence. Select the ridge/blend pair
with lowest source-selection velocity RMSE, breaking ties by smaller blend then
larger ridge. Refit is forbidden after selection.

The explicit omission of blend zero prevents declaring a non-learned
persistence baseline to be a velocity model.

## Frozen authority and validity

The selected head earns velocity authority only if its 40-episode source-
calibration RMSE is at least 10% below persistence. Apply the unchanged Round 29
speed envelope and Round 31 invariant-aware support artifact. Velocity is valid
only when source authority passes, support passes, and the speed envelope
passes. Invalid values use a shape-preserving persistence placeholder that the
Round 32 consumer contract refuses.

## Acceptance gates

1. exact Round 28-32 data/evidence lineage and unchanged prior artifacts;
2. fit statistics and weights use source fit only; model selection uses source
   selection only; authority uses source calibration only;
3. selected ridge and blend exactly minimize the frozen selection trace;
4. source-calibration velocity RMSE is at least 10% below persistence, granting
   authority;
5. calibration valid-velocity coverage is at least 95%, and valid-velocity RMSE
   is at least 10% below same-subset persistence;
6. held-out valid-velocity coverage is at least 60%, and valid-velocity RMSE is
   no worse than same-subset persistence;
7. every raw speed-envelope violation is invalid and every valid velocity
   satisfies the envelope;
8. the validity consumer accepts valid velocity and refuses invalid velocity,
   malformed checkpoints, changed identities, missing context/commands,
   descriptors, future injection, invalid ridge/blend, and tampered validity;
9. all reported split metrics are computed from their declared role with zero
   target, descriptor, or future reads in inference/validity;
10. checkpoint, trace, decisions, metrics, refusals, and evidence reproduce
    byte-identically in a separate process while prior evidence stays unchanged.

## Claim boundary

Passing supports a dedicated partial velocity forecast in one deterministic
simulation benchmark. It does not establish full dynamics, calibrated
uncertainty, causal understanding, action authority, hardware safety, or
cross-robot generalization.

## Planned artifacts

- `src/velocity_head.py`;
- `configs/round33_velocity_head.json`;
- `checkpoints/round-33-velocity-head-v0_1.json`;
- `experiments/33_velocity_head_harness.py`;
- `data/round-33-velocity-head.json`;
- `docs/rounds/33_velocity_head.md`.

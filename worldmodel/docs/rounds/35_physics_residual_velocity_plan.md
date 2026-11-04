# Round 35 Physics-Residual Velocity Model Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 35 result inspection**

## Question

Can a learned residual correction improve the accepted Round 34 context-only
physics velocity baseline and earn partial velocity authority?

## Frozen model

Regenerate the exact Round 34 dataset and verify its digest. For each episode,
construct nine pre-forecast features:

1. two pulse-velocity components;
2. two forecast-start velocity components;
3. two finite-difference acceleration components;
4. pulse speed;
5. forecast-start speed; and
6. accumulated pre-forecast contact impulse.

Fit ridge regression on source fit to predict the two-component residual
`target_velocity - physics_baseline_velocity`. Standardize using source fit
only. Evaluate ridges `[1e-8, 1e-6, 1e-4, 1e-2, 1, 100, 10000]` and residual
blends `[0.25, 0.5, 0.75, 1.0]`. Select lowest source-selection RMSE, breaking
ties by smaller blend then larger ridge. Do not refit after selection.

## Authority and validity

The selected hybrid earns source authority only if calibration RMSE is at least
10% below the frozen physics baseline. A velocity is valid only when authority
passes, the unchanged Round 34 support ranges contain the episode, and predicted
speed is at most `2 m/s`. Invalid outputs carry a physics-baseline placeholder,
explicit invalidity, and must be refused by the Round 32 consumer contract.

## Frozen gates

1. exact Round 27, 33, and 34 evidence and exact Round 34 dataset lineage;
2. fit statistics/weights use source fit only, selection uses source selection
   only, authority uses source calibration only, and interpolation is untouched;
3. selected ridge/blend exactly minimizes the frozen selection trace;
4. calibration hybrid RMSE is at least 10% below the physics baseline and grants
   velocity authority;
5. calibration valid coverage is at least 95%, and valid RMSE is at least 10%
   below same-subset physics and 20% below persistence;
6. interpolation valid coverage is at least 80%, hybrid RMSE is no worse than
   same-subset physics, and at least 20% below persistence;
7. every out-of-support or speed-envelope case is invalid, every valid value is
   within support/envelope, and invalid consumers are refused;
8. valid velocity consumers succeed; malformed checkpoints, invalid ridge/
   blend, target/descriptor/future injection, missing features, nonfinite input,
   changed identity, and tampered validity are refused;
9. inference and validity read no target, descriptor, regime label, or future
   telemetry;
10. checkpoint, trace, decisions, metrics, refusals, and evidence reproduce
    byte-identically in another process while prior evidence remains unchanged.

## Claim boundary

Passing supports partial learned velocity forecasting on the Round 34 simulated
substrate, including unseen-friction interpolation. It does not validate the
earlier Round 28 task, arbitrary mechanisms, long horizons, actions, hardware,
safety, or cross-robot generalization.

## Planned artifacts

- `src/physics_residual_velocity.py`;
- `configs/round35_physics_residual_velocity.json`;
- `checkpoints/round-35-physics-residual-velocity-v0_1.json`;
- `experiments/35_physics_residual_velocity_harness.py`;
- `data/round-35-physics-residual-velocity.json`;
- `docs/rounds/35_physics_residual_velocity.md`.

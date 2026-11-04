# Round 39 Unified Learned-Position and Analytic-Velocity State Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 39 result inspection**

## Question

Can one shared simulated episode and horizon produce simultaneously
authoritative learned position and analytic velocity under a single enforced
state contract?

## Frozen substrate and velocity

Use the exact Round 34 dataset, `0.1 s` forecast horizon, support ranges, and the
exact Round 38 analytic velocity artifact. No velocity changes are permitted.

## Learned position model

Extract forecast-start and target object position from the diagnostic and
forecast phases of each Round 34 episode. Use eleven pre-forecast features:
forecast-start position (2), pulse velocity (2), forecast-start velocity (2),
finite-difference acceleration (2), pulse speed, forecast-start speed, and
pre-forecast contact impulse.

Fit ridge regression to forecast displacement relative to start position.
Candidates use ridges `[1e-8, 1e-6, 1e-4, 1e-2, 1, 100, 10000]` and blends
`[0.25, 0.5, 0.75, 1.0]`. Select by five-fold leave-one-source-friction-out
worst ratio to position persistence, breaking ties by smaller blend then larger
ridge. Then fit one final model on all source-fit episodes.

Source selection is an untouched audit. Source calibration grants position
authority only if RMSE is at least 20% below persistence.

## Unified dispatch

Both quantities share the Round 34 support decision. Learned position must also
remain in `[-2,2] m` and move at most `0.25 m`; analytic velocity must remain at
or below `2 m/s`. A unified state is consumable only when both quantities are
valid. Position provenance is `authoritative_model`; velocity provenance is
`authoritative_physics`.

## Frozen gates

1. exact Round 34 and 38 dataset, support, velocity artifact, protocol, and
   evidence lineage;
2. all position features are pre-forecast, dimensional, finite, and contain no
   target, descriptor, friction label, regime, or future telemetry;
3. every candidate has five disjoint friction-held-out folds and the selected
   candidate exactly minimizes worst persistence ratio;
4. final position checkpoint uses selected controls and source fit only;
5. source-selection and calibration position RMSE are each at least 20% below
   persistence, calibration grants learned position authority, and analytic
   velocity metrics reproduce Round 38;
6. calibration joint-valid coverage is at least 95%;
7. interpolation joint-valid coverage is at least 80%, position is at least 20%
   better than persistence, and velocity is at least 10% better than
   persistence on the identical joint-valid subset;
8. shared support and quantity envelopes invalidate the unified state; consumers
   accept both together only when both are valid and refuse partial states;
9. malformed checkpoints, changed component/composition identities, mismatched
   horizons, target/friction/descriptor/future injection, nonfinite input,
   tampered provenance, and placeholder mismatch are refused;
10. checkpoint, folds, decisions, joint metrics, refusals, and evidence reproduce
    byte-identically in another process while prior evidence remains unchanged.

## Claim boundary

Passing supports a unified learned-position plus analytic-velocity state forecast
on one short-horizon simulated friction task. It does not establish actions,
contacts as outputs, long horizons, arbitrary mechanisms, hardware, safety, or
cross-robot generalization.

## Planned artifacts

- `src/unified_state_model.py`;
- `configs/round39_unified_state_contract.json`;
- `checkpoints/round-39-unified-position-v0_1.json`;
- `experiments/39_unified_state_contract_harness.py`;
- `data/round-39-unified-state-contract.json`;
- `docs/rounds/39_unified_state_contract.md`.

# Round 32 Validity-Aware Partial Forecast Contract Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or Round 32 result inspection**

## Question

Can the system expose useful, quantity-specific forecasts without claiming that
a persistence placeholder is an accurate fallback when learned authority is
absent or the forecast is rejected?

Round 32 freezes the exact Round 28 model and data, Round 29 physical envelope,
Round 30 quantity authority, and Round 31 invariant-aware support artifact. It
does not retrain or change any threshold.

## Contract

Each physical quantity returns:

- `value`: learned prediction when valid, otherwise a persistence placeholder;
- `valid`: true only for `model_dispatched`;
- `reason`: `authoritative_model`, `physical_rejection`, `support_rejection`,
  or `insufficient_validation`;
- raw prediction and placeholder, retained for audit;
- model, authority, support, and envelope identities.

The placeholder keeps tensor shapes stable but is explicitly **not a forecast**.
A consumer must call a validity-enforcing accessor naming the required
quantities. It refuses invalid position or velocity rather than silently using
the placeholder. Unknown quantities and contradictory serialized validity are
also refused.

## Metrics

Accuracy is reported only where a quantity is valid. Coverage is reported
separately. Placeholder RMSE is reported descriptively but cannot support a
forecast-accuracy claim.

## Frozen acceptance gates

1. exact Round 28-31 evidence, model, data, authority, support, and envelope
   lineage; no retraining or threshold change;
2. calibration position validity coverage is at least 95%, and valid-position
   RMSE equals raw-model RMSE on the identical valid subset within `1e-12`;
3. calibration valid-position RMSE is at least 20% below same-subset
   persistence;
4. held-out position validity coverage is at least 60%;
5. held-out valid-position RMSE is at least 20% below same-subset persistence;
6. velocity validity is exactly zero because its source authority was denied;
7. every catastrophic or physically implausible raw position is invalid, and
   every valid position satisfies the physical envelope;
8. validity-enforcing consumers accept valid position and refuse invalid
   position, all velocity, unknown quantities, tampered validity/reason pairs,
   fallback mismatch, changed identity, and malformed artifacts;
9. no target, descriptor, or future telemetry influences validity decisions;
10. decisions, metrics, refusals, and evidence reproduce byte-identically in a
    separate process while Rounds 28-31 evidence remain unchanged.

## Claim boundary

Passing supports a validity-aware partial position-forecast contract in one
simulation benchmark. It does not validate velocity, persistence accuracy,
actions, planning, hardware safety, causal understanding, or cross-robot
generalization.

## Planned artifacts

- `src/partial_forecast.py`;
- `configs/round32_partial_forecast.json`;
- `experiments/32_partial_forecast_harness.py`;
- `data/round-32-partial-forecast.json`;
- `docs/rounds/32_partial_forecast_contract.md`.

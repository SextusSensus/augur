# Round 30: Quantity-Specific Forecast Authority

Date: 2026-08-09  
Result: **failed (5/10 gates passed)**  
Evidence: `data/round-30-quantity-authority.json`

## What was tested

Round 30 kept the exact Round 28 model and dataset and the Round 29 physical
envelope. It added source-calibration authority for position and velocity
independently plus a twelve-value, physically named context-support test. It
did not retrain model weights.

The preregistered authority margin was 10%. Position was authorized: model RMSE
was `0.013844 m`, versus `0.065860 m` for persistence. Velocity was denied:
`0.006449 m/s` versus `0.006730 m/s` improves by only 4.18%, below the margin.

## Result

The authority logic behaved correctly, so velocity equalled persistence
exactly. The wrapper failed because reduced support rejected all 40 calibration
and all 330 held-out episodes. No learned position forecast was dispatched.

The support threshold was `3.5528`. A constant earliest-contact-onset feature
received the frozen `1e-9` scale floor, making small cross-split changes appear
arbitrarily far from support. Support AUROC for the worst raw-position-error
quintile was only `0.5281`, near chance. All 60 catastrophic raw cases were
nevertheless contained by physical or support fallback, with zero implausible
learned dispatches.

## Gate outcome

Passed: exact lineage; independent source authority; declared source-only
features; physical containment and exact fallback; strict refusals and
deterministic replay.

Failed: combined position improvement; dispatched-subset position advantage;
calibration fallback cost; support risk discrimination; overall acceptance.

## Scientific interpretation

This does not reject quantity-specific authority. It rejects naive
per-coordinate z-score support when a physically meaningful coordinate is
constant or nearly constant in a small source split. A tiny numerical scale
floor does not create epistemic information; it creates an unstable distance.

The next preregistered experiment should distinguish invariant coordinates from
continuous coordinates, define categorical equality or remove non-informative
dimensions using source data only, and require source-calibration coverage
before held-out dispatch. Round 30 thresholds must not be changed after seeing
this result.

## Claim boundary

No new authority claim is accepted. The valid boundary remains Round 29's
fail-closed simulated wrapper. This does not authorize robot action, hardware
deployment, or safety claims.

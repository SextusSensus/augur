# Round 43: Independent Contact-Occurrence Authority

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-43-contact-occurrence-authority.json`

## What was tested

Round 43 extracted only the frozen force-bearing occurrence component from the
Round 42 checkpoint. It did not refit weights, recalibrate temperature, or reuse
the failed impulse output. The model was wrapped in a fail-closed contract that
binds every probability to the model, authority, target, and dataset identities.

## Result

| Metric | Source authority | Unseen-friction interpolation |
|---|---:|---:|
| AUROC | `1.0000` | `0.9933` |
| Brier score | `0.00874` | `0.02805` |
| Brier improvement | 96.5% | 88.8% |
| ECE, five bins | `0.0363` | `0.0378` |

All 110 emitted probabilities were finite, bounded, marked valid, and accepted
by an identity-checking consumer. Interpolation predictions were exactly equal
to the frozen Round 42 predictions. Ten malformed or over-broad cases were
refused, including changed identities and injected impulse fields.

## Accepted claim

The system now has an identity-bound, calibrated probability of force-bearing
contact on the Round 40 short-horizon simulation task, including the tested
friction interpolation.

## Boundary

Impulse magnitude and uncertainty remain invalid. This result does not establish
general collision prediction, integration with the unified state forecast,
action selection, hardware transfer, or safety. Contact occurrence becomes one
authoritative quantity, not a complete physical-interaction model.

## Next falsifiable step

Integrate the valid occurrence probability beside the accepted Round 39 position
and velocity quantities in one joint forecast contract. Preserve separate
validity and identity for all three quantities; do not add impulse.

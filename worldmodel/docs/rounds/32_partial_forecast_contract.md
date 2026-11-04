# Round 32: Validity-Aware Partial Forecast Contract

Date: 2026-08-09  
Result: **passed (10/10 gates)**  
Evidence: `data/round-32-partial-forecast.json`

## Accepted result

Round 32 separates authoritative forecasts from shape-preserving placeholders.
Every position and velocity quantity carries an explicit validity bit, reason,
raw value, placeholder, and artifact identities. Consumers must request named
quantities through a validity-enforcing accessor; invalid data is refused.

The round froze the Round 28 model, Round 29 physical envelope, Round 30
quantity authority, and Round 31 invariant-aware support. No weights or
thresholds changed.

## Measurements

| Split | Valid position coverage | Valid model RMSE | Same-subset persistence RMSE |
|---|---:|---:|---:|
| Source calibration | 97.5% (39/40) | `0.013741 m` | `0.065356 m` |
| Held-out regimes | 63.6% (210/330) | `0.023933 m` | `0.087287 m` |

The authoritative held-out position estimate improves on persistence by 72.6%
on exactly the same episodes. All 60 catastrophic raw position predictions are
invalid. Every valid position satisfies the physical envelope.

Velocity validity is exactly zero. Its tensor placeholder is persistence, but
the contract marks it invalid and the consumer accessor refuses it. Placeholder
RMSE is retained only as an audit statistic and is not forecast evidence.

## Contract semantics

- `authoritative_model`: valid learned quantity;
- `physical_rejection`: invalid because the raw quantity violates the physical
  envelope;
- `support_rejection`: invalid because context is outside calibrated source
  support;
- `insufficient_validation`: invalid because the quantity did not earn source
  authority.

Serialized reason/validity contradictions, mismatched placeholders, changed
artifact identities, duplicate or unknown quantity requests, invalid position,
and every velocity request are refused.

## Scientific importance

Round 31 failed by treating abstention as implicit fallback authority. Round 32
removes that false equivalence. A system may say “I do not have an authoritative
velocity estimate” while preserving a stable transport shape. Downstream robot
software cannot mistake the placeholder for a validated prediction when using
the enforced interface.

## Accepted claim and limits

Accepted: **a validity-aware partial position-forecast contract in one
deterministic simulation benchmark**.

Not accepted: valid velocity forecasting, persistence accuracy, action or
policy authority, causal identification, hardware safety, cross-robot
generalization, or real-world deployment readiness.

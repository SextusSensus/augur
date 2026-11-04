# Round 48: Temporal Support and Fail-Closed Dispatch

Date: 2026-08-09  
Result: **failed (8/10 gates passed)**  
Evidence: `data/round-48-temporal-support-dispatch.json`

## Experiment

Round 48 fit an axis-aligned support artifact using only Round 40 source-fit
inputs plus the physical velocity-reference interval. Invariant forecast duration
and `1/60 s` diagnostic reference were preserved exactly. No rollout labels,
errors, targets, friction names, or future results influenced support.

Unsupported forecasts were replaced by current-state position and velocity plus
an uninformative contact probability of `0.5`; all three quantities were marked
invalid with `support_rejection` and refused by the joint consumer.

## What worked

- Every step-1-and-later transition was rejected in both source and unseen roles.
- All 48 catastrophic unseen transitions were contained.
- Supported predictions retained excellent position/contact quality and velocity
  noninferiority.
- Every rejected forecast used exact placeholders and was refused downstream.
- No impulse field or unsupported output reached the consumer.

## Why the round failed

Two gates failed:

1. unseen step-0 coverage was 91.7%, below the preregistered 95% minimum;
2. source catastrophic containment was 97.6%, not 100%: two supported step-0
   velocity cases exceeded the per-case 1.25x best-baseline threshold.

The box artifact therefore over-rejects some valid unseen inputs while missing
two quantity-specific velocity risks. It is useful evidence, but it does not earn
support authority.

## Scientific interpretation

The invariant reference duration perfectly identifies the known later-step
semantic shift. However, a single joint axis-aligned box cannot express the
difference between position, velocity, and contact reliability inside the
one-step region. Shared input support is not equivalent to quantity-specific
prediction validity.

## Decision

No temporal-support authority is accepted. The Round 47 rollout boundary remains
in force. The dispatcher implementation demonstrates exact fail-closed behavior,
but its support decision must not yet be deployed.

## Next falsifiable step

Fit quantity-specific support scores on source fit, select features without
targets, and calibrate coverage thresholds on untouched source calibration.
Position, velocity, and contact must be independently invalidatable. Require at
least 95% step-0 coverage per valid quantity and containment of every
quantity-specific catastrophic error before composing their validity flags.

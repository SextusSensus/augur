# Round 49: Quantity-Specific Causal Temporal Dispatch

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-49-quantity-temporal-dispatch.json`

## Accepted dispatcher

Round 49 separates three decisions that Round 48 incorrectly compressed into
one support box:

- the `1/60 s` reference interval determines whether the transition has the
  validated temporal meaning;
- passive actions use the exact authoritative analytic velocity law;
- active actions use the authoritative learned hybrid when temporally supported.

Position and contact keep their independent learned authorities and physical
bounds. Later transitions with a `0.1 s` reference interval return exact current-
state placeholders, mark every quantity invalid, and fail required consumption.

## Results

| Audit role | Step-0 joint validity | Later joint validity | Prior catastrophes contained/repaired |
|---|---:|---:|---:|
| Source rollout calibration | 100% | 0% | 82/82 |
| Unseen friction | 100% | 0% | 48/48 |

There were zero dispatched catastrophes. On valid unseen step-0 transitions:

- position RMSE was `0.00181 m` versus `0.08026 m` persistence;
- velocity exactly equalled the best analytic baseline at `0.06016 m/s`;
- contact Brier score was `1.31e-7`.

All valid triples were accepted by the identity-checking consumer. Every invalid
later triple was refused. Passive velocity carries `authoritative_physics` and a
separate Round 38 component/authority identity; learned velocity carries
`authoritative_model` and the Round 45 identities.

## Scientific interpretation

Epistemic validity is not always a binary choice between using a learned model
and abstaining. When a narrower physical mechanism has independent authority,
the correct response can be quantity-specific fallback. Here that preserves
complete first-transition coverage without allowing temporal extrapolation.

## Claim boundary

Accepted: **quantity-specific causal dispatch that preserves the validated first
transition and contains the known later temporal shift**.

Later transitions remain invalid. This is not rollout prediction, planning,
policy learning, hardware readiness, or safety certification.

## Next falsifiable step

Build the multi-transition dataset that Round 47 showed is missing. The state
must include current robot-object relative pose and velocity, previous action,
actual elapsed duration, and recent-window contact history. Establish balanced
source/selection/calibration/unseen roles before training any temporal model.

# Round 49 Quantity-Specific Temporal Dispatch Plan

Date preregistered: 2026-08-09  
Status: **preregistered before dispatch-result inspection**

## Question

Can quantity-specific causal dispatch preserve complete valid first-transition
coverage, contain every Round 47 catastrophic output, and reject every later
temporal shift?

## Frozen decision logic

The exact `1/60 s` velocity-reference interval remains an unconditional temporal
support invariant. When it differs, position, velocity, and contact are all
invalid with exact placeholders.

At the supported boundary:

- position uses the frozen learned model subject to its physical envelope;
- contact uses the frozen calibrated probability subject to `[0,1]` bounds;
- velocity uses frozen authoritative analytic physics for passive commands
  (`idle` and `retract`) and the frozen Round 45 hybrid for active commands,
  subject to the speed envelope.

The action-mode rule is physics-declared and target-free. No threshold is chosen
from Round 47 errors. Component and authority identities remain explicit, and
velocity provenance distinguishes `authoritative_physics` from
`authoritative_model`.

## Frozen gates

1. exact Round 38, 46, 47, and 48 lineage and component identities;
2. temporal and action-mode decisions use only declared current inputs;
3. all source and unseen step-0 quantities are valid;
4. all step-1-and-later quantities are invalid;
5. every Round 48 catastrophic raw transition is either rejected or repaired so
   the dispatched quantity is no longer catastrophic;
6. valid source and unseen position/velocity are noninferior to their best
   baselines and contact Brier score <= 0.05;
7. passive velocity equals analytic physics exactly and active supported velocity
   equals the frozen hybrid exactly;
8. consumers accept all valid step-0 triples, refuse every later triple, and
   accept declared valid subsets only;
9. malformed provenance, changed interval/action/identity, partial validity,
   target/friction/future injection, and impulse fields are refused;
10. decisions, forecasts, refusals, and core evidence reproduce byte-identically
    in another process while prior artifacts remain unchanged.

## Claim boundary

Passing accepts quantity-specific fail-closed temporal dispatch for the known
five-step audit. It does not make later predictions valid, extend the model's
state representation, or authorize rollout, planning, hardware, or safety.

## Planned artifacts

- `src/quantity_temporal_dispatch.py`;
- `configs/round49_quantity_temporal_dispatch.json`;
- `experiments/49_quantity_temporal_dispatch_harness.py`;
- `data/round-49-quantity-temporal-dispatch.json`;
- `docs/rounds/49_quantity_temporal_dispatch.md`.

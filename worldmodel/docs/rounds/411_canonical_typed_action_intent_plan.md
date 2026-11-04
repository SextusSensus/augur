# Round 411 preregistration: canonical typed action-intent layer

## Objective

Canonicalize ABI v55 typed action intent as a typed parent of canonical ABI v74, preserving
the physical action schema while excluding inactive fixed-capacity axes.

## Contract

Encode materialized/abstained status; intent and catalog identities; candidate, action
space, embodiment, schema and catalog provenance; control mode; active dimension; active
axis units and exact finite binary64 values; and child tuple

`(kind=live_state_revalidation, logical_abi=54, canonical_abi=74, id=H(E_54(state)))`.

Materialization requires a revalidated child whose candidate and action space match the
intent. Units must be admissible for the selected control mode, normalized grippers must
have dimension one, and inactive capacity must be canonical zero and excluded from wire
identity. An abstaining child produces the unique empty action intent.

## Gates

1. replay and byte-bind materialized intents for every control mode and upstream abstention;
2. recompute and bind the canonical ABI v74 child digest;
3. enforce candidate/action-space linkage and canonical materialized/abstained states;
4. validate dimension, mode-specific units, finite values, and gripper dimensionality;
5. exclude inactive axis capacity and prove catalog-order independence of selected intent;
6. prove decode-resolve-encode idempotence and independent-allocation equality;
7. reject wrong child, malformed, noncanonical inactive, NaN/infinite, and capacity
   failures atomically;
8. report variable parent and complete descendant graph byte sizes;
9. deterministic C17/package API;
10. keep device mapping and runtime/hardware/execution authority false.

## Claim boundary

Passing will establish canonical ABI v55 over ABI v74 through v70. A typed action intent
is mathematical proposal data, not an actuator command: it will not map axes to hardware,
apply calibration, approve a device, transmit values, or authorize execution.

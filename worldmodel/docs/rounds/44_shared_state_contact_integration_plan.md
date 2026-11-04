# Round 44 Shared State-Contact Integration Plan

Date preregistered: 2026-08-09  
Status: **preregistered before shared-episode result inspection**

## Question

Can the frozen Round 39 position and velocity components and frozen Round 43
contact-occurrence component remain authoritative when evaluated together on the
same Round 40 episode, future action, and `0.1 s` horizon?

## Why this audit precedes composition

Round 39 was validated with an idle forecast command. Round 43 was validated on
five future-action interventions. Placing their outputs in one object would not
prove a joint world transition. The components must first be tested against the
same action-conditioned future state and contact target.

## Frozen procedure

Load, without refitting, the Round 39 position checkpoint and analytic velocity
formula and the Round 43 occurrence model and authority. Regenerate the exact
Round 40 episodes. Build state inputs from each episode's pre-forecast phases and
contact inputs from its declared payload. Evaluate position, velocity, and
force-bearing occurrence against the single forecast phase. Report every action
separately and the aggregate interpolation split.

## Frozen gates

1. exact Round 39, 40, 41, and 43 artifact lineage and `0.1 s` horizon;
2. checkpoint and occurrence predictions remain frozen with zero refitting;
3. one episode identifier and forecast phase supplies all three targets;
4. no target, friction, descriptor, or future telemetry is read at inference;
5. interpolation position RMSE is at least 20% below persistence;
6. interpolation velocity RMSE is at least 10% below persistence;
7. interpolation contact AUROC >= 0.90, Brier improvement >= 20%, ECE <= 0.15;
8. every action has finite position, velocity, and probability predictions and
   at least one force-bearing and one non-force-bearing case where defined;
9. target/friction/future injection, missing action, horizon mismatch,
   nonfinite values, changed model identities, and impulse output are refused;
10. audit evidence reproduces byte-identically in another process while prior
    artifacts remain unchanged.

## Decision rule

Only 10/10 permits implementation of a joint authoritative envelope. Any failed
state-transfer gate blocks composition and requires an action-conditioned state
model. Passing contact gates cannot lend authority to failed state quantities.

## Planned artifacts

- `configs/round44_shared_state_contact_integration.json`;
- `experiments/44_shared_state_contact_integration_harness.py`;
- `data/round-44-shared-state-contact-integration.json`;
- `docs/rounds/44_shared_state_contact_integration.md`.

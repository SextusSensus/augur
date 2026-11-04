# Round 50 Time-Consistent Multi-Transition Substrate Plan

Date preregistered: 2026-08-09  
Status: **preregistered before dataset-result inspection**

## Question

Can we construct a deterministic, balanced, causally timed dataset suitable for
learning repeated physical transitions without reusing the inconsistent
single-boundary representation that failed in Round 47?

## State representation

Each pre-action state contains exactly 22 observable scalars:

1. robot position `(x,y)`;
2. object position `(x,y)`;
3. object-minus-robot relative position `(x,y)`;
4. observed robot velocity from realized displacement/time `(x,y)`;
5. object velocity `(x,y)`;
6. object-minus-robot relative velocity `(x,y)`;
7. previous commanded action `(x,y)`;
8. declared future commanded action `(x,y)`;
9. elapsed time since the previous observation;
10. the two most recent force impulses;
11. the corresponding two force-bearing flags;
12. transition index.

Targets record next robot/object position, next observed robot/object velocity,
force-bearing occurrence, and impulse. Friction is metadata only and never part
of the model input. All relative quantities and history windows must reconstruct
exactly from the trace.

## Balanced causal design

Use source frictions `[0.1,0.3,0.55,0.8,1.1]` and unseen frictions
`[0.2,0.65,0.95]`. Create paired initial-history groups. Each group contains all
five cyclic rotations of `retract, idle, chase, fast_chase, lateral_chase`, so
every action occurs once per sequence and equally at every transition index.

Roles are disjoint: two paired groups per source friction for fit, one each for
selection and calibration, and one per unseen friction. Every sequence has five
`0.1 s` transitions after the common preamble. Seeds are new and unique per
simulation while paired-group initialization remains identical by construction.

## Frozen gates

1. exact simulator protocol, fixed `1/240 s` physics step, five transitions, and
   finite bounded energy;
2. exact 22-scalar schema, dimensions, units, and strict malformed-input refusal;
3. balanced friction, action, transition-index, schedule, and role counts;
4. disjoint sequence identities/seeds and identical pre-action history within
   each matched group at transition zero;
5. relative pose/velocity and realized robot velocity reconstruct exactly;
6. adjacent transition targets and next inputs are exactly continuous, including
   action, elapsed-time, and two-step contact-history updates;
7. no target, friction, future contact/impulse, or future telemetry appears in
   the input state; future command is the only declared intervention;
8. every role contains force and non-force outcomes, moving object targets, and
   nonzero state/action variation;
9. matched first-action interventions show fast-chase minus retract force rate
   >= 0.6 and chase-family minus retract mean impulse >= `0.01 N s`;
10. full dataset and evidence reproduce byte-identically in another process
    while Round 47-49 evidence remains unchanged.

## Claim boundary

Passing accepts a multi-transition research substrate and permits temporal model
training. It does not accept a temporal model, rollout, planner, policy,
hardware behavior, or safety claim.

## Planned artifacts

- `src/temporal_transition_substrate.py`;
- `configs/round50_multitransition_substrate.json`;
- `experiments/50_multitransition_substrate_harness.py`;
- `data/round-50-multitransition-substrate.json`;
- `docs/rounds/50_multitransition_substrate.md`.

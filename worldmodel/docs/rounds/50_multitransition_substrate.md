# Round 50: Time-Consistent Multi-Transition Substrate

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-50-multitransition-substrate.json`

## Accepted dataset

Round 50 creates the first training-ready temporal substrate in the project:

- 115 persistent PyBullet sequences;
- 575 causally ordered `0.1 s` transitions;
- 50 fit, 25 selection, 25 calibration, and 15 unseen-friction sequences;
- five matched cyclic action schedules per initial-history group;
- an exact 22-scalar structured state and six target fields.

Dataset SHA-256:
`3947d9c1752204fcbdfdf0020b4aec78a987d9d14347e0fc694f2df122133764`.

## Time-consistent state

Each input records current robot/object pose and velocity, relative pose and
velocity, previous and future commands, actual elapsed duration, a two-transition
force/impulse history, and transition index. Robot velocity is observed from
realized displacement divided by elapsed time, not assumed equal to command.

Every relative quantity reconstructs exactly. Every transition target becomes
the appropriate next input, including robot/object state, previous action,
elapsed time, and shifted contact history.

Friction remains metadata and is excluded from input. Targets, future contact,
future impulse, and future telemetry are also excluded. The only future input is
the declared action intervention.

## Balance and diversity

Every action occurs equally overall and at every transition index in every role.
All 22 features vary. Force prevalence remains balanced:

| Role | Transitions | Force prevalence | Moving-target rate |
|---|---:|---:|---:|
| Fit | 250 | 36.4% | 88.4% |
| Selection | 125 | 36.8% | 89.6% |
| Calibration | 125 | 38.4% | 90.4% |
| Unseen friction | 75 | 37.3% | 89.3% |

Matched first actions show a fast-chase-minus-retract force-rate effect of `1.0`
in every role and a chase-family impulse effect near `0.149 N s`.

## Scientific meaning

The Round 47 failure resulted from reusing a single-boundary state that was not
temporally closed. Round 50 supplies the missing recurrence variables and causal
sequence roles. It is a candidate Markov state whose sufficiency must be tested
by model performance and residual diagnostics, not assumed from its schema.

## Claim boundary

Accepted: **a balanced, deterministic, time-consistent multi-transition
simulation substrate suitable for temporal-model research**.

No temporal model, rollout authority, planner, policy, hardware behavior, or
safety claim is accepted yet.

## Next falsifiable step

Train a source-fit one-transition temporal model for next position and velocity
plus contact occurrence, select controls on source selection, grant authority on
source calibration, and audit untouched friction. Compare against persistence,
analytic physics, and the Round 49 dispatcher. Do not train impulse magnitude in
the same head.

# Round 23 External Long-Horizon Structured Reasoning

Date: 2026-08-09

## Decision

Round result: **10/10 PASS**  
Accepted boundary: **bounded action-sequence-conditioned autoregressive
structured prediction on one independently sourced simulated task**  
Visual input: **none**  
Causal identification: **not established**  
Real-world/hardware evidence: **none**  
Project completion: **false**

## Method

Round 23 retains the exact Round 19 LeRobot source, revision, SHA-256, license,
and episode splits. Each transition now also preserves the next two-dimensional
agent state from the adjacent source row; maximum continuity error is zero.

Two residual-ridge transitions are composed:

- agent state and proposed action predict next agent displacement;
- agent state, sixteen environment keypoint coordinates, relative geometry,
  and action predict next environment displacement.

At rollout start the model receives only initial agent state, initial
environment keypoints, and a recorded sequence of proposed future actions.
Predicted agent and environment states feed the next step. Future observations
are inaccessible to the rollout API and appear only in scoring. A separately
labelled teacher-forced diagnostic reads actual state at each step and is never
reported as autoregressive evidence.

Action-conditioned and action-ablated models use the same training episodes,
ridge family, candidate grid, validation horizon-four selection, and rollout
implementation. Persistence holds initial state.

## Held-Out Results

Environment endpoint RMSE is reported in undocumented source-native coordinate
units.

| Horizon | Windows | Conditioned all | Ablated all | Persistence all | Conditioned dynamic | Ablated dynamic | Persistence dynamic |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 4,077 | **2.1263** | 2.2121 | 2.4969 | **2.8878** | 3.0990 | 3.7382 |
| 2 | 4,046 | **4.1684** | 4.3406 | 4.9435 | **5.5229** | 5.9250 | 7.1950 |
| 4 | 3,984 | **8.0544** | 8.3641 | 9.7045 | **10.2169** | 10.8879 | 13.4019 |
| 8 | 3,860 | **15.0825** | 15.4301 | 18.6382 | **17.8264** | 18.5150 | 23.4713 |

At horizon four, conditioned dynamic RMSE is 6.16% below the matched
action-ablated model and 23.77% below persistence. At horizon eight the gains
are 3.72% and 24.05%. The shrinking advantage over action ablation and 6.17x
growth from one-step to eight-step dynamic error are important negatives: the
model remains useful relative to the comparators but is not stable or precise
over long horizons.

Agent endpoint prediction benefits strongly from action conditioning:

| Horizon | Conditioned | Ablated | Persistence |
| ---: | ---: | ---: | ---: |
| 1 | **0.7584** | 7.9889 | 8.0232 |
| 2 | **1.0477** | 15.7557 | 15.8869 |
| 4 | **1.2089** | 30.2416 | 30.7399 |
| 8 | **1.2114** | 54.1452 | 55.9184 |

## Action Alignment And Counterfactual Sensitivity

At horizon four, a seeded permutation of complete action sequences increases
dynamic environment RMSE from 10.2169 to 12.3089, a 20.48% degradation. This
shows that the learned rollout uses alignment between state and proposed action
sequence; it does not establish that the dataset identifies causal effects.

For 100 frozen pairs, two substantially different recorded action sequences are
applied to the same initial predicted state. All 100 produce finite, distinct
environment endpoints without target-state access. The minimum action-sequence
distance is 94.97 native units and the minimum predicted endpoint difference is
5.91 native units. These are intervention-like model queries, not verified
counterfactual outcomes.

## Leakage And Refusal Evidence

Every autoregressive audit reports only `initial_agent`,
`initial_environment`, and `actions`, with zero future-observation reads.
Six invalid inputs are refused:

1. broken next-agent continuity;
2. episode split leakage;
3. missing next-agent target;
4. non-finite planned action;
5. mismatched declared horizon; and
6. attempted future-environment injection.

## Reproducibility

Internal repeat and separate-process reproduction select identical weights and
produce identical rollout rows and metrics. Round 19 evidence remains unchanged.
The evidence SHA-256 is
`627de63ebad024483146a5a57cb8a170e44f6ed2df1a224112b1ac546d5e6e76`;
the content-level reproduced core SHA-256 is
`b813e8fbd9635b7f2e8b35272cb7bdbac79e19cb7421554935b3146d5468b61f`.

## Critic And Claim Boundary

The model is conditioned on action sequences recorded from successful or
unsuccessful demonstrations; it does not generate, optimize, or verify novel
plans. Dataset actions may be correlated with unobserved controller state or
demonstrator intent, so shuffled-plan degradation is predictive evidence, not
causal identification. The environment is simulated, one-task,
single-embodiment, and expressed in non-SI coordinates.

Autoregressive error compounds substantially. Teacher-forced horizon-eight
environment endpoint RMSE is 2.1448 versus 15.0825 autoregressively, exposing
state-distribution drift as the dominant open problem. There is no contact
state, force, object pose semantics, closed-loop success evaluation, novel
action distribution, uncertainty propagation, or real-world calibration.

Passing therefore supports bounded open-loop structured prediction through the
tested eight-step report, with the scientific acceptance threshold frozen at
four steps. It does not support indefinite rollout, physical causality,
planning competence, or robot deployment.

## Artifacts

- `src/lerobot_adapter.py`: next-agent transition targets.
- `src/sequence_dynamics.py`: window construction, model selection,
  autoregressive and teacher-forced rollouts, metrics, and input audit.
- `configs/round23_external_long_horizon.json`: frozen horizons and gates.
- `experiments/23_external_long_horizon_harness.py`: ten-gate Gauntlet.
- `checkpoints/round-23-sequence-dynamics-v0_1.json`: selected model pair.
- `data/round-23-external-long-horizon.json`: machine evidence.
- `docs/rounds/23_external_long_horizon_reasoning_plan.md`: preregistration.

## Next Direction

Address autoregressive distribution shift explicitly. Candidate methods should
be preregistered against the same frozen windows and include multi-step training,
scheduled state corruption, uncertainty growth, and receding-horizon
replanning. Improvements must be compared to this unchanged rollout, not only
to persistence.

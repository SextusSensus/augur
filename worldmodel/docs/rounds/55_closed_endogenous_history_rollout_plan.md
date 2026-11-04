# Round 55 Closed Endogenous-History Rollout Plan

Date preregistered: 2026-08-09  
Status: **preregistered before closed-rollout result inspection**

## Question

Can the frozen state, contact, and conditional impulse models run for five
transitions while recursively generating every endogenous input—object state,
force history, and impulse history—without recorded transition outcomes?

## Frozen joint semantics

- load the exact Round 51 state/contact and Round 54 impulse checkpoints;
- bind all three core identities in one adapter artifact;
- use contact probability threshold `0.5` to materialize a deterministic force
  event;
- emit conditional mean impulse when the event is true, exactly zero otherwise;
- shift history exactly as the Round 50 simulator did:
  `[older, newer] -> [newer, generated_current]`;
- initialize transition zero from its observed preamble state;
- for transitions 1-4, replace object position, object velocity, both derived
  relative vectors, both force-history values, and both impulse-history values;
- retain only observed robot state, actions, elapsed time, and transition index.

No recorded force, impulse, object state, target, trace, or friction after the
initial state may influence a recursive input.

## Baselines and metrics

Compare state against the identical recursive constant-velocity baseline. Score
contact probabilities and thresholded events at every horizon. Score generated
unconditional impulse (zero when predicted noncontact) against the true
unconditional impulse, with zero impulse as baseline. Reuse the frozen Round 53
degree-2 support threshold `7.807743199076042`.

## Frozen gates

1. exact Round 50/51/52/53/54 lineage and three checkpoint identities;
2. exact adapter identity, threshold, unit, and history-shift recurrence;
3. exact coverage of 40 sequences/200 transitions, 160 recursive object/history
   replacements, and zero post-initial endogenous oracle reads;
4. model position and velocity RMSE each beat recursive persistence at every
   horizon in calibration and unseen friction;
5. final-horizon position/velocity RMSE are <=4x their Round 52 teacher-forced
   final-index errors in both roles;
6. full-role contact AUROC >=0.85, Brier improvement >=0, ECE <=0.20, and event
   balanced accuracy >=0.75 in both roles;
7. unconditional impulse RMSE beats the zero baseline in both roles, with finite
   nonnegative outputs and exact zero whenever predicted contact is false;
8. support coverage is >=80% at every calibration horizon and >=60% at every
   unseen horizon; physical displacement/speed envelope coverage is >=90%;
9. wrong identities/units/threshold/history order, target/friction/trace/future
   injection, oracle post-initial history, nonfinite state, and unsigned adapter
   use are refused;
10. full endogenous closure is true and adapter, predictions, metrics,
    refusals, and evidence reproduce byte-identically in another process while
    upstream artifacts remain unchanged.

## Claim boundary

Passing grants a bounded five-transition closed endogenous rollout on the Round
50 simulated task. It does not establish arbitrary-horizon stability, stochastic
multimodal rollout, planning, policy, hardware transfer, or safety.

## Planned artifacts

- `src/endogenous_history_adapter.py`;
- `configs/round55_closed_endogenous_history_rollout.json`;
- `checkpoints/round-55-endogenous-history-adapter-v0_1.json`;
- `experiments/55_closed_endogenous_history_rollout_harness.py`;
- `data/round-55-closed-endogenous-history-rollout.json`;
- `docs/rounds/55_closed_endogenous_history_rollout.md`.

# Round 47 Receding-Horizon Physical Rollout Plan

Date preregistered: 2026-08-09  
Status: **preregistered before sequence-result inspection**

## Question

Does the frozen Round 46 joint forecast remain useful and calibrated when
repeated across five observe-predict-act-observe transitions?

## Protocol

Create new deterministic PyBullet sequences, disjoint from training seeds: four
sequences at each of five source frictions for rollout calibration and four at
each of three unseen interpolation frictions for external audit. Each sequence
uses the frozen action schedule `idle, chase, fast_chase, lateral_chase,
retract`, with `0.1 s` per transition.

Before every action, read only current structured state, the previous observed
boundary velocity, accumulated past contact impulse, and the declared future
command. Predict position, velocity, and force-contact probability; then execute
the action and record the next state and force-bearing target. Re-observe after
every transition. There is no teacher-forced future input and no open-loop state
fabrication.

The velocity reference interval is the original diagnostic interval at step 0
and the actual `0.1 s` elapsed transition thereafter. All model weights and
single-step authorities remain frozen. Later-step predictions are audit
candidates, not authoritative outputs, until this round passes.

## Frozen gates

1. exact Round 40, 41, 43, 45, and 46 lineage and component identities;
2. persistent simulator protocol, fixed action schedule, unique new seeds, and
   exactly five causally ordered transitions per sequence;
3. only past/current observables and the future command are read at inference;
4. rollout-calibration aggregate position improves >= 20%, velocity improves
   >= 10% over the better baseline, contact AUROC >= 0.90, Brier improves >=
   20%, and ECE <= 0.15;
5. unseen-friction aggregate metrics meet the same thresholds;
6. at every step, position and velocity RMSE are no more than 25% worse than
   their respective best baselines, and contact probabilities remain finite;
7. at least 95% calibration and 80% external transitions satisfy the Round 46
   physical envelopes, with uninterrupted identity continuity per sequence;
8. malformed state, probability, command, reference interval, action schedule,
   target/friction/future injection, and changed identities are refused;
9. all traces have finite monotonic time, bounded energy, and both force and
   non-force outcomes in each audit role;
10. traces, metrics, refusals, and core evidence reproduce byte-identically in
    another process while every prior artifact remains unchanged.

## Decision rule and boundary

Passing grants bounded five-step receding-horizon audit authority on this
simulation task. Failure preserves only Round 46 one-step authority and locates
the first drift mechanism. Neither outcome grants open-loop rollout, planning,
policy, hardware, or safety authority.

## Planned artifacts

- `configs/round47_receding_horizon_rollout.json`;
- `experiments/47_receding_horizon_rollout_harness.py`;
- `data/round-47-receding-horizon-rollout.json`;
- `docs/rounds/47_receding_horizon_rollout.md`.

# Round 28 Context-Conditioned Mechanism Identification Plan

Date preregistered: 2026-08-09  
Status: **preregistered before dataset generation, model implementation, or
Round 28 result inspection**

## Scientific Question

After observing a short diagnostic interaction, can a structured model use
state, velocity, contact, force, impulse, penetration, and command-response
history to forecast object state under a new eight-command sequence across
held-out friction, compliance, geometry, latency, and actuator-gain regimes?

Only the five mechanisms accepted by Round 27 are in scope. Mass and damping
are explicitly excluded until separate substrate audits pass.

## Simulator and Information Boundary

Use the exact process-isolated Round 27 bridge, fixed at 240 Hz with gravity,
plane support, persistent velocity, and structured contact telemetry. Every
training and scoring target must be returned by that external process.

Each episode has two segments:

1. **diagnostic context:** settle, approach, contact pulse, and short coast;
2. **forecast:** eight declared 0.1-second velocity commands containing
   re-contact, lateral motion, release, and coast.

At forecast start the context-conditioned model receives:

- robot/object positions and object linear/angular velocity;
- past diagnostic commands and realized robot displacement;
- contact occurrence/onset/duration;
- peak force, integrated impulse, penetration, and kinetic energy; and
- the eight future commands.

It must not receive true friction, stiffness, object size, latency, gain, future
force/contact, or future state. Future telemetry and state are targets only.

## Source and Held-Out Regimes

Source episodes span interior values:

- friction: `0.30`, `0.55`, `0.80`;
- contact stiffness: `4,000`, `10,000`, `20,000 N/m`;
- object side: `0.07`, `0.08`, `0.09 m`;
- latency: `0`, `6`, `12` physics substeps; and
- actuator gain: `0.85`, `1.00`, `1.15`.

Parameters are combined deterministically across episodes rather than varied
one at a time. Object mass remains `0.22 kg`, linear damping `0.04`, contact
damping `50 N s/m`, restitution zero, and pusher radius `0.035 m`.

Three hundred source episodes are isolated by identifier into:

- 180 model-fit episodes;
- 40 ridge/model-selection episodes;
- 40 uncertainty-reference episodes; and
- 40 conformal-calibration episodes.

Held-out tests contain 30 episodes per regime:

- low/high friction: `0.10`, `1.10`;
- soft/stiff compliance: `1,500`, `40,000 N/m`;
- small/large geometry: `0.06`, `0.11 m`;
- latency: `18` substeps;
- low/high gain: `0.70`, `1.25`; and
- two composites combining low-friction/soft/small/high-latency/low-gain and
  high-friction/stiff/large/high-latency/high-gain.

No held-out regime, descriptor, target, or statistic may enter fitting,
selection, normalization, risk reference, or calibration.

## Prediction Target

Predict the final structured object state after eight forecast commands:

\[
y_{t+8}=(x,y,v_x,v_y).
\]

Report position RMSE in metres and velocity RMSE in metres per second. Also
report contact occurrence and integrated future impulse as diagnostic targets;
they are not included in the primary state loss in this round.

## Models and Comparators

Use matched deterministic standardized residual-ridge models with the same fit
episodes, target, candidate regularization values, selection code, and output
dimension:

1. **context-conditioned:** diagnostic telemetry plus forecast initial state and
   commands;
2. **context-ablated:** forecast initial state and commands only;
3. **privileged oracle:** true mechanism descriptors plus forecast initial state
   and commands, explicitly excluded from deployable inference; and
4. **persistence:** holds initial object position and velocity.

Ridge candidates are `[1e-6, 1e-4, 1e-2, 1, 100]`, selected on source-only
selection position RMSE, then velocity RMSE.

## Uncertainty

Compare:

- standardized-design leverage; and
- the frozen Round 25 local-16 residual method applied to Round 28 context
  features and source uncertainty-reference episodes.

Both receive separate source-only finite-sample split-conformal multipliers at
nominal 90% marginal coordinate coverage. Neither is reselected or recalibrated
under held-out regimes.

Report marginal position/velocity coverage, complete-state coverage, Spearman
scale/error association, worst-error-quintile AUROC, and retained-lowest-50%
state RMSE.

## Frozen Acceptance Gates

Round 28 passes only if all gates pass:

1. exact Round 27 simulator identity and accepted mechanism list; all 630
   episodes are finite, deterministic, externally targeted, episode-disjoint,
   and schema-valid;
2. context inference accepts only past diagnostic telemetry, forecast initial
   state, and future commands, with zero descriptor/future telemetry reads;
3. combined held-out context position RMSE is at least 15% below context
   ablation and below persistence;
4. combined held-out context velocity RMSE is at least 10% below context
   ablation and below persistence;
5. context improves position RMSE over ablation in at least 8 of 11 individual
   held-out regimes and both composites;
6. context closes at least 40% of the combined position-RMSE gap between
   ablation and the privileged oracle comparator;
7. source calibration marginal coverage is 89%-100% for both uncertainty
   methods, with all shifted coverage reported without requiring nominal shift
   validity;
8. on combined held-out state error, local-16 has Spearman at least 0.20 and
   worst-quintile AUROC at least 0.65 and exceeds leverage on at least one of
   those two ranking metrics without being worse by more than 0.05 on the other;
9. future state/force/contact injection, true descriptor injection, held-out
   fitting/reference/calibration, split overlap, missing context, missing future
   commands, transposed horizon, non-finite telemetry, invalid contact values,
   malformed simulator response, and incompatible checkpoint are refused;
10. dataset, selected models, metrics, uncertainty, refusals, and artifacts
    reproduce byte-identically in a separate process while Round 27 evidence
    remains byte-identical.

## Claim Boundary

Passing supports compact structured context adaptation across five controlled
PyBullet mechanism families. It does not establish general system
identification, causal discovery, mass/damping reasoning, force prediction,
arbitrary contact geometry, real-world accuracy, sim-to-real, robot control, or
safety qualification.

## Planned Artifacts

- `src/context_mechanism_model.py`;
- `configs/round28_context_mechanism_identification.json`;
- `experiments/28_context_mechanism_harness.py`;
- `checkpoints/round-28-context-mechanism-v0_1.json`;
- `data/round-28-context-mechanism-identification.json`; and
- `docs/rounds/28_context_mechanism_identification.md`.

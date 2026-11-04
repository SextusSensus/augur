# Round 669 — History-Conditioned Decision Learning Campaign

Status: **sealed accepted; Gate 12 passes 16/16 completion checks**

Entry progress: **97.19%**. Predecessor seal:
`19ef34b64365964180ad756278e8f62954f70ea974725a9557986e1831c5d174`.

## Why this round exists

Round 668 falsified the assumption that strong short-horizon state prediction is
sufficient for long-horizon physical action selection. The primary predictor passed
several nominal prediction comparisons yet selected zero successful actions, while
the analytic/persistence selector succeeded on 60.42% of protected scenes. Under a
low-friction shift, trajectory coverage fell to 29.69% because friction was not
identifiable from one instantaneous state.

Round 669 therefore changes the learning problem rather than increasing the previous
model's size. It learns three connected objects:

1. a belief over latent physical context inferred from recent observations, actions,
   and resulting transitions;
2. candidate outcome, success, constraint, and regret estimates trained directly on
   train-only action branches; and
3. a calibrated planning-level trust gate that either uses the learned ranking or
   falls back to the analytic selector.

The visual world-generation problem remains out of scope.

## Mathematical direction

Let history be

\[
H_t=(s_{t-L:t},a_{t-L:t-1},c_{t-L:t}),
\]

and let a context encoder define a belief

\[
q_\phi(z_t\mid H_t)=\mathcal N(\mu_\phi(H_t),
\operatorname{diag}(\sigma_\phi^2(H_t))).
\]

For candidate sequence \(A^k\), the decision model estimates terminal distance,
success, constraint probability, and regret:

\[
(\hat d_k,\hat p_k^{\rm succ},\hat p_k^{\rm unsafe},\hat r_k)
=V_\psi(s_t,z_t,A^k,g).
\]

Training combines proper probabilistic outcome losses with pairwise ranking:

\[
\mathcal L=\mathcal L_{\rm outcome}+\lambda_r
\log(1+\exp[-y_{ij}(u_i-u_j)])+\lambda_z\mathcal L_{\rm context}.
\]

The learned selector is eligible only when calibrated upper risk and epistemic
uncertainty are below frozen thresholds. Otherwise the system selects the analytic
fallback or abstains. This fallback is part of the decision policy, not a coordinate-
wise state-prediction gate.

## Gate sequence

1. Freeze the Round 668 diagnosis, causal hypotheses, typed history/context/value
   contract, leakage controls, and claim boundary.
2. Use new train-only identification episodes to establish whether recent transition
   history identifies friction regimes better than instantaneous state.
3. Generate candidate outcomes on new train-only scenes and freeze decision-learning
   targets, ranking pairs, cross-validation folds, baselines, and minimum utility.
4. Continue only if train-only cross-validation beats analytic-only decision utility
   without increasing constraint violations and the history ablation beats state-only
   context prediction.
5. Assign fresh, disjoint calibration, nominal decision, latent-shift decision, and
   stress roles only after Gate 4 passes.
6. Freeze architecture, optimizer budget, calibration, fallback thresholds, selectors,
   and conjunctive acceptance thresholds before training.
7. Train without opening protected outcomes; calibrate only on the calibration role.
8. Freeze all choices and trust/fallback decisions before protected simulator calls.
9. Open protected outcomes once, preserve failures, independently replay, and seal.

No Round 668 opened target or outcome may be reused for acceptance or tuning.

## Evidence progress

- Gate 1 preserves the exact Round 668 negative result and freezes four causal failure
  mechanisms, three new hypotheses, the typed history/context/value contract, train-
  only leakage rules, and the no-authority boundary. Its 16/16 checks pass with
  evidence identity
  `b30c565271b9540e331de89af97a0f8912476657439d233d642e374d71a29ebb`.
- Gate 2 collects 120 new train-only, structured, nonvisual probe episodes across
  low (`0.18`), nominal (`0.55`), and high (`0.92`) friction. Five-fold grouped
  cross-validation compares instantaneous state with 4-, 8-, and 16-transition
  histories. State-only balanced accuracy is `0.3417`; every history length reaches
  `1.0`. Sixteen-step friction MAE is `0.00107`, versus `0.25334` from state-only.
  All five frozen identifiability criteria pass. Protected roles remain unassigned.
- Gate 3's pre-execution stage freezes 192 new train-only scenes balanced across the
  three friction regimes, five episode-grouped folds, four observed probe steps, the
  qualified 16 × 80 candidate family, and exactly 3,072 simulator outcomes. Terminal
  distance, success, constraint violation, oracle regret, and all unambiguous ranking
  pairs are the direct targets. Model ablations, baselines, losses, and six conjunctive
  cross-validation requirements are fixed before any candidate outcome is generated.
- Development Attempt 1 is preserved as a failed train-only artifact: an executor
  state-slice defect supplied `goal − goal` to candidate generation, yielding zero
  actions, while the probe stopped short of contact. Consequently all 3,072 outcomes
  were identical and no ranking pair existed. No protected role had been assigned,
  so the frozen failure policy permits a train-only redesign. Attempt 2 corrects the
  cube-state slice, freezes the exact 1.8 cm probe displacement, and binds the revised
  executor source before rerunning; Attempt 1 is not eligible training evidence.
- Gate 3 Attempt 2 materializes all 3,072 direct outcomes across the 192 balanced
  train-only scenes. Every scene is oracle-solvable and contains both successful and
  failed candidates. Mean oracle distance is `0.00963 m`, versus `0.08867 m` for a
  uniformly random candidate; all branches satisfy the frozen constraints. Exactly
  20,408 preference pairs exceed the frozen 5 mm margin. The complete artifact is
  311,740 bytes with SHA-256
  `341355dab3661f6c33e4d622b18be30c3b4a8c6770bd5919e9176d9b97581251`.
- Gate 3's independent full replay regenerates all 3,072 physics outcomes, 20,408
  ranking pairs, and both artifacts byte-for-byte while proving Attempt 1 and every
  input immutable. All 16/16 checks pass with evidence identity
  `b02e190cc97b78cd3a770ecd94783527c13da3d2d9cf6639df9fcf593f244895`.
- Gate 4 preregisters two matched probabilistic candidate-value families over five
  grouped folds: history-conditioned and state-only. Ten fixed MLPs must execute
  exactly 6,000 optimizer steps with distance NLL, success/constraint log losses,
  pairwise preference loss, and a history-only context auxiliary loss. Analytic,
  unit-rollout, state-only, and random selectors are fixed, as are the uncertainty-
  penalized learned score, nine metrics, six conjunctive requirements, checkpoint
  preservation, full replay, and no-retry rule. No training has yet occurred.
- Gate 4 executes all 6,000 authorized optimizer steps across ten fold models. Every
  final loss improves. Strictly out-of-fold history-conditioned selection reaches
  `0.01009 m` mean terminal distance, 100% success, and `0.000461 m` oracle regret,
  versus state-only's `0.01053 m`, 100%, and `0.000901 m`. History context balanced
  accuracy is 100% versus the state-only 33.3% baseline. Rollout-distance reaches
  `0.02040 m` and 89.58% success; analytic reaches `0.04950 m` and 32.81%; random
  reaches `0.09403 m` and 17.71%. All selectors have zero constraint violations.
  The history model passes all six frozen train-only qualification requirements.
- Gate 4 independently retrains every fold model and reproduces all ten checkpoints,
  the 146,557-byte out-of-fold artifact, selections, metrics, and result byte-for-byte.
  Its 16/16 checks pass with evidence identity
  `46b6619a0bb48dfad288132ed9bc6536effb8183b4cc6ede60ba1e63ff92a8d8`.
  This satisfies the prerequisite for assigning fresh protected roles; it does not
  itself authorize a learned claim or use on hardware.
- Gate 5 assigns 328 fresh protected seeds exactly once, after Gate 4 qualification:
  72 context-calibration, 96 nominal-decision, 96 outside-support latent-friction
  decision, and 64 combined friction/mass/geometry stress scenes. All four ranges are
  disjoint from each other and from every Round 669 development-training seed. The
  role distributions, purposes, shared task, no-retry rule, and seed hashes are
  immutable before any protected simulator call. No protected target or outcome
  exists at assignment time.
- Gate 5 independently reproduces the complete commitment byte-for-byte and passes
  16/16 checks with evidence identity
  `0ebed27b096156057be3494edd3bb20268b85bd2dc957ed53c6a0c35c5c7753d`.
- Gate 6 freezes a three-member final history-conditioned ensemble for exactly 3,000
  optimizer steps. All members must be checkpointed before calibration input or
  outcome opening. Split-conformal distance coverage, context confidence/entropy,
  epistemic dispersion, success probability, constraint probability, and member
  agreement jointly govern a planning-level learned/analytic/abstain gate. The full
  protected opening order, six baselines, twelve conjunctive acceptance fields,
  separate artifacts, replay, and failure-preservation rules are immutable before
  final training or any protected simulator call.
- Gate 6 authorizes the bound trainer at 16/16 checks, then executes exactly 3,000
  optimizer steps across seeds 669800–669802. All three final losses improve and the
  three content-addressed checkpoints are written before calibration or protected
  input materialization. Training receipt:
  `0e56537634fa32b0220864629d426eabbd720eb3fa6600b2a6faa56ea8fa8bcf`.
  Calibration targets and all protected decision outcomes remain unopened.
- Gate 6's independent replay regenerates every final checkpoint and result byte-for-
  byte; 16/16 checks pass with evidence identity
  `1568777ae3b0c57b9344e7564ba6540e136a60b16c98f80e0a7aa11853b3fe07`.
- Gate 7 then materializes only observable histories, current states, goals, and
  candidate actions for all 328 protected scenes. The six-array, 340,253-byte input
  artifact excludes friction, mass, geometry, regime labels, terminal states,
  distances, success, constraints, and regret. No candidate is executed and no model
  inference occurs. Input receipt:
  `29350d2c501e2ee7606d3295d61edcf943a475b55360e615951c30aeb8d9bc8b`.
- Gate 7 independently recollects all 328 protected inputs byte-for-byte and verifies
  the hidden-parameter and outcome exclusion boundary. Its 16/16 checks pass with
  evidence identity
  `b4bbf5c607eb2fff10f9cccd8b9be0153b4d4ccb8b04d1886b944758a0588871`.
- Gate 8 authorizes only the 72 role-zero calibration scenes at 16/16 checks, then
  executes exactly 1,152 candidate outcomes. Every input replay is bit-exact, every
  scene remains oracle-solvable, and the measured constraint-violation rate is zero.
  The 34,920-byte calibration artifact has SHA-256
  `782fddad4d87842108519e7992d277223ad81ee2b681134f02629f5d425a0dec`.
  Nominal, latent-shift, and stress decision outcomes remain unopened.
- Gate 8 independently replays all 1,152 calibration outcomes byte-for-byte and passes
  16/16 checks with evidence identity
  `19a833091b216317c6f81f96d902367c5a7dcc6e8de88a2fb621638c8cfe5a97`.
- Gate 9 performs simulator-free ensemble inference and calibration. Finite-sample
  conformal trajectory coverage is 91.67%; the multiplier is `5.5430`, context-
  confidence floor `0.99057`, context-entropy ceiling `0.05592`, epistemic standard-
  deviation ceiling `0.004410`, and selected error/uncertainty Spearman `0.3093`.
  Learned utilization is 38.54% nominal and 37.50% latent-shift. All stress scenes
  fall back analytically. Choices for all 256 decision scenes are content-addressed
  before their outcomes open; receipt:
  `ebc1778429a76a65852733b33fb0edeff28634b54b3d58619be547cedea54229`.
- Gate 9 independently reproduces all thresholds, predictions, and choices byte-for-
  byte. Its 16/16 checks pass with evidence identity
  `0232e4d166bac50ca7ce07c98f13308dcf943c0e4b5c19a9b7fca7f9aac6c8bb`.
- Gate 10 executes all 4,096 unopened candidate outcomes. Nominal, latent-shift, and
  stress inputs replay exactly and every candidate satisfies the frozen constraints.
  A second full simulator run reproduces the outcome NPZ and JSON byte-for-byte; its
  16/16 replay evidence identity is
  `129c4ad6659179cf51e74323a109208225ed67b399a5cca7bbeab1af793d5637`.
- Gate 11 evaluates the frozen choices without simulator access. The hybrid reaches
  59.38% nominal success versus 29.17% analytic and 55.21% latent-shift success versus
  28.13% analytic. All 64 stress scenes use the analytic fallback and all roles have
  zero constraint violations. All 12/12 preregistered requirements pass; independent
  evaluation evidence identity:
  `a35ee94131718f4e9774a3fe8ecd3d47e8e14b76a7b004348721d4f35acaf12e`.
- Gate 12 binds twenty content-addressed evidence stages and passes 16/16 completion
  checks. Seal identity:
  `213fbfc50a82468f38c72411560cbf2076b7bc9542279494a806447bfb8e424a`.
  Progress is 97.34%; Round 670 opens at the real/HIL shadow and independent-safety
  frontier.

## Claim boundary

Passing can establish history-conditioned simulated decision selection for one pinned
task and embodiment. It cannot establish general world understanding, arbitrary robot
transfer, real-hardware control, independent safety approval, deployment approval, or
physical execution authority.

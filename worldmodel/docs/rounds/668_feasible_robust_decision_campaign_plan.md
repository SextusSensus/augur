# Round 668 — Feasible Robust Decision Campaign

Status: **sealed valid negative; Gates 1–16 complete**

Entry progress: **97.04%**. Predecessor seal:
`cb199cf25ceeaf6b856848fce8087694aeba7c887901c335103cee07b915528c`.

## Why this campaign exists

Round 667 proved that the system can train physical transition models, predict
alternative futures, fix action choices before outcomes exist, and evaluate those
choices through an independent simulator oracle. It did not prove decision quality.
All five selectors had zero success at the frozen threshold and random choice achieved
the lowest mean final distance. A benchmark with no successful selected outcomes
cannot distinguish planning intelligence reliably.

Round 668 treats benchmark validity as an experimental prerequisite rather than a
post-outcome interpretation. It does not tune Round 667 or reuse any opened target.

## Scientific direction

The primary model remains nonvisual: typed state, action, contact, goal, and time enter
a causal physical transition model. The new architecture uses a bounded coordinate-
wise residual gate rather than a single scalar gate. At least three independently
initialized heteroscedastic members separate aleatoric from epistemic uncertainty;
trajectory-level split conformal calibration supplies finite-sample coverage evidence.

Training-role domain randomization will expose the model to wider physical parameters.
The protected stress role will remain a distinct, precommitted distribution so that
training augmentation cannot silently become the test set.

## Gate sequence

1. Freeze the hypothesis, nonvisual contract, claim boundary, and train-only benchmark
   feasibility requirements.
2. Build candidate-sequence generation and simulator-oracle feasibility analysis using
   only new training-role scenes. Evaluate 20-, 40-, and 80-step horizons.
3. Continue only if at least half the scenes are oracle-solvable, at least 75% contain
   both successful and failed candidates, median best/worst distance spread is at
   least 8 cm, and median oracle/random regret is at least 3 cm.
4. Only after Gate 3 passes, assign 576 new seeds to disjoint train, calibration,
   prediction-held-out, decision-held-out, and stress roles.
5. Freeze data materialization, architecture, budgets, baselines, calibration,
   selectors, constraints, and all conjunctive acceptance thresholds.
6. Train and calibrate without opening prediction, stress, or decision outcomes.
7. Freeze model selections before executing the decision oracle.
8. Open each protected branch once, preserve failures, and seal the campaign.

If train-only feasibility fails, we may redesign candidate generation or horizon using
training-only scenes. Protected roles must not yet exist. Once protected targets are
assigned or opened, no same-campaign retry, threshold change, candidate change, or
model selection is allowed.

## Evidence progress

- Gate 1 freezes the Round 667 negative predecessor, three new hypotheses, the
  nonvisual probabilistic input/output contract, vector-gated ensemble direction,
  five future disjoint roles, claim boundary, and quantitative feasibility rules.
- Gate 2 executes 1,024 simulator trajectories over 64 development-training-only
  scenes and 16 candidates, recording the same trajectories at 20, 40, and 80 steps.
  Twenty steps has zero solvable scenes. Forty steps reaches 35.94% solvable and mixed
  scenes, below the frozen requirements. Eighty steps qualifies with 100% oracle-
  solvable scenes, 100% scenes containing both success and failure, `0.117515 m`
  median best/worst spread, `0.064267 m` median oracle/random regret, and `0.015089 m`
  median oracle distance. No protected seed or target exists yet.
- Gate 2's complete replay regenerates all arrays and the result receipt byte-for-byte;
  16/16 evidence checks pass. Only the 80-step horizon is qualified for the campaign.
- Gate 3 assigns a fresh, nonoverlapping namespace of 576 seeds exactly once: 256
  train, 64 calibration, 96 prediction-held-out, 96 decision-held-out, and 64 stress.
  All development seeds 668000–668063 are excluded. The five role ranges and hashes
  are immutable before the first campaign simulator call; 16/16 checks pass. No
  campaign data, protected target, training result, or authority exists yet.
- Gate 4 collects 576 structured nonvisual episodes with 80 actions each: 46,080
  transitions total. The training role randomizes lateral friction over `[0.35,0.90]`;
  protected nominal data retains `0.60`, and the separately frozen stress role uses
  `[0.10,0.25]` with wider goals. Every episode contains contact and moves the cube
  beyond 3 cm. The content-addressed archive is 3,266,957 bytes. Protected raw
  trajectories exist, but calibration, prediction, decision, and stress targets
  remain unopened.
- Gate 4's independent full recollection reproduces the 3,266,957-byte archive and
  manifest byte-for-byte. The compatibility check also verifies that the extended
  collector still accepts Round 667's exact sealed dataset. All 16/16 Gate 4 checks
  pass with evidence identity
  `cdc204378acd85223ef830baf5e29a81907d4cd018c2ec7e550345542f37d364`.
- Gate 5 exposes 20,480 one-step training transitions and creates input-only windows
  for 64 calibration, 96 prediction-held-out, and 64 stress episodes at horizons
  1/5/10/20. Their targets are represented by three fixed SHA-256 commitments. It
  also creates 96 decision states with the qualified 16 candidates × 80 steps and
  commits that complete input tensor. Decision outcomes do not exist; no protected
  target is opened.
- Gate 5 rematerializes all five artifacts and its manifest byte-for-byte; 16/16
  checks pass. Gate 6 then identifies the six-parameter analytical backbone from all
  20,480 training transitions only. Its action gains are approximately
  `[0.7182, 0.7139, 0.7160]`, velocity retentions are
  `[0.9547, 0.2633, 0.0101]`, and train contact accuracy is `0.9663`. No protected
  role artifact is read.
- Gate 6 independently reproduces the complete analytical prior byte-for-byte and
  rejects a mutated train-artifact lineage. All 16/16 checks pass with evidence
  identity `fb4174e0aae1655b18499bcdedd52c310c37e043336683553833414b186b90c5`.
- Gate 7 freezes five equally ensembled learned families: vector-gated, scalar-gated,
  ungated hybrid, learned-only, and state-only. Every family has three independently
  seeded members and identical probabilistic mean/log-variance/contact heads. The
  primary model alone adds nine coordinate gate logits. Exactly 15,000 runtime
  optimizer updates, Gaussian trajectory NLL at horizons 1/5/10/20, split-conformal
  calibration, risk-coverage abstention, seven outcome-blind selectors, and all
  conjunctive prediction/stress/decision thresholds are fixed before training.
- Gate 7 reproduces the complete preregistration byte-for-byte and rejects a one-step
  optimizer-budget mutation. All 16/16 checks pass with evidence identity
  `7ac84b515c6d69792c1e5e7cee8349a5908efb4c22f988521c8e531f20308394`.
- Gate 8 binds the executable trainer and proves the unconditional optimizer order,
  15-member loop, heteroscedastic NLL, vector/scalar gate separation, horizon input,
  runtime counters, checkpoint-before-calibration boundary, and calibration-only
  opening. Its 16/16 checks authorize exactly 15,000 updates.
- Gate 9 executes all 15,000 updates. Every member's final minibatch loss improves.
  Vector-gate member means remain nontrivial at approximately `0.34–0.39`. All 15
  final checkpoints exist before the 64 calibration targets open. Split-conformal
  calibration produces multiplier `3.888149`, abstention-radius threshold `4.485781`,
  and empirical episode coverage `0.921875`. Prediction, stress, selections, and
  decision outcomes remain closed.
- Gate 9 retrains all 15 members and recomputes calibration from scratch. Every
  checkpoint, metric, calibration value, and result byte is identical; all 16/16
  checks pass with evidence identity
  `c722ac412e0de4357884c963dbc1229f087994371fcb9fa6c1b00c7f729de925`.
- Gates 10–11 bind an outcome-free selector and freeze 672 choices across 96 scenes
  and seven selectors before any decision outcome exists. Full reselection is exact.
- Gate 12 binds the one-time protected evaluator. Its first invocation stops before
  dataset loading on an indirect-lineage field assumption; the source is corrected,
  rehashed, and reauthorized while targets remain closed.
- Gate 13 opens prediction-held-out and stress once. The vector model passes 10/17
  criteria. Nominal one-step RMSE is `0.187170`, beating analytic (`0.315649`) and
  learned-only (`0.270387`), with 88.54% trajectory coverage and 90.63% retention.
  It loses to scalar-gated (`0.173871`) and ungated (`0.171743`), loses the protected
  low-friction stress comparison to analytic, achieves only 29.69% stress coverage,
  and fails error-separation and selective-risk ordering. The prediction branch is a
  preserved negative result. Decision outcomes remain absent.
- Gate 14 authorizes exactly 1,536 simulator outcomes only after the seven selectors'
  672 choices are fixed. Gate 15 executes all 16 candidates from the same restored
  physical state in each of 96 scenes. The decision branch passes 1/6 criteria. The
  vector selector has zero success and `0.136641 m` mean distance; analytic and
  persistence achieve 60.42% success and `0.035737 m`. Learned-only reaches 8.33%,
  and random reaches 18.75%. All selectors remain constraint-compliant. This exposes
  severe long-horizon ranking misalignment despite strong nominal short-horizon
  prediction.
- Gate 15's independent replay reproduces all 1,536 outcomes byte-for-byte and passes
  16/16 checks. Gate 16 binds all fifteen preceding evidence records, the 10/17
  prediction result, the 1/6 decision result, and the no-authority boundary into one
  completion seal. This is a completed negative experiment, not model acceptance.

## Claim boundary

Passing would establish learned simulated physical prediction and decision selection
only for the pinned task and embodiment. It would not establish general environmental
understanding, cross-robot transfer, real-hardware control, independent safety,
deployment approval, or physical execution authority.

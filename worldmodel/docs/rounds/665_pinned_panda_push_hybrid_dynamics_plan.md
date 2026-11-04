# Round 665 — Pinned Panda Push Hybrid Dynamics

Status: **stopped at Gate 7; training protocol invalid**

Entry score: **96.59%**. Round 664 stopped before splitting or training because its
published replay buffer could not be connected to authoritative state/action
semantics. This round remedies the provenance failure by defining the simulator,
robot assets, observation equations, action transform, frames, units, controller,
and timing before collecting a single trajectory.

## Scientific question

Can a typed hybrid model

\[
\hat s_{t+h}=F_{\mathrm{analytic}}(s_t,a_t)+R_\phi(s_t,a_t,F_{\mathrm{analytic}},e)
\]

beat its analytic prior, persistence, a learned-only model, a state-only ablation,
and action permutation on untouched contact-rich Panda push episodes?

The analytic prior integrates the commanded end-effector displacement and measured
cube velocity while preserving constant goal state. The learned residual must explain
controller tracking error, contact onset, frictional cube motion, and coupled effects.

## Gate sequence

1. Pin simulator runtime, robot/assets, semantics, units, frames, and timing.
2. Deterministically collect and content-address structured nonvisual trajectories.
3. Commit episode-disjoint train/calibration/held-out/stress roles before targets.
4. Materialize typed multi-horizon transitions without opening protected targets.
5. Identify the analytic prior using training data only.
6. Freeze architecture, budgets, baselines, metrics, and acceptance criteria.
7. Train and calibrate analytic-residual, learned-only, and ablation models.
8. Open held-out/stress once and report every criterion and negative result.
9. Package an honest proposal-only provider.
10. Reproduce installation, inference, scientific checks, and full regression.

## Claim boundary

This is a deterministic virtual Panda benchmark with structured simulator state. It
uses no pixels or video and is not real-hardware, raw-perception, independent-safety,
deployment, or physical-execution evidence. A positive result can validate the hybrid
factorization and training infrastructure, not general robotics intelligence.

## Executed progress

- Gate 1: 16/16 checks. The revised contract explicitly includes safe-pose IK
  initialization, motor-force limits, collision-isolated reset settling, and a
  0.006 m per-axis command limit. Evidence:
  `e27ee2dc2392ab341f5ba22171134782dc2d4ff2cebed14b1126cf94a746fa41`.
- Gate 2: 16/16 checks. A disclosed rejected precollection candidate led to the
  reset-controller correction before any target or training access. The final
  1,542,591-byte archive contains 320 episodes and 20,480 transitions. All 320
  episodes contain contact and exceed 0.03 m cube displacement; a complete rerun is
  byte-identical. Evidence:
  `a4e49141cd43d333cf80da5e8047f27ae43beaa25d8ab259013b51711d0e3ca0`.
- Gate 3: 16/16 checks. Episode-disjoint roles are committed as 192 train, 48
  calibration, 48 held-out, and 32 input-extreme stress episodes. Stress selection
  reads only reset cube and goal conditions. No future target has been materialized.
  Evidence: `52d9f0aaa350f0b08b789cd982d7f1b175ac45c7972d401bf23561242bb0b8f7`.

Overall product progress remains 96.59% pending learned evidence.

- Gate 4: 16/16 checks. It materializes 12,288 typed training transitions and
  input-only windows for horizons 1/5/10. Calibration, held-out, and stress targets
  receive commitments but remain absent. Evidence:
  `28dd792dfc3a26bcf26efd99f00c97177ad38b6b2c073a275e06b8734b57dd58`.
- Gate 5: 16/16 checks. Six train-only analytic parameters yield continuous RMSE
  `0.00368575`, exact goal invariance, and contact-persistence accuracy `0.932129`.
  Evidence: `6af03b2b8ef554572dff1bf08307709e66f1f9baaffd966c550744d463f3ceec`.
- Gate 6: 16/16 checks. Three model architectures, 3,000 optimizer steps, the exact
  ridge comparator, calibration, rollout, uncertainty, and conjunctive acceptance
  criteria are frozen. Evidence:
  `f521293fd89bb3994711b02b0fb2aeb0f2d89129d45435f015da78b8bac42d26`.
- Gate 7 scientific result: **failed**. A single-line Python `if` suite incorrectly
  enclosed `zero_grad`, `backward`, and `step`, so each model received one update,
  not 1,000. Calibration was opened against invalid checkpoints and is contaminated.
  The invalid result's 3,000-step field is explicitly contradicted; actual total
  optimizer steps are three. Same-campaign retry, model claims, and packaging are
  forbidden. Held-out and stress targets remain unopened. The failure audit itself
  passes 16/16 integrity checks. Evidence:
  `c496a737311f9eb9d0afb99c918f2ad2772fc0a99bb36904ce4e37557c8d9b4c`.

The trainer is corrected but has not been rerun. A fresh campaign with fresh role
evidence is required. Overall product progress remains 96.59%.

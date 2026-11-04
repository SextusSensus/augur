# Round 674 — Learned physical-world capability evaluation

Status: active before evaluation implementation or protected target access  
Predecessor: Round 673 complete training campaign evidence
`fb93e0eef11f00f836ab149c969ec62cb722627a251d5c059c4f6f526d6abc0b`

## Purpose

Determine whether the trained hierarchical relational dynamics ensemble has learned
useful physical prediction and causal action-conditioned behavior. Training completion,
finite loss, and checkpoint integrity are necessary but do not establish this claim.

## Frozen boundary

- Architecture, weights, checkpoints, losses, normalization, baselines, metrics,
  thresholds, role order, and acceptance criteria remain frozen.
- Development calibration may fit uncertainty thresholds but may not select a model,
  checkpoint, metric, task, or horizon.
- Protected roles open only in the preregistered order:
  `within_domain_replay_test`, `task_transfer_test`, `embodiment_transfer_test`,
  `stress`, then `decision`.
- A protected role opens once. Failure after target opening is final; partial promotion,
  retuning, and metric omission are forbidden.
- No hardware dispatch, deployment approval, or physical execution authority is implied.

## Gates

1. **Artifact freeze.** Bind the eleven terminal results, 76 checkpoints, 38,000 metric
   rows, architecture source, functional rollout, representation, role commitments,
   and Round 672 preregistration into one evaluation custody manifest.
2. **Evaluator preflight.** On development-train inputs only, prove exact checkpoint
   restoration, deterministic teacher-forced and closed-loop rollout, no target leakage,
   action-permutation intervention, persistence/physics/ablation/specialist baselines,
   episode aggregation, and metric formulas without opening evaluation targets.
3. **Development calibration.** Open `development_calibration` once; fit separate
   body/task/horizon/mode conformal thresholds using episode-maximum standardized error.
   Do not select checkpoints or modify weights.
4. **Within-domain replay.** Open once and report every frozen prediction metric for
   each task, horizon, and mode. Each claimed horizon must beat persistence; represented
   regression may not exceed 1.05 times the Round 671 anchor; action-permutation effect
   may not regress.
5. **Fresh task and embodiment adaptation.** Commit external seeds before source access,
   open support roles in order, consume at most 8,000 frozen adaptation steps, then open
   task-transfer and embodiment-transfer targets once. Each axis must beat persistence,
   physics proposal, state-only, from-scratch, zero-shot, and simple controller.
6. **Stress.** Test uncertainty-triggered fallback and physical-constraint behavior.
   Stress RMSE may not exceed 1.05 times fallback and violation excess must remain zero.
7. **Decision.** Evaluate candidate-action ranking under the frozen risk rule. Learned
   utilization must be at least 10%, success gain over fallback at least five percentage
   points, and constraint-violation excess exactly zero.
8. **Atomic verdict.** Promote only if all primary requirements pass conjunctively.
   Separate within-domain, task-transfer, embodiment-transfer, joint-transfer, and
   decision claims; never infer general environment understanding, vision, hardware
   safety, or deployment readiness.

## Required outputs

- Content-addressed calibration thresholds and episode-score commitments.
- Per task × body × horizon × mode prediction tables for primary members, ensemble,
  every ablation, specialist, persistence, and physics proposal.
- Action-permutation sensitivity and member action-ranking disagreement.
- Aleatoric/epistemic decomposition, NLL, ECE, conformal coverage, and fallback rates.
- Native-unit errors, normalized RMSE/MAE, path maxima, contact/validity metrics, and
  physics-constraint violations.
- Decision success, regret, utilization, fallback, violations, risk calibration, and
  choice stability.
- One atomic pass/reject certificate with explicit claim boundaries.

Product progress remains 97.34% until evidence, rather than training completion, proves
learned prediction and decision capability.

## Gate 1 result — evaluation custody freezes

The custody manifest binds the complete Round 673 campaign, all eleven terminal model
payloads and results, architecture, functional rollout, hierarchical representation,
role contract, preregistration, rollout semantics, and this evaluation plan. All model
tensors are finite; checkpoint identities, terminal results, and individual evidence
agree. No calibration or protected target is opened. Checks pass 14/14. Custody ID:
`f29925b834a9a8ee88714820a22e0b5972f0614dd01209eea18a89ffb648b104`;
evidence identity:
`0400af33728c0e0993cdb79453bbb31d6bcdf45e46b9fb57cc74a407871e1f8f`.

## Gate 2 result — inference-only evaluator preflight passes

The evaluator restores all eleven frozen models and executes 30 primary cells spanning
three tasks, five horizons, and both rollout modes, plus eleven variant cells. Exact
replay is deterministic; every metric and baseline is finite; a future-target mutation
changes targets but not predictions; action permutation changes predictions in all 30
cells; weights remain byte-identical. Before freeze, inspection corrected evaluator-only
wrapped-angle metrics to `atan2(sin(error), cos(error))`; an independent synthetic
branch-cut witness measures `0.0199998` rather than approximately `2π`.

Primary checks pass 9/9 and independent custody/formula checks pass 15/15. Evidence
identities:
`10ea9497e2891e190ca15602a5615f13cf5e09f369bbd60220968210cce340d1`
and
`479ff83e908583164b5e4fc0bfb1c749213b32c00d0bb573e7479bb5348f47d5`.
Development calibration and every protected role remain unopened; progress stays
97.34%.

## Gate 3 result — final calibration-open failure

Static calibration checks pass 16/16 and one-use authorization checks pass 16/16. The
authorized transaction then consumes the calibration open receipt before loading role
values. ALOHA and DROID calibration values open successfully. Panda commitment
verification fails because the implementation narrows the original trajectory state to
`float32` before recomputing a historical commitment defined over the original
`float64` values.

The original values reproduce commitment
`77cdc7b4953ad15961b6b8025a48f54bac2b6f01a32e0893d5c994238d817444`.
The prematurely narrowed values produce
`3c86139d9be43276c95d8f824824ca0d3f068a044f1cb8983c89473a90c32fd3`;
maximum absolute narrowing is `2.9799511e-8`. No threshold cell, calibration certificate,
raw target artifact, model update, or protected-role open is emitted. The consumed
receipt is immutable and a second call is rejected before access.

Failure verification passes 12/12; evidence identity:
`716edeec52eeb4d56fc05de17acfe91950da6b80273e0cfe42e28597c2553466`.
Under the frozen no-retry rule, Round 674 is rejected and cannot reopen, relabel, or
reuse this calibration role. The trained artifacts remain research artifacts without a
learned-capability claim. Progress remains 97.34%.

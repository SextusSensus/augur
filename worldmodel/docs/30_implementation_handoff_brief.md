# Implementation Handoff Brief

This is the short handoff for the next implementation session.

## Current Truth

- Round 01 contracts are implemented and accepted.
- Seven of seven Round 01 harness groups pass.
- Evidence exists in `data/round-01-contracts.json`.
- Round 02 grounded kinematics passes six of six harness groups.
- Evidence exists in `data/round-02-grounding.json`.
- Round 03 candidate planning passes six of six harness groups.
- Evidence exists in `data/round-03-planning.json`.
- Round 04 structured transfer passes seven of seven harness groups.
- Evidence exists in `data/round-04-transfer.json`.
- Round 05 collaboration passes seven of seven harness groups.
- Evidence exists in `data/round-05-collaboration.json`.
- The current behavior is narrow and deterministic, not learned intelligence.
- The goal is not complete.
- Round 06 audit passes, while project completion is explicitly false.
- Evidence exists in `data/round-06-completion-audit.json`.
- Round 07 dataset/replay/baseline infrastructure passes 8/8 checks.
- Evidence exists in `data/round-07-dataset.json` and
  `data/round-07-planar-v0_1/`.
- Round 08 learned one-step dynamics passes 8/8 checks and beats both frozen
  baselines overall.
- Evidence and checkpoint exist in `data/round-08-learned-dynamics.json` and
  `checkpoints/round-08-residual-v0_1.json`.
- Round 09 probabilistic rollouts and belief behavior pass 7/7 checks.
- Evidence and ensemble checkpoint exist in
  `data/round-09-probabilistic-rollout.json` and
  `checkpoints/round-09-ensemble-v0_1.json`.
- Round 10 learned-model MPC passes 6/6 checks and completes all four held-out
  episodes with zero safety violations.
- Evidence exists in `data/round-10-model-based-planning.json`.
- Rounds 11-14 add cross-embodiment transfer, configuration-driven training,
  independent reference/PyBullet runtime, and broad frozen evaluation.
- Round 15 learned temporal belief inference passes 9/9 checks. It improves
  aggregate state and action-direction error under unseen structured sensor
  corruption, while its closed-loop policy matches success at higher step cost.
- Round 16 external consequence and revisioned coordination integration passes
  6/6 checks. Its external client improves actual one-step outcome, while the
  engineered shared-state benchmark removes conflict/rework relative to stale
  private views.
- Round 17 learned collaboration ranking passes 7/7 checks. The compact model
  approaches its feature-aligned oracle on synthetic graph families and ranks
  300/300 held-out replacements correctly; this is not broad collaboration.
- Round 18 declarative tabular onboarding passes 4/4 checks. Conversion and
  training are exact for one repository-derived CSV format, with ten refusals;
  independent data and user evidence remain open at that round.
- Round 19 independently sourced structured onboarding passes 8/8 gates on a
  pinned public simulated Push-T keypoint file. Action-conditioned one-step
  prediction beats persistence and action ablation; real data, physical units,
  closed-loop success, and independent-user evidence remain open.

## Product Identity

Build a general worldmodel for physical and virtual task understanding,
prediction, planning, collaboration, and optimization.

Do not build the gauntlet. The gauntlet is only the prompting and harness style
used to keep the build honest.

## Current Coding Target

Continue Round 13 with a user-selected HIL or robot path. Round 13A already
provides the verified runtime, PyBullet adapter, latency measurement,
observability, shadow mode, independent safe stops, and rollback. The remaining
work requires real middleware, calibration, physical interlocks, emergency-stop
ownership, and conservative recorded trials.

The next platform target is a fresh-user onboarding pilot on the supported
independent-data path. Separately pursue physically calibrated real/HIL data;
do not treat Round 19's simulated evidence as hardware evidence.

Primary references:

- `37_post_audit_implementation_roadmap.md`,
- `15_metrics_and_baselines.md`,
- `18_design_risk_register.md`,
- `docs/rounds/10_model_based_planning.md`,
- `29_implementation_backlog.md`.

## Regression Rule

Run all eighteen harnesses. Passing them is necessary but insufficient for project
completion; the audit must evaluate the broader requirements.

## Accepted Sequence And Next Round

Continue in order:

1. Round 02: grounded quantities and constraints (accepted).
2. Round 03: candidate futures and plan revision (accepted).
3. Round 04: physical and virtual transfer (accepted).
4. Round 05: collaboration (accepted).
5. Round 06: completion audit (accepted; completion false).
6. Round 07: dataset, benchmark, and replay substrate (accepted).
7. Round 08: learned one-step dynamics (accepted).
8. Round 09: multi-step dynamics and calibrated belief (accepted).
9. Round 10: learned-model planning and action proposal (accepted).
10. Round 11: cross-embodiment and external transfer (accepted narrowly).
11. Round 12: configuration-driven training Stage A (accepted narrowly).
12. Round 13A: external virtual runtime and PyBullet evidence (accepted).
13. Round 13B: HIL or robot deployment evidence (next; requires a physical path).

Do not mark the goal complete until the post-audit rounds provide direct
evidence for every requirement.

# Round 675 — Fresh nonvisual source freeze

Status: source policy frozen; trajectory values remain unopened

## Selection

Round 675 selects the official ManiSkill `v3.0.1` release at Git commit
`a4a4f9272ad64b1564035874b605ceb687b63ed8`. The source is suitable because its raw
demonstration contract exposes episode-grouped environment states, actions, termination
flags, reset parameters, and metadata. Images are neither required nor permitted in this
round.

The release downloader itself targets the dataset repository's mutable `main` branch.
Round 675 therefore does not invoke that URL. It additionally pins the official dataset
repository at immutable commit `d674485bbffdd533914e52d272fdda34c0515608` and resolves
each archive through that commit. This prevents upstream changes from silently changing
the candidate after role policy freeze.

The three frozen tasks cover distinct physical reasoning regimes:

- `PickCube-v1`: grasp, lift, and goal-conditioned object transport;
- `PushCube-v1`: sustained planar contact and action-conditioned displacement;
- `PegInsertionSide-v1`: pose alignment and tight-clearance contact-rich insertion.

This is a source-selection decision, not a capability claim. ManiSkill is synthetic
physics evidence and cannot substitute for authentic hardware evidence.

## Pre-value role contract

For each task, exactly 40 eligible native episode identifiers are ranked using SHA-256
over a frozen salt, task identifier, and native episode identifier. Ranks are assigned
without rewards, success/failure flags, state values, action values, trajectory length,
or model outputs:

| Rank | Role | Episodes per task |
|---:|---|---:|
| 0–19 | development train | 20 |
| 20–24 | development calibration | 5 |
| 25–29 | within-domain test | 5 |
| 30–34 | stress test | 5 |
| 35–39 | decision test | 5 |

All remaining eligible episodes are quarantined. If any task contains fewer than 40
eligible episodes, the entire candidate is rejected rather than changing quotas after
inspection.

Eligibility may inspect schema, dtype, shape, finiteness, and episode identity only.
It requires at least two transitions and `T+1` environment states for `T` actions.
Outcome fields are forbidden during assignment. Pixel observations are forbidden from
all model inputs.

## Dtype and custody correction

Each downloaded artifact and every native source array is committed in its original
dtype. Only after the native commitment is reproduced may a separate working copy be
cast for tensor computation. This directly removes the Round 674 failure mode in which
float64 values were narrowed before historical commitment verification.

Calibration and all test values remain closed through fresh model training. Round 673
weights are prohibited as initialization and may appear only as explicitly labelled
diagnostic baselines. Calibration is one-use and the evaluation has zero retry.

## Official primary sources

- ManiSkill `v3.0.1`: https://github.com/haosulab/ManiSkill/tree/v3.0.1
- demonstration schema: https://maniskill.readthedocs.io/en/latest/user_guide/datasets/demos.html
- raw trajectory replay semantics: https://maniskill.readthedocs.io/en/latest/user_guide/datasets/replay.html
- raw downloader contract: https://maniskill.readthedocs.io/en/latest/api/mani_skill/utils/download_demo/index.html
- official task inventory: https://maniskill.readthedocs.io/en/latest/tasks/table_top_gripper/index.html
- immutable dataset revision: https://huggingface.co/datasets/haosulab/ManiSkill_Demonstrations/tree/d674485bbffdd533914e52d272fdda34c0515608

The machine-readable authority is
`specs/round675_fresh_source_selection.json`. Progress remains 97.34% until fresh learned
capability passes the protected evaluation sequence.

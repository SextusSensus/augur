# Round 19 Independent Structured Robotics Data

Date: 2026-08-09

## Decision

Round result: **8/8 PASS**  
Accepted boundary: **one pinned external simulated structured dataset supports
reasoning-only action-conditioned one-step environment prediction**  
Real-robot evidence: **not tested**  
Independent user pilot: **not tested**  
Project completion: **false**

## Source And Reproducibility

The source is the public Apache-2.0 `lerobot/pusht_keypoints` dataset pinned to
revision `ace8c161a68bc025c21a5f29f85b86a9a2c5e64b`. The adapter downloads only
`data/chunk-000/file-000.parquet`; its 1,979,773 bytes match the publisher's
LFS SHA-256 `8b4d978eeeb99254ddead01e79ee70d95a0416e27438ca9438c89a1682598ae0`.
The file contains structured state and no image/video column.

The resulting 206 episodes and 25,650 frames form 25,444 temporally continuous
transitions at 10 Hz. Episode-level splitting produces 144/31/31 train,
validation, and test episodes with 17,502/3,865/4,077 transitions. No episode
crosses a split.

Two complete conversions and fits produced identical evidence and checkpoint
bytes. The evidence SHA-256 is
`70939b90c79fe08d5bbab22375030c1bf940b213624fd620c402c56b94391076`;
the checkpoint SHA-256 is
`38421d1e1876ae3eeee95906c5436cbf63ad6a36ddc1d4fc46d7aefc7d58235d`.

## Representation And Model

Each transition preserves the two-dimensional agent state, sixteen-dimensional
environment state, and two-dimensional action. The environment vector is
treated as eight ordered 2-D keypoints. Because the source metadata does not
declare SI units or richer component semantics, values remain in native
coordinates. We do not call them metres, rigid-body pose, force, or contact.

A standardized residual ridge model predicts the next environment keypoints.
Its inputs include current environment keypoints, agent position, relative
agent-to-keypoint geometry, and, for the action-conditioned variant, the action
and action-agent displacement. Ridge selection uses only train and validation
episodes. Persistence and a matched action-ablated ridge model are the frozen
comparators.

## Held-Out Results

| Test metric (native coordinate units) | Persistence | Action-ablated | Action-conditioned |
| --- | ---: | ---: | ---: |
| all-transition RMSE | 2.496916 | 2.212108 | **2.126293** |
| dynamic-transition RMSE | 3.738160 | 3.099005 | **2.887810** |

The test set contains 1,819 dynamic transitions, defined before execution as a
next-environment displacement norm greater than `1e-6`. On all transitions,
action conditioning reduces RMSE 14.84% relative to persistence and 3.88%
relative to the action-ablated learner. On dynamic transitions, the reductions
are 22.75% and 6.81%, respectively. This is evidence that the commanded action
contains useful predictive information beyond current state in this dataset;
it is not, by itself, proof of causality.

## Refusal Evidence

All seven preregistered invalid inputs fail before fitting: wrong source
checksum, missing license, malformed environment vector, non-finite action,
discontinuous frame index, discontinuous timestamp, and episode split leakage.

## Critic And Claim Boundary

This round closes the absence of independently sourced data only for one
structured simulated format and one one-step prediction task. It does not prove
automatic semantic discovery: the official metadata itself is sparse, which
is why the adapter retains native coordinates and narrow labels. It also does
not show long-horizon rollout, closed-loop Push-T success, intervention-based
causality, cross-embodiment transfer, real-world calibration, real-robot
performance, force/collision safety, or hardware eligibility.

The action-conditioned and action-ablated models are linear and use
feature-engineered relative geometry. Model selection is validation-based, but
the data come from one simulator distribution. The dynamic subset is an
evaluation slice, not an observable runtime contact classifier. A future round
must test longer horizons and closed-loop outcomes or add real structured
trajectories with declared physical units.

The independent-user portion of the no-code claim is still open. The
implementation team executed this adapter; a person who did not implement the
platform has not yet completed mapping, training, export, and runtime use.

## Artifacts

- `docs/rounds/19_independent_structured_data_plan.md`: frozen preregistration.
- `src/lerobot_adapter.py`: provenance, schema, continuity, and split adapter.
- `src/vector_dynamics.py`: matched deterministic vector models and metrics.
- `configs/round19_independent_structured_data.json`: pinned source and gates.
- `experiments/19_independent_structured_data_harness.py`: eight-gate Gauntlet.
- `data/round-19-independent-structured-data.json`: machine evidence.
- `checkpoints/round-19-vector-dynamics-v0_1.json`: selected learned model.

The adapter requires `pyarrow>=21` only for Parquet onboarding. The learned
model artifact and the existing reasoning runtime do not require LeRobot,
images, video, or a visual model.

## Next Direction

Run a genuine fresh-user pilot of the declarative workflow, and separately
design a real structured trajectory adapter with explicit SI units, action
semantics, and safety provenance. Do not use this simulated result to approve
hardware.

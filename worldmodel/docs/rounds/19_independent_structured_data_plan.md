# Round 19 Independent Structured Robotics Data Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation or metric inspection**

## Scientific Question

Can the reasoning-only world-model substrate ingest a pinned, independently
published robotics dataset and learn action-conditioned changes in structured
environment state without loading images or video and without inventing
undocumented physical semantics?

## Frozen External Source

- Dataset: `lerobot/pusht_keypoints`
- Publisher: LeRobot organization on Hugging Face
- Repository revision: `ace8c161a68bc025c21a5f29f85b86a9a2c5e64b`
- Data file: `data/chunk-000/file-000.parquet`
- Expected SHA-256 (published LFS object identifier):
  `8b4d978eeeb99254ddead01e79ee70d95a0416e27438ca9438c89a1682598ae0`
- Declared license: Apache-2.0
- Declared size: 206 episodes, 25,650 frames, 10 Hz

The source is public and independent of this repository. It is a simulated
Push-T dataset, not real-robot evidence. The pinned structured file contains
no image or video field.

## Semantic Boundary

The official metadata declares:

- `observation.state`: two values;
- `observation.environment_state`: sixteen values;
- `action`: two values;
- episode, frame, timestamp, reward, termination, and success fields.

The metadata names the vector components only as numbered motors and does not
declare SI units. Round 19 therefore preserves these values in source-native
coordinates and describes the 16-dimensional environment state only as eight
ordered 2-D keypoints. It does not claim metres, forces, rigid-body pose,
contact labels, or real-world calibration. Actions remain source-native 2-D
commands. No physical meaning may be inferred from column names alone.

## Frozen Split

Episodes, never individual frames, are assigned deterministically by their
integer episode identifier:

- train: first 70% of ordered episode identifiers;
- validation: next 15%;
- test: remaining 15%.

Adjacent rows form a transition only when episode identity is unchanged,
`frame_index` increments by one, and timestamp increments by 0.1 seconds within
floating-point tolerance. Terminal rows have no next-state target. No episode
may occur in more than one split.

## Model And Baselines

The target is the next 16-dimensional structured environment state. Candidate
models may use current agent state, current environment keypoints, and current
action, but model selection uses training and validation only.

Required comparisons:

1. **persistence:** next environment state equals current environment state;
2. **action-ablated learned model:** receives current state but no action;
3. **action-conditioned learned model:** receives current state and action.

The same model family, fitting procedure, hyperparameter search, and training
episodes must be used for the two learned models. Metrics are root-mean-square
error per coordinate in native units.

Results must be reported for all test transitions and for a frozen dynamic
subset where the true next environment state differs from the current state by
more than `1e-6` in Euclidean norm. This subset definition uses the outcome
only for evaluation, never as a training feature or runtime oracle.

## Acceptance Gates

Round 19 passes only if all gates pass:

1. **provenance:** revision, license, source path, file size, and SHA-256 match;
2. **schema:** exact required fields, vector dimensions, finite values, and
   declared 10 Hz temporal continuity validate;
3. **split isolation:** episode sets are disjoint and deterministic;
4. **reasoning-only path:** the adapter reads no image or video data;
5. **determinism:** two conversions and fits produce byte-identical evidence
   and model artifacts;
6. **all-transition prediction:** action-conditioned test RMSE is no worse than
   both baselines;
7. **dynamic-transition prediction:** action-conditioned test RMSE is strictly
   lower than both baselines;
8. **negative cases:** wrong checksum, missing license, malformed vector,
   non-finite value, discontinuous frame index, discontinuous timestamp, and
   episode split leakage are rejected before fitting.

There is deliberately no preselected absolute RMSE threshold because the
source does not define a physical unit or an authoritative noise floor. The
relative gates are frozen before inspecting model results.

## Claim Boundary

Passing supports independently sourced, structured, reasoning-only dataset
ingestion and action-conditioned next-environment-state learning for this one
format and task. It does not establish automatic semantic discovery,
cross-embodiment transfer, long-horizon causal reasoning, closed-loop Push-T
success, physical-unit validity, real-robot generalization, independent-user
usability, collision/force safety, or hardware approval.

## Planned Artifacts

- `src/lerobot_adapter.py`: pinned-download, validation, splitting, and vector
  transition adapter;
- `src/vector_dynamics.py`: deterministic learned transition models;
- `configs/round19_independent_structured_data.json`: frozen source and gates;
- `experiments/19_independent_structured_data_harness.py`: Gauntlet harness;
- `data/round-19-independent-structured-data.json`: machine evidence;
- `checkpoints/round-19-vector-dynamics-v0_1.json`: learned artifact;
- `docs/rounds/19_independent_structured_data.md`: methods, results, and critic.

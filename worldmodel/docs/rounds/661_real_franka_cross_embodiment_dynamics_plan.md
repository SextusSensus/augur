# Round 661 — Real-Franka Cross-Embodiment Dynamics

Status: **sealed — Gates 1–10/10 passed; held-out cross-embodiment claim rejected**

Entry score: **96.59%**. Predecessor seal:
`0a97273f849d883b6b174f2b87e3ed48874480423a8f481c11a6ea4b480b4984`.

## Why this round

Rounds 659–660 trained and adapted a nonvisual transition model across two simulated
ALOHA tasks, but both retained the same fourteen-coordinate body and simulator. The
largest learned-evidence gap is now a materially different embodiment and real-world
trajectory source. Round 661 uses the public `lerobot/droid_100` subset of DROID at
immutable revision `87301a2d2e99340e2010c9ef0f1d8e780b08aaf9`.

The primary DROID project documents a Franka Panda 7-DoF robot platform and recorded
low-dimensional Cartesian, joint, gripper, and action trajectories. The pinned
LeRobot conversion contains 100 real-robot episodes, 32,212 frames, 47 task labels,
7-D state, and 7-D action at 15 Hz. Three video streams are stored separately and are
forbidden. Only one tabular data shard and five metadata/card files may enter this
round.

Primary provenance:

- DROID project: <https://droid-dataset.github.io/>
- DROID dataset documentation: <https://droid-dataset.github.io/droid/the-droid-dataset>
- DROID paper: <https://arxiv.org/abs/2403.12945>
- DROID platform code: <https://github.com/droid-dataset/droid>
- LeRobot conversion documentation:
  <https://github.com/huggingface/lerobot/blob/main/docs/source/porting_datasets_v3.mdx>

## Scientific boundary

The source is offline real-robot evidence; this round does not operate a robot. The
LeRobot card identifies the DROID source but leaves `robot_type` and coordinate names
generic. Therefore Gate 2 must establish the exact converted state/action semantics,
units or normalized ranges, frame assumptions, episode continuity, and source-lineage
limitations before any tensorization or training. Repository name, numerical ranges,
or dimensionality alone are not sufficient. If semantics cannot be qualified, the
round must stop with a typed failure instead of relabeling the coordinates.

Even if all gates pass, the result remains offline observational dynamics evidence.
It cannot prove live control performance, object-state completeness, contact-force
reasoning, independent physical safety, deployment approval, or execution authority.

## Frozen ten gates

1. Verify the Round 660 predecessor seal, immutable DROID subset revision, MIT card,
   exact six-file structured allowlist, primary-source lineage, and absence of video.
2. Audit all 32,212 structured rows and 100 episodes; qualify the converted 7-D
   state/action semantics against primary DROID and conversion documentation, retain
   unresolved fields explicitly, and forbid training if the minimum semantic contract
   is not met.
3. Before inference, freeze task-grouped and episode-disjoint source-train,
   calibration, held-out-task test, and stress roles; commit inputs and targets
   independently and prevent test-target materialization.
4. Compile typed ALOHA-joint and DROID-Cartesian/gripper observations into a shared
   dimension-agnostic token contract without pretending that unlike coordinates are
   directly interchangeable.
5. Preregister a shared typed dynamics architecture, source-only zero-shot model,
   target adaptation, target-from-scratch specialist, state-only ablation,
   persistence/servo baselines, calibration, horizons, and failure thresholds.
6. Train the shared core only on the already-pinned ALOHA training evidence, freeze
   it, and evaluate DROID zero-shot exactly once on its independent calibration role.
7. If the frozen policy requires adaptation, perform exactly one bounded DROID
   adaptation and one matched from-scratch specialist fit using only target-train.
8. Open held-out-task test targets once; report one-step and multistep errors,
   task/trajectory subgroups, calibrated coverage, negative transfer, ablations, and
   adaptation-versus-specialist comparisons without post-opening retuning.
9. Package one typed multi-embodiment provider with explicit ALOHA and DROID adapters,
   exact scope receipts, uncertainty, fail-closed semantics, and proposal-only
   authority.
10. Replay all evidence, verify byte-exact clean installation and predecessor
    immutability, pass the complete regression, seal Round 661, and update only rubric
    claims supported by the result.

## Acceptance principle

Cross-embodiment success requires more than fitting DROID. The shared typed model must
beat declared simple baselines on untouched DROID trajectories, action conditioning
must matter, and transfer/adaptation must be compared against a matched DROID-only
specialist. A negative or null transfer result remains valid evidence. Real-robot
dataset provenance does not imply real-time deployability or safety approval.

## Current result

Gates 1–10 pass **160/160 checks** and registered tests **#621–630**. Gate 1
verifies the source. Gate 2 traces the exact historical LeRobot/OXE conversion at
commit `9f751093bc21d868b9b51fd1efe10c5122b0e54e`, including four source-file hashes
and the original August 2024 dataset artifact. It establishes the 7-D state as
base-frame end-effector Cartesian position, Euler orientation, and observed gripper
position. The 7-D action is base-frame Cartesian linear/angular velocity command
plus `1 - commanded_gripper_position`. The controller velocity scale and Euler
order remain explicitly unresolved; the data is not mislabeled as joint state.

The audit covers all 32,212 rows, 100 episodes, 32,112 within-episode transitions,
47 tasks, timestamp grids, terminals, metadata ranges, finite vectors, and task
registry agreement. Raw Euler discontinuities reach `6.28281` rad, while wrapped
steps remain at most `0.386171` rad, proving that circular topology is required.
Gate 2 passes 16/16, registered test #622 passes, and the CLI/policy install
byte-exactly. Evidence identity:
`cf5be1b260ba439430b698a334d90739adf2500c5608b6ef2ee80c6cbceda24f`.

Gate 3 ranks exact task strings by frozen salted SHA-256 and assigns complete task
groups to four pairwise-disjoint roles. Target-train has 27 tasks/27 episodes/9,831
transitions; calibration has 8/8/2,826; held-out-task test has 8/8/2,509; stress has
4 tasks/57 episodes/16,946 transitions. The empty-instruction cohort (54 episodes)
is confined to stress. All 47 tasks, 100 episodes, 32,212 frames, and 32,112
transitions are covered exactly once. Each role has independent input and target
commitments, but no tensor or target artifact is materialized and the test-open count
remains zero. Gate 3 passes 16/16, registered test #623 passes, and installed execution
reproduces receipt `a224dcc81b0cd1324e0b588ad14177711210365e6e38065755b3831f956b38e1`.
Evidence identity: `0d2c2ecaa76be32160a03f09fa54dbcc6d4385b94b6646baf6aa7d5ce91e5a93`.

Gate 4 materializes one typed, padded nonvisual layout over 13,965 sealed ALOHA
source-train transitions and all 32,112 DROID transitions (46,077 total). Its 28
input slots and 14 target slots carry explicit validity, channel, semantic, unit,
frame, topology, component, and body descriptors. ALOHA native motor coordinates
and DROID Cartesian coordinates use disjoint semantic IDs; shared layout does not
mean numerical equivalence. DROID Euler targets use wrapped residuals. Only ALOHA
source-train and DROID target-train targets are emitted; calibration, held-out-task,
and stress targets remain absent. Sixteen artifacts total 7,049,516 bytes. Gate 4
passes 16/16, registered test #624 passes, and installed artifacts are byte-exact.
Evidence identity: `9effec988c3141fab0ed7b0cb7fb3a2ea4e2f7f0cbc7cd36e70cc168ff304f35`.

Gate 5 freezes the 17,697-parameter two-layer typed-token transformer and matched
state-only ablation before persistent initialization. Source training is exactly two
fixed-seed ALOHA-only models for 1,100 optimizer steps. Zero-shot opens eight DROID
calibration episodes once and uses finite 80% whole-episode conformal calibration
(rank 8), persistence, state-only, and action-permutation tests. Failure is reported
and conditionally permits exactly one adapted shared model, one target-from-scratch
specialist, and one target state-only specialist for at most 1,404 additional steps.
Held-out and stress roles open once; retries and retuning are forbidden. Gate 5 passes
16/16, registered test #625 passes, and installed artifacts are byte-exact. Evidence:
`ec42729b964846f9c305c13c56a9be059314d075549cc3cd014c5a33fa44f289`.

Gate 6 executes the frozen experiment. Two 17,697-parameter source models train on
13,965 ALOHA-only transitions for exactly 550 optimizer steps each. The resulting
action-conditioned and state-only SafeTensors checkpoints are content-bound, and no
DROID statistic is fitted. The eight precommitted DROID calibration episodes open
once in memory; their target commitment is reverified and no target artifact is
emitted. Direct zero-shot transfer fails honestly: conditioned normalized RMSE is
`1.1229467`, versus `0.1763084` for persistence, while action permutation changes
RMSE only from `1.1229467` to `1.1243735`, below the frozen 1% intervention threshold.
It does beat the source state-only model (`1.5557258`), but the conjunctive policy
rejects zero-shot transfer and activates exactly one bounded target-adaptation run.
The whole-episode rank-8 conformal radius is `2.640973`. Gate 6 passes 16/16 and
registered test #626; evidence identity:
`1ad8442fa4dc966b8b95e3df20a15b31039e8842aa99b4edae39656116292aa6`.

Gate 7 follows that trigger exactly once. It trains the adapted shared model from the
frozen source checkpoint, a matched target-from-scratch conditioned specialist, and
a target state-only specialist on 9,831 DROID target-train transitions. Each completes
12 epochs and 468 optimizer steps; total target training is the frozen maximum 1,404,
bringing the round total to 2,504. Final normalized train MSE is `0.0236293` adapted,
`0.0233244` scratch, and `0.0424940` state-only. A zero-intercept clipped servo baseline
is fitted on the same target-train role. Exact SafeTensors checkpoints are bound; no
calibration target is reopened and held-out/stress targets remain sealed. Gate 7 passes
16/16 and registered test #627. Evidence identity:
`b9d87b25e9c801bfee9e676d6fb9e0c414456756222857cad8bbdd301d2b5dd8`.

Gate 8 opens the eight held-out-task and 57 stress episodes once, verifies both target
commitments, and computes one-step, per-episode, per-task, conformal, and recursive
1/5/10/25-step metrics for every frozen model and baseline. The adapted model improves
over persistence (`0.151015` versus `0.188385`) and target state-only (`0.188549`),
action permutation degrades it to `0.279003`, and horizon-10 improves over persistence
(`1.344833` versus `1.750398`). It nevertheless loses to the target-train servo
(`0.126395`) and target-from-scratch specialist (`0.137132`). The conjunctive held-out
claim is therefore rejected, and negative transfer versus the target-only specialist
is recorded. Adapted scores fall inside the source-model reference radius for 8/8
held-out and 56/57 stress episodes, but this is diagnostic only: the radius was not
calibrated for the adapted model, so no formal adapted coverage claim is made. No target
artifact, retry, or retuning occurs. Gate 8 passes 16/16 and test #628. Evidence:
`a9dd6a4cd050d87f63a513c4d64d8440169c2c3bee5571f4d5904f3dd7128b1d`.

Gate 9 packages a 160,216-byte typed provider containing the exact source-conditioned
ALOHA checkpoint, adapted DROID checkpoint, frozen architecture, runtime, and manifest.
It accepts explicit 14-D ALOHA joint/action or 7-D DROID Cartesian/gripper contracts,
reproduces deterministic inference, and rejects unknown embodiments, wrong dimensions,
nonfinite values, or artifact tampering. Every response is proposal-only and
nondispatching. The DROID adapter exposes its held-out rejection and negative transfer;
its source-radius comparison is diagnostic and nonformal. The ALOHA adapter also makes
no Round 661 uncertainty claim. No targets or visual assets enter the package. Gate 9
passes 16/16 and registered test #629. Evidence identity:
`8d8d69a9c82ae4ac77bf197b89c6f14d5b0b5d86257d93457b341c8d4706510e`.

Gate 10 replays all nine scientific harnesses at 144/144, verifies eleven installed
modules, ten CLIs, six contracts, and five provider files byte-exactly, preserves the
Round 660 predecessor seal, and validates both installed embodiment adapters. The full
pre-seal regression passes 629/629 and registered seal test #630 passes. The immutable
seal identity is
`2e7397211c6cc9defdd625379f48bb2bf31ce7d01fc1a13299095471dcd7886e`.
Because Gate 8 rejected the conjunctive held-out claim and detected negative transfer,
Round 661 adds no product percentage: overall completion remains 96.59%. This seal is
not live-hardware, independent-safety, deployment, or physical-authority evidence.

Gate 1's verifier
binds the exact Round 660 seal, immutable DROID subset revision, MIT card, six-file
structured allowlist, 2,856,273 bytes, one data shard, 100 episodes, 32,212 frames,
47 tasks, 15 Hz timing, and 7-D state/action dimensions. All three video streams are
absent and no visual processing occurs. The source verifier, CLI, and contract install
byte-exactly.

The DROID real-Franka provenance and the converted publisher field
`robot_type: unknown` are both retained. Gate 2 now emits
`semantic_qualification_completed: true` and `semantic_training_eligible: true`.
Gate 3 creates the committed split but no target artifact. No target opening, inference, training,
hardware dispatch, deployment, or physical authority occurs. Gate 1 evidence:
`data/round-661-external-droid-source-evidence.json`, identity
`7226324fb472250bfd50baa9a14c5beaad2b8df89d989ca6c6a71e41695bfb68`.

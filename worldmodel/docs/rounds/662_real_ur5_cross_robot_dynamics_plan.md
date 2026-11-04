# Round 662 — Real-UR5 Cross-Robot Dynamics

Status: **stopped at Gate 2 — source-frame semantics contradicted; training forbidden**

Entry score: **96.59%**. Predecessor seal:
`2e7397211c6cc9defdd625379f48bb2bf31ce7d01fc1a13299095471dcd7886e`.

## Why this round

Round 661 found genuine action dependence on DROID but rejected transfer because its
adapted shared model lost to a target-only specialist and servo baseline. Every DROID
evaluation target was opened, so Round 662 cannot reuse that split for a fresh claim.
It instead pins the Berkeley AUTOLAB UR5 Demonstration Dataset: a distinct real robot,
1,000 episodes, 97,939 frames, five tasks, 5 Hz, 8-D converted state, and 7-D action.
All video is excluded. This is fresh evidence, not post-hoc retuning of Round 661.

## Scientific hypothesis

A shared dynamics system should transfer reusable action-to-motion structure without
forcing unlike robot coordinates into one numerical identity. Positive transfer must
be demonstrated on untouched UR5 task/episode roles against persistence, a train-only
servo, state-only ablation, and an equally budgeted UR5-only specialist. Failure or
negative transfer is an accepted scientific result and may not be hidden by retries.

## Frozen ten-gate direction

1. Bind the Round 661 seal, immutable public UR5 revision, license, six-file structured
   allowlist, primary provenance, exact metadata, and complete video exclusion.
2. Audit all rows and episodes and trace the original 15-D robot state into the 8-D
   LeRobot conversion; qualify frames, rotations, gripper, action, and timing semantics.
3. Freeze task- and episode-disjoint train, calibration, held-out, and stress roles,
   committing inputs and targets separately before tensorization.
4. Extend the typed transition representation to ALOHA, DROID, and UR5 without
   equating unlike coordinates or exposing held-out targets.
5. Preregister architecture, initialization hypotheses, budgets, baselines, ablations,
   uncertainty, rollout horizons, acceptance, and negative-transfer reporting.
6. Train only the permitted source/shared models and open calibration once.
7. Perform at most one triggered target adaptation plus matched scratch specialists.
8. Open held-out/stress targets once and report every frozen comparison without retry.
9. Package only an accepted or honestly labeled rejected typed proposal provider.
10. Replay evidence, verify clean installation, pass the full regression, and seal.

## Claim boundary

Offline real-robot trajectories do not prove live control, contact/object-state
completeness, independent physical safety, deployment approval, or actuation authority.
No Round 662 score increase is permitted until a frozen held-out capability criterion
passes. Gate 1 makes no semantic, learned, inference, or deployment claim.

## Current result

Gate 1 passes **16/16 focused checks** and registered test **#631**. It binds the exact
Round 661 seal and immutable `lerobot/berkeley_autolab_ur5` revision
`c4e26a697fc4c04776b0558f83e563d14be0109f`, verifies six allowed files totaling
5,542,047 bytes, and confirms 1,000 episodes, 97,939 frames, five tasks, 5 Hz, 8-D
converted state, and 7-D action. All three declared video streams remain absent.
The verifier, CLI, and contract install byte-exactly, and the installed CLI executes
from the installed Python package. Evidence identity:
`f4ce5d9f5aacd74e3c0fa5e7a93eb5774ed0953616790af09aa57f096c527025`.

The source is not yet training-eligible. The original catalog describes 15-D robot
state while the pinned conversion exposes 8-D state with generic names; Gate 2 must
trace this reduction and qualify frames, rotations, gripper, action, and timing.

Gate 2 traces the conversion exactly: state is original channels 6–13 (`x,y,z`, XYZW
quaternion, observed gripper-closed), while action is XYZ delta, roll/pitch/yaw delta,
and trajectory-scanned absolute gripper-open command. It audits all 97,939 rows,
96,939 transitions, 1,000 episode ranges, five tasks, timestamp grids, terminals,
finite values, unit quaternions, and quaternion hemisphere continuity.

The frozen consistency test rejects semantic qualification. Documentation labels both
position and translation action as robot-base-frame coordinates, but the observed
identity-map translation RMSE is `0.0133075`; a diagnostic mapping
`[delta_x,delta_y,delta_z] ≈ [action_y,action_x,-action_z]` lowers it to `0.00406130`.
Cross correlations are greater than `0.95`, `0.98`, and `0.97` for those signed pairs.
No authoritative conversion source explains that basis change, so the empirical map
is diagnostic only and cannot be promoted into a physical contract. Gate 2 passes
16/16 audit checks and registered test #632, but sets `semantic_training_eligible`,
`empirical_axis_repair_authorized`, and `round_continuation_authorized` to false.
Evidence identity:
`cde709ae006b397efeb94f6f1ec92ea18938ace68c715e66da3014c7f08479e5`.

Round 662 therefore stops before split, target creation, inference, or training. Its
32/32 passing checks prove that the guards worked; they do not certify the dataset for
dynamics learning. Overall completion remains 96.59%.

# Round 663 — Real-xArm Cross-Embodiment Dynamics

Status: **sealed; Gates 1–10 pass, held-out claim rejected against servo baseline**

Entry score: **96.59%**. Round 662 correctly stopped when real-UR5 state/action
frames contradicted their documented identity. Its rejection evidence is the direct
predecessor for this fresh source qualification.

## Why this round

The UTokyo xArm pick-and-place dataset supplies a different physical robot and an
action interface that is semantically traceable without video. Its pinned structured
release contains 102 episodes and 7,490 frames at 10 Hz. The task is to pick up a
white plate and place it on a red plate. This is suitable for a fresh episode-held-out
cross-embodiment test, but not for a cross-task claim because it contains one task.

## Frozen direction

1. Bind the Round 662 rejection, immutable public xArm revision, license, exact
   structured allowlist, metadata, and total video exclusion.
2. Trace the TFDS-to-LeRobot conversion and audit every row, state/action meaning,
   padding mask, angle topology, episode boundary, and command-response delay.
3. Commit episode-disjoint adaptation, calibration, held-out, and stress roles before
   materializing any future-state target.
4. Tensorize native xArm absolute-pose commands and masked pose state without
   pretending that padding is sensed state or equating unlike robot coordinates.
5. Preregister the shared model, xArm-only specialist, persistence/servo baselines,
   state-only and action-permutation ablations, budgets, uncertainty, rollout horizons,
   and negative-transfer rule.
6. Train only preregistered source/shared candidates and open calibration once.
7. Permit at most one triggered xArm adaptation with a matched scratch budget.
8. Open held-out targets once and report every frozen comparison without retry.
9. Package an accepted or honestly rejected typed provider.
10. Replay evidence, verify a clean install and full regression, then seal.

## Current evidence

Gate 1 passes **16/16 checks**. It pins
`lerobot/utokyo_xarm_pick_and_place` revision `da56c23…`, Apache-2.0 licensing,
and six nonvisual files totaling 691,446 bytes. Publisher metadata records 102
episodes, 7,490 frames, one task, 10 Hz, 8-D state, 7-D action, and three declared
video streams; no video file is downloaded or processed. Evidence identity:
`1518653f21af0b276f9e6a8c33fa11dfe4670225897d80be1a06ed2ace13609d`.

Gate 2 passes **16/16 checks** after auditing every row and 7,388 adjacent
transitions. Historical converter code proves that measured end-effector XYZ plus
yaw/pitch/roll occupy state channels 0–5 and that channels 6–7 are inserted zeros.
Their availability mask is therefore `[1,1,1,1,1,1,0,0]`; neither zero is allowed
to masquerade as a gripper measurement. The unchanged 7-D action is absolute target
XYZ, target yaw/pitch/roll, and continuous gripper position in `[0,1]`.

Principal-angle comparison across preregistered delays 0–6 finds a unique best
command-response delay of three steps (0.3 s): pose RMSE `0.0142221`, versus
`0.0550745` at zero delay. This supports native command-conditioned dynamics while
remaining explicitly nonvisual and offline. Gate 2 marks semantic qualification and
round continuation true. Evidence identity:
`bcbd2ee5e10d5f38ec909acd33e024c998ce34f80ab9dab7a598c5175648a17f`.

## Claim boundary

The committed calibration, held-out, and stress roles were each opened exactly once
at their preregistered gates. Training ran only on target-train. This offline result
does not establish a hardware controller guarantee, object/contact-state coverage,
live control, independent safety, deployment approval, or physical authority. The
overall score remains **96.59%** because the frozen held-out criterion did not pass.

Gate 3 passes **16/16 checks**. A salted SHA-256 ranking assigns all 102 episodes
exactly once to 60 target-training, 14 calibration, 18 held-out, and 10 stress
episodes. At the verified three-step response horizon these roles contain
4,215/958/1,276/735 transitions. Inputs and future-pose targets have separate
commitments; no target tensor exists for calibration, held-out, or stress. Evidence:
`3ed80c44752f8d011887862a66d01276b7ac2451c432663f78f4f7c21b6d2ae8`.

Gate 4 passes **16/16 checks**. It emits 11 deterministic artifacts totaling
1,128,936 bytes in the existing 28-input/14-target typed layout. xArm has a distinct
embodiment ID and distinct absolute-position, absolute-Euler, and gripper-command
semantic IDs; unlike ALOHA and DROID coordinates are not numerically equated. Thirteen
input slots and six target slots are valid, Euler residuals wrap on the circle, and
all padding is invalid. Only target-training residuals exist. Evidence:
`e102c9090241e2c0f5c5887989a41bfb8f52b9bcfb21a226223688dae2ba225a`.

Gate 5 passes **16/16 checks** and freezes the complete learned experiment before
any model runs: the sealed Round 661 ALOHA→DROID checkpoint is primary, the sealed
ALOHA-only checkpoint is a zero-shot baseline, the architecture has 17,697 trainable
parameters, fixed xArm scales use no fitted target statistics, episode conformal rank
is 12/14, rollout horizons are 1/2/5/10 response steps, and failure permits exactly
three 408-step models (1,224 total steps) with no retry. Evidence:
`4b56e4999b15129f5dec5c3c1fda61aaebf9daf25ad4f59213a7b3c13ed2caa8`.

Gate 6 passes **16/16 checks** after opening calibration exactly once. The primary
multi-embodiment checkpoint improves normalized RMSE from the ALOHA-only model's
`1.52823` to `0.884325`, but persistence is better at `0.565213`; action permutation
also fails to increase error. Zero-shot transfer is therefore rejected and the sole
frozen adaptation branch is required. The 80% episode-conformal normalized radius is
`3.90150`. No model is trained in this gate and test targets stay closed. Evidence:
`ec09b63db63ac9665389cc404efc5b3f4374461c9e3832d25f7b2f03172a59e5`.

Gate 7 passes **16/16 checks** and executes exactly 1,224 optimizer steps over the
60-episode target-training role. Final normalized training MSE is `0.0855419` for the
adapted shared model, `0.137519` for the matched scratch specialist, and `0.220216`
for the state-only specialist. All three SafeTensors checkpoints reproduce byte
exactly. A proportional absolute-pose servo is fitted on training only. Calibration
is not reopened; held-out and stress targets remain sealed. Evidence:
`7b621df651ff48af1bd6a362b3b24b35279866d1c8a71a43bb83f622b56298f9`.

Gate 8 passes **16/16 checks** after opening the 18 held-out and 10 stress episodes
exactly once. Adapted one-step normalized RMSE is `0.287213`, versus persistence
`0.546019`, scratch `0.368761`, state-only `0.467835`, and action-permuted `0.885012`.
At horizon 5 it scores `0.637372` versus persistence `1.84419`. However, the frozen
train-only proportional servo scores `0.147692`, so the conjunctive acceptance rule
rejects the claim. Negative transfer is false, and no retry or retuning occurs.
Evidence: `2483795776ed02f9329390b35ca2509ee8607173baf8bf8ccd325dd73d937240`.

Gate 9 passes **16/16 checks**. It packages a content-addressed 84,809-byte xArm
provider with a six-dimensional pose state, seven-dimensional absolute-pose-plus-
gripper action, and six-dimensional residual/predicted-pose response. It is labeled
`research_candidate_heldout_rejected_proposal_only`; uncertainty is diagnostic only,
and malformed, non-finite, out-of-range, unsupported, or tampered inputs fail closed.
It includes no visual data, target data, dispatcher, deployment approval, or physical
authority. Evidence: `85c757470b2e113d283ae83a1a277008c1b8321ed60ce97a65ba72f6a301b54b`.

Gate 10 passes **16/16 checks**. It replays all nine scientific gates at 144/144,
verifies eleven installed modules, ten CLIs, six contracts, the request example, four
provider files, and exact source/installed inference parity. The full pre-seal suite
passes 641/641 and registered seal test #642 passes. Seal identity:
`c809ed1024fa4aaf5259566db0bb1421212a4d57fadeecacec6cd05d4ebe1cfb`.

The sealed outcome is scientifically useful but negative for the advertised held-out
superiority claim. It adds no percentage. The next learned round must address why the
simple absolute-target servo is stronger before claiming cross-embodiment dynamics.

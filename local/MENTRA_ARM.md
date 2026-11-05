# Mentra arm chain and 3D hand correction

Two tools turn a Mentra Live run into human-arm targets for a humanoid with 2-finger claws. The
claw itself (gripper pose, aperture, grasp) comes from `mentra_retarget.py` (see MENTRA_CLAW.md).

    python local/mentra_hands3d.py <run dir or zip> --model hand_landmarker.task [--out dir]
    python local/mentra_arm.py <run dir or zip> [--hands3d hands3d.json] [--recon reconstruction.json | --mentra-poses mentra_poses.json]
           [--height 1.70] [--neck-share 1.0] [--hfov 90 | --fx px] [--hand-scale s] [--out dir]
    python -I local/test_mentra_arm.py; python -I local/test_mentra_hands3d.py    # synthetic self-checks

Both scripts run in the robotics venv on CPU (numpy, OpenCV, and for hands3d `mediapipe==0.10.35`
with the Apache-2.0 `hand_landmarker.task`). They use no MANO, HaMeR, WiLoR or other
non-commercial hand model. The default output is `../augur-robotics-out/mentra-arm/<run>/`.

## What the output is

`arm_chain.jsonl` has one row per hand per `hand_arm_poses` record (~8 Hz). Each row holds the
estimated **human** shoulder, elbow and wrist, plus human arm angles. These are not robot joint
commands. Map them onto a given robot with that robot's own IK.

| Field | Meaning |
|---|---|
| `t`, `frame_id`, `timestamp` | `mentra_retarget.clock` epoch seconds (the same clock as `claw_actions`), the stream frameId, and the raw whole-second stamp |
| `hand`, `track`, `vision_label` | Side from `mentra_retarget.track_sides` (forearm entry side); Vision's own label is kept for reference |
| `valid`, `reason` | Whether the row has a wrist. A rejection reason, or a reach failure on a valid row |
| `joints.{shoulder,elbow,wrist}` | `cam`, `ros`, `torso`, `world` (null without poses) in metres; `valid`, `confidence`, `kind` |
| `kind` | `measured_2d_lifted` (wrist: Vision 2D + canonical-palm PnP depth), `measured_2d` (elbow swivel set by Vision's 2D elbow), `inferred_prior` (elbow-down prior), `inferred_canonical` (shoulder) |
| `elbow_source`, `reach_ok`, `shoulder_wrist_m`, `arm_length_m` | Elbow evidence. `reach_ok` is false when shoulder->wrist is longer than the canonical arm; the elbow is then put on the straight line and marked invalid |
| `angles` | `shoulder_azimuth` (0 = forward, + = outward), `shoulder_elevation` (0 = hanging, pi/2 = horizontal), `elbow_flexion` (0 = straight), `swivel` (0 = elbow lowest on its IK circle, + = outward). Radians and degrees, each with a valid flag. All are estimates, in the torso frame |
| `gravity` | `posed_jpeg` (up from the nearest posed JPEG's levelled extrinsic, with its `up_source`) or `assumed_level` |
| `claw_valid`, `wrist_palm_quat_cam` | Whether `mentra_retarget.lift` also accepted the sample, and the palm orientation |

`confidence` is an ordinal 0-1 score (detector x gravity-source quality x elbow evidence), not a
metric error. `arm_chain.json` holds the metadata, frames, body model, rules, provenance and a
summary. Three `overlay_<frameId>.png` files show the projected chain: wrist in green, elbow in
yellow (measured) or orange (prior), shoulder in red, and Vision's 2D elbow as a cyan cross.

`hands3d.json` holds the per-run hand scale, plus one entry per matched JPEG hand. Each entry has
the MediaPipe palm orientation and wrist, and how far they move depth and orientation against the
2D-only fit. Pass it to `mentra_arm.py --hands3d`, or pass its `hand_scale.value` to
`mentra_retarget.py --hand-scale`.

## Frames (metres, right-handed; quaternions [x, y, z, w])

| Name | Definition |
|---|---|
| cam | OpenCV optical frame of the glasses image: +X right, +Y down, +Z forward |
| ros | REP-103 head frame at the camera centre: +X forward, +Y left, +Z up. `p_ros = [[0,0,1],[-1,0,0],[0,-1,0]] p_cam` |
| torso | REP-103 axes with +Z against gravity, origin at the neck pivot midway between the shoulder joint centres. Its yaw is **assumed** equal to the head yaw (the camera axis projected on the horizontal), and the torso is assumed upright |
| world | An Augur SfM job's levelled world (+Y up, OpenCV cameras, DA3-estimated metres) given with `--recon` (`request.json` and `inputs/` beside it; read by `mentra_retarget.load_sfm`, see MENTRA_CLAW.md "SfM head poses"); the head pose is interpolated between posed JPEGs and `gravity.head_far` flags samples > ~0.5 s from one. Or the ARKit world of `mentra_poses.json`, filled only within 15 stream frames (~0.5 s) of a posed JPEG |

## Method

1. **Wrist.** This is the palm-only part of `mentra_retarget.lift`: the same canonical palm, PnP
   and palm gates. Finger-chain rejections do not drop an arm sample.
2. **Shoulders.** These are canonical. Stature fractions come from Drillis & Contini (1966), as
   reproduced in Winter (2009), Fig. 4.1: eye 0.936 H, shoulder 0.818 H, shoulder width 0.259 H,
   upper arm 0.186 H, forearm 0.146 H. The eye sits 9 cm ahead of the shoulders; that figure is an
   estimate. `--height` is the body-scale knob (default 1.70 m). The camera's pitch and roll against
   gravity rotate the head about the neck pivot (`--neck-share`). The camera centre is taken as the
   eye, and no mount tilt is modelled.
3. **Elbow.** 2-link IK. The swivel comes from Vision's 2D elbow when an `arms[]` entry's wrist lies
   on this hand's wrist and the IK circle reprojects onto that elbow; otherwise it comes from the
   elbow-down prior. When the image ray meets the circle twice, the root nearer the prior is kept.
4. **MediaPipe correction** (at the JPEGs). A similarity fit of the canonical palm to MediaPipe's
   palm world landmarks gives a scale per image; the run's scale is their median (at least 10
   samples). PnP of all 21 MediaPipe world landmarks gives a palm orientation free of the flat-palm
   ambiguity.

## Results on the 2026-11-04 runs

| Run | Hand samples | Arm rows (fraction) | Elbow measured / prior | Reach failures | Gravity | MediaPipe scale (n) | Wrist depth change from scale (median) | Palm orientation change, MediaPipe vs 2D (median) |
|---|---|---|---|---|---|---|---|---|
| 160952 | 0 | 0 | - | - | - | - | - | - |
| 163110 | 623 | 345 (0.55) | 0 / 345 | 74 | assumed level | 0.92 (42) | 3.3 cm | 22 deg |
| 163457 | 211 | 134 (0.64) | 0 / 134 | 16 | assumed level | 0.97 (13) | 1.1 cm | 30 deg |
| 163656 | 535 | 237 (0.44) | 0 / 237 | 7 | assumed level | 0.79 (32) | 6.8 cm | 28 deg |
| 163944 | 497 | 294 (0.59) | 0 / 294 | 18 | assumed level | 0.90 (22) | 3.7 cm | 38 deg |
| 164142 | 367 | 210 (0.57) | 0 / 210 | 13 | assumed level | 0.79 (21) | 8.1 cm | 71 deg |
| 164325 | 102 | 48 (0.47) | 0 / 48 | 37 | DA3 `camera_mean` | none (2 samples) | - | 75 deg (n 2) |
| 165214 | 9 | 7 (0.78) | 0 / 7 | 0 | assumed level | none (1 sample) | - | 77 deg (n 1) |

- **No measured elbows.** The `arms[]` entries in these runs belong to bystanders: their elbows sit
  above their wrists, far from any of the wearer's hands. The wearer's own elbow is almost never
  inside the glasses' field of view. Every elbow is the prior.
- **Hand scale.** The MediaPipe scale is consistently below 1, around 0.8-0.97: the canonical palm
  is larger than MediaPipe's estimate. Applying it shortens wrist depth by 1-8 cm. MediaPipe's
  metric size is itself a learned monocular prior, and its per-image spread is wide (IQR about
  0.7-1.06). Treat it as a weak correction.
- **Orientation.** MediaPipe's palm orientation differs from the 2D-only palm PnP by a median of
  22-71 deg per run. Without ground truth, this shows how weakly the 2D-only fit pins wrist
  orientation. It does not show which estimate is right.
- **Reach.** Most reach failures are in 164325 (37 of 48), where reaching across a counter puts the
  wrist 0.7 m from a canonical shoulder. Real reaching adds shoulder protraction and trunk lean,
  which the model lacks. Depth may also be overestimated, by the unverified focal (hfov 90) or by
  hand size.

## Accuracy limits

- **2D hands at ~8 Hz, one camera.** Depth comes from an average palm (expect 10-15% from hand
  size alone) and is linear in the unknown focal length. The DA3 job's own focal for run 164325
  implies an hfov of about 80 deg, not the 90 deg default.
- **Elbow and shoulder are inferred, not measured.** They rest on a canonical body (±2-3 cm per
  person per offset), an upright torso, and torso yaw = head yaw. Every head turn becomes a torso
  turn, so shoulder azimuth is biased whenever the wearer looks sideways at their work.
- **Gravity.** Only run 164325 has camera poses, from a DA3 job whose up came from `camera_mean`:
  the run's average head pitch is taken as level. That gravity is relative, not absolute. Every
  other run assumes a level head, which is wrong whenever the wearer looks down at a counter.
- **JPEGs at ~1 fps.** Gravity, world poses and MediaPipe exist only at JPEGs. Hand samples use the
  nearest posed JPEG within ~0.5 s, and head motion in between is ignored.
- **Whole-second clock.** Absolute time is good to the record's second; relative time to ~0.1-0.3 s.
- **Bystanders.** A bystander's hand can be taken for the wearer's. A reach failure is the only
  guard.

## What would improve it

- Full-rate glasses video with millisecond frame timestamps, and the camera intrinsics.
- A paired iPhone LiDAR run aligned with `mentra_align.py`. It gives a measured focal, absolute
  gravity and world-frame chains.
- A body-facing camera (the iPhone on a tripod, or a chest camera) that sees the shoulders and
  elbows, so that the elbow and torso yaw are measured rather than assumed.
- Per-wearer measurements of stature (`--height`) and hand length (`--hand-scale`).

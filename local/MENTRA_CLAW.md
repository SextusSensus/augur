# Mentra hands -> humanoid claw targets

`local/mentra_retarget.py` turns the 2D hand joints of a Mentra Live run (`hand_arm_poses.jsonl`,
Apple Vision, ~8 Hz) into per-hand targets for a 2-finger parallel gripper. The humanoid's head
camera stands in for the glasses camera.

    python local/mentra_retarget.py <run dir or zip> [--mentra-poses mentra_poses.json] [--out dir]
           [--hfov 90 | --fx px] [--hand-scale 1.0] [--max-human-aperture 0.10] [--max-claw-width 0.08]
    python -I local/test_mentra_retarget.py      # synthetic self-check

It runs on CPU with the robotics venv's numpy and OpenCV. The hand model is a fixed adult hand
built from published anthropometric averages (ANSUR II 2012, Buryanov & Kotiuk 2010), with joint
limits from clinical goniometry (AAOS 1965 / Hume et al. 1990). It uses no MANO, HaMeR, WiLoR or
other learned hand model.

## Output

`<out>/claw_actions.json` holds the metadata:
- units, frame definitions, K and where it came from;
- the canonical hand and joint limits;
- the side evidence for this run, the timing method, gripper mapping and rejection rules;
- provenance: run id, device, phone, estimator, and `synthetic`, read from the manifest;
- a per-run summary: valid fraction, rejection histogram, depth, aperture, grasp onsets, segments,
  quality percentiles and still-hand jitter.

`<out>/claw_actions.jsonl` has one row per hand per hand record:
`t, frame_id, hand, track, side_votes, vision_label, valid, reason, pos_cam, quat_cam, pos_ros,
quat_ros, pos_world, quat_world, aperture_m, gripper_open_0_1, claw_width_m, grasp, segment,
confidence, reproj_px, palm_px, pose_margin_px, stretch`. A rejected row keeps its `reason` and its
quality fields, with null pose fields.

`overlay_<frameId>.png` shows up to three sanity frames. Green dots are Vision's joints, red circles
are the fitted canonical palm reprojected, and the axes are the gripper frame (X red, Y green,
Z blue, 4 cm).

## Frames (metres; quaternions are [x, y, z, w])

| Name | Definition |
|---|---|
| cam | OpenCV optical frame of the image as stored: +X right, +Y down, +Z forward |
| ros | REP-103 head body frame at the same origin: +X forward, +Y left, +Z up. `p_ros = [[0,0,1],[-1,0,0],[0,-1,0]] p_cam`. The robot's own camera-to-head extrinsic is not applied |
| world | ARKit world of `mentra_poses.json` (from `mentra_align.py`): +Y up, origin at the start of the iPhone session. It is filled only when an aligned JPEG is within 15 stream frames (~0.5 s) |
| gripper | Origin midway between the thumb and index tips. +Y is the closing axis (thumb -> index), +Z is the approach axis (palm distal direction, made orthogonal to Y), +X = Y x Z. When the tips are under 1 cm apart, Y falls back to palmar -> dorsal |

`gripper_open_0_1 = clip(aperture / max_human_aperture)` and `claw_width_m = open x max_claw_width`.
`grasp` uses hysteresis: it closes below 0.30 and opens above 0.45. A segment's first row is judged
against the middle of that band.

The summary keeps two grasp counts apart. `grasp_onsets_in_segment` counts open-to-closed changes
seen inside a segment. `segments_starting_closed` counts segments whose first row is already
closed.

Smoothing is an EMA on position and aperture plus slerp on rotation (alpha 0.5), within one hand
track. A new `segment` starts after a gap of more than 0.4 s, or when the raw position jumps more
than 0.15 m.

## How

1. **Sides.** Each hand joins the nearest live track (joint centroid within 250 px, seen within
   0.4 s). Its side is the vote, over the track, of where the forearm enters the image: the
   middle-knuckle -> wrist line, extended to the bottom edge, lands left or right of centre. Two
   hands of one record that vote the same side are split by image order. Vision's `chirality` is
   kept only as `vision_label`; it is never used. On the sample runs:
   - it agreed with the assigned side for 1668 of 2344 hands (71%) and flickered on single-hand
     records;
   - in two-hand records, the forearm cue matched image order for 863 of 866 hands.
2. **Palm.** The six near-rigid palm joints (wrist, thumbCMC, 4 MCPs) are fitted with PnP against
   the canonical palm: SQPnP plus both planar IPPE seeds, refined with LM. The left hand uses the
   mirrored palm. The bone lengths set the metric depth.
   - A second pose rotated more than 30 deg that fits within 1 px RMS: rejected as
     `palm_pose_ambiguous`.
   - Wrist depth outside 0.15-1.2 m, or wrist farther than 1.0 m from the camera (arm reach):
     rejected.
3. **Index and thumb.** Each chain is lifted joint by joint: each joint lies on its image ray at bone
   length from the joint before. That gives two roots per joint. When the ray misses that sphere,
   the joint goes to the ray's closest point and the bone stretches; `stretch` records it and above
   1.35x the sample is rejected. Each root combination costs:
   - the degrees by which it breaks the joint limits;
   - one per degree of extension past straight (for the thumb metacarpal, per degree it leans
     dorsal of its rest direction);
   - for the index only: one per degree a bone leaves the palm's flexion plane beyond 15 deg, and
     0.5 per degree the DIP is off 2/3 of the PIP (tendon coupling, Rijpkema & Girard 1991).

   If the best combination costs over 45, the sample is rejected as `*_implausible`. If another
   within 10 of the best puts the tip more than 1 cm away, it is rejected as `*_depth_ambiguous`.
   These are grasp priors: they are right for flexed, grasping fingers. They bias a hyperextended
   finger, or a thumb held flat in the palm plane, toward its flexed mirror image.
4. **Confidence rejections.** Hand confidence < 0.3; any palm or pinch joint confidence < 0.2;
   palm RMS above max(4 px, 12% of the wrist -> middle-knuckle length).

## Timing

`t` is Unix epoch seconds, computed by the module's own `clock()`. The first frameId seen in each
whole-second stamp (JPEGs and hand records) marks that second's start. A record is placed after its
mark at that second's frame rate, using the run's median rate when the next second has no records
(before a stream stall), and clamped into its own second. This avoids `lerobot_export.clock`
piling the frames before a stall onto one instant. A run whose JPEGs never arrived still gets its
clock from the hand records.

Absolute accuracy is the record's own second (<= 1 s; the stamps are phone time with unmeasured
stream latency). Relative accuracy is about one frame interval, plus up to ~0.12 s from where the
second's first record fell. A single straight frameId -> time fit was off by up to 4.5 s, because
the stream rate stalls.

## Results on the 8 sample runs (default hfov 90 deg, no mentra_poses.json, so no world rows)

| Run | Hand samples | Valid | Main rejections | Median depth | Aperture p5-p95 |
|---|---|---|---|---|---|
| 160952 | 0 (empty hand file, no manifest) | - | - | - | - |
| 163110 | 623 | 97 (0.16) | reprojection 136, palm conf 105, index implausible 65, stretch 54, thumb implausible 46 | 0.43 m | 1.3-11.1 cm |
| 163457 | 211 | 38 (0.18) | index implausible 49, palm conf 37, thumb ambiguous 22 | 0.46 m | 3.0-16.4 cm |
| 163656 | 535 | 98 (0.18) | palm conf 179, reprojection 75, index implausible 49, thumb implausible 41 | 0.24 m | 3.2-10.9 cm |
| 163944 | 497 | 110 (0.22) | palm conf 145, index implausible 58, palm ambiguous 46, index ambiguous 44 | 0.45 m | 2.8-8.8 cm |
| 164142 | 367 | 52 (0.14) | palm conf 120, thumb implausible 60, index implausible 42 | 0.45 m | 2.5-11.9 cm |
| 164325 | 102 | 14 (0.14) | palm conf 47, index ambiguous 9 | 0.57 m | 1.5-10.4 cm |
| 165214 | 9 | 1 (0.11) | index ambiguous 5 | 0.37 m | 6.6 cm |

In total, 410 of 2344 hand samples are valid. Valid rows are mostly short segments (median 1-2
rows), so only 2 open-to-closed grasp onsets are seen inside a segment, plus 52 segments that start
closed.

Still hands (moved under 20 px in the image within 0.15 s) still change frame to frame:
- position: 0.6-1.5 cm at p50 and 2-3.5 cm at p90;
- rotation: 3-15 deg at p50 and 8-24 deg at p90;
- aperture: 3-7 mm at p50 and 6-17 mm at p90.

Those figures cover the runs with such pairs. Palm RMS on valid rows is 9-13 px (p50).

## Accuracy limits (read before training on this)

**Synthetic accuracy.** Accepted rows of synthetic hands, which use the same canonical hand, at a
known focal and scale, over 16 poses from straight to curled fingers. Position, gripper rotation
and aperture:

| Joint noise | Median | p90 |
|---|---|---|
| 0.3 px | <= 0.7 cm / 2 deg / 3 mm | <= 0.8 cm / 6 deg / 7 mm |
| 1 px | 0.3 cm / 3 deg / 3 mm | 1.1 cm / 12 deg / 9 mm |
| 3 px | 0.9 cm / 8.5 deg / 8 mm | 2.9 cm / 33 deg / 21 mm |
| 10 px | 4.3 cm / 21 deg / 16 mm | 8.6 cm / 112 deg / 35 mm |

The 10 px case gives a 9 px palm residual, which matches the real one. Only 10-30% of views are
accepted: a single view often cannot tell the thumb's depth.

- **What that means.** The real data sits near the 10 px row. Part of the real residual is model
  mismatch rather than random noise, so treat that row as a rough guide. At that level the gripper
  rotation and the grasp flag are coarse: a 16 mm aperture error is larger than the 15 mm
  hysteresis band. Position is the most usable output.
- **Hand size.** Scale comes from an average hand, so expect 10-15% depth error from hand-size
  spread alone. `--hand-scale` corrects it for a known wearer.
- **Focal length.** The focal length is unknown, and depth scales linearly with fx. The default hfov
  is 90 deg (fx 640 px). If the true hfov is 75 deg (fx 834 px), every depth is about 23% short:
  the true depth is 1.30x the estimate. Pass `--fx` or `--mentra-poses`, which uses the median
  focal that `mentra_align.py` refined against LiDAR.
- **Occluded tips.** The index and thumb tips are often hidden (holding a book or a cup), and Vision
  guesses them. The aperture is weakest exactly when the hand is gripping.
- **Rate and pose.** Hands come at ~8 Hz from one camera. JPEGs come at ~1 fps and are used only for
  overlays. No head pose is known without an aligned iPhone run, so targets are head-relative only.
  That is right for a head camera, but it is not a world trajectory.
- **Hand-set thresholds.** The rejection thresholds and prior weights were set by hand, against
  these samples and the synthetic check, not against ground truth.

## SfM head poses, solved lens and the Mentra-only LeRobot episode (2026-11-05)

`--recon <job>/reconstruction.json` (mentra_retarget.py, mentra_arm.py; `request.json` and `inputs/`
copied beside it from the container) reads an Augur SfM job with `load_sfm`:

- `extrinsic` holds OpenCV world-to-camera 3x4s for the fitted views only, in `fitted_views` order
  (indices into `request.json` `image_urls` / `capture_report.frames`). Held-out views have no published
  camera (the worker publishes `cameras[train]`). The old `--recon` code zipped `extrinsic` with every
  capture frame, which is wrong for these jobs (88 cameras, 100 frames on 163110) and exited.
- The frame mapping is checked by md5 of every job input against the capture JPEG; the convention by
  cameras that must look upright in the levelled world (world up along -Y of every camera; all four
  jobs pass, median camera pitch ~44 deg down) and by the job's own `viewer_camera` centre.
- A job whose SfM fell back to DA3 cameras (`pose_source` da3, e.g. 164142) gives no head poses.
- `head_at`: slerp + lerp between the two posed JPEGs around a sample on the frameId clock, none past
  the ends or across a gap over 120 stream frames; `near` (stream frames to the nearest posed JPEG) and
  `far` (> 15 frames, ~0.5 s). `interpolation_check` (leave one posed JPEG out, interpolate it from its
  neighbours, i.e. over twice the usual gap): 163110 p50 / p90 5.3 / 23 deg, 3.7 / 10 cm.
- `--recon` (or `--lens`) also undistorts every joint pixel with the solved lens `LENS` (OPENCV, fx 703.9,
  k2 -0.086; edge pixels move ~60 px) and uses its K instead of the 90 deg guess. On 163110 that cut
  reprojection rejections 136 -> 71: claw rows 97 -> 118 valid, arm rows 345 -> 420.

`python local/lerobot_export.py --mentra-only <run> <dataset> --recon <reconstruction.json>` writes one
LeRobot v3.0 episode (export_mentra; layout and fields in its docstring and `meta/augur_provenance.json`).
Rows at 8 Hz on the stream clock (frameId / 29.4), the hand estimator's rate; the ~1 Hz JPEGs are
sample-and-held (LeRobot decodes one frame per row) with `ego_image_fresh` / `ego_image_age_s`. Stream
stalls (frameId stops while the phone stamps go on: 163110 has five of ~9 s) are found from the stamps,
flagged (`stream_stall_after`) and cut from `action_valid`. Outputs: `augur-robotics-out/mentra-vla/<run>/`.

## Hand labels v2 (2026-11-05): what was measured

Harness and numbers: `augur-robotics-out/mentra-vla/v2/eval/` (`evaluation_v2.json`, also kept in each v2
episode's `label_evaluation`). Reference = MediaPipe 3D hands at JPEG times, an independent estimate, not
ground truth; scale fitted on even JPEGs, agreement measured on odd ones (n only 0-4 per run).

- Adopted: pooled MediaPipe hand scale 0.882 (`--hand-scale`): +0.4-0.8 points of valid hand samples,
  more arm rows within reach, held-out position agreement p50 9.2 -> 6.2 cm (163110), 6.9 -> 2.5 cm (163944).
- Adopted: centred Gaussian smoothing (sigma 0.12 s) instead of the causal EMA (labels lagged ~1 row):
  still-hand jitter 1.3/2.8 cm, 15/24 deg raw -> 0.26/0.56 cm, 3.3/6.8 deg (163110). Agreement with
  MediaPipe did not improve: it removes noise, not bias.
- Not adopted: MediaPipe bone lengths (Vision and MediaPipe place joints differently: valid samples fell
  up to 4x), MediaPipe palm shape (lower reprojection, fewer valid), MediaPipe-only labels at JPEG rows
  (at most +82 of 1589 samples, 2.5-9 cm from the Vision lift), loosening gates (reprojection rejections sit
  at the ~13 px Vision-vs-MediaPipe 2D noise floor; the top rejection is Vision's own low confidence).
- Gripper orientation: 60-160 deg p50 disagreement; the closing axis's depth is not measurable here.

## What would improve it

- Glasses-app changes: full-rate video, millisecond frame timestamps, and the camera intrinsics (or
  a one-time checkerboard calibration).
- A paired iPhone LiDAR run aligned with `mentra_align.py`. It gives world-frame targets and a
  measured focal.
- A per-wearer hand measurement for `--hand-scale`, and a canonical palm refit to Vision's own
  landmark placement. That would lower the ~10 px residual, which drives most of the error.
- A second view or depth on the hands (iPhone LiDAR of the workspace) to settle thumb and finger
  depth.

## LiDAR depth in capture jobs

A capture with ARKit poses and LiDAR depth becomes a spatial job with `"geometry": "lidar"` by
default. The job seeds Gaussians from measured depth and fits them to the upright video frames
(photometric + depth loss). It does not use DA3. Frames held out of the fit then score the result.
Captures without depth, and photo uploads, keep the DA3 path. Self-check (stdlib, numpy optional,
ffmpeg stubbed): `python -I local/test_capture_depth.py`.

### What the capture holds (verified on capture b55e9c11, a 2-minute walk)

| Fact | Source / evidence |
|---|---|
| Depth `depth/capture_bundle/depth/frame_%08d.png`: 16-bit grey PNG, millimetres, 0 = invalid, valid range 0.05-10 m. | `DepthCaptureImpl.swift:34-96, 284`, `DepthCapturePipeline.swift:36-40` |
| Confidence `depth/capture_bundle/confidence/frame_%08d.png`: 8-bit, ARConfidenceLevel 0/1/2. | `DepthCaptureImpl.swift:111-141, 371` |
| The file number is the camera frame id. Depth is kept on every 2nd frame (15 Hz) when the previous depth write has finished. Its time is that ARFrame's `timestamp`. | `CaptureRunRecorder.swift:276, 306-311`; `DepthCaptureImpl.swift:823-833` |
| Mode `both`: `smoothedSceneDepth` (temporally filtered) when ARKit has it, else `sceneDepth`. | `DepthCaptureImpl.swift:12-21`; every record in this capture says `{"both":{}}` |
| 1832 depth frames, all 256x144. That is exactly 1/15 of the 3840x2160 video, the same 16:9 field with no crop. | `depth_metadata_stream.ndjson` |
| Video, pose and depth records carry the same ARFrame time. Video↔pose and depth↔pose residuals are 0.0 ms over 3659 and 1832 frames. | `_frames.ndjson` `sourceTimestampSeconds`, `pose.jsonl` `rgbFrameTimestamp`, depth `synchronization.depthTimestamp` |
| ffprobe shows `rotate=90` (display matrix `rotation=-90`). ffmpeg autorotate turns the 3840x2160 frame 90° clockwise, which equals `numpy.rot90(frame, -1)`; the mean abs difference was 0.66 grey levels, and 41 for counter-clockwise. | decoded frame 0 both ways |
| 3625 poses `normal`, 39 `limited/initializing` (the first 1.3 s). All are `relocalizationState: stable`. No pose jumps: max 1.97 m/s and 250°/s. No recorder drops, and every frame gap is 33.3 ms. | `pose.jsonl`, `_frames.ndjson` |
| 70% of depth pixels are high confidence. The per-frame max depth has a median of 9.99 m, so far depth is present and must be cut. | `confidenceStatistics`, `depthStatistics` |

### Frames at every boundary

- **ARKit pose** (`pose.jsonl transform`): camera-to-world. Right-handed, +Y up, the camera looks
  down −Z, metres. The origin is where the session started. Its camera axes are the sensor's
  landscape axes.
- **OpenCV world-to-camera** (`opencv_w2c`): the camera looks down +Z, with +Y down. This is what
  DA3, gsplat and `worker.unproject` take.
- **Upright image** (`turn_camera`): each clockwise quarter turn maps pixel (u, v) of a W×H image to
  (H−1−v, u). K swaps fx/fy and becomes cx' = H−1−cy, cy' = cx. The rows of w2c become
  (−row1, row0, row2), which is a rotation about the optical axis, so depth is unchanged. With the
  phone held upright, image right is the device's +Y and image down is its +X.
- **Resizing** (`scale_k`): f·s, c' = (c+0.5)·s − 0.5, with pixel centres at integers. Depth K is
  the colour K scaled to 256x144, then turned the same way as the frames.
- **LiDAR → world** (`worker.unproject`): pixel to OpenCV camera point (z-depth), then
  Rᵀ(x − t) into ARKit world. The tests check two things. Synthetic: a depth plane in front of a
  known pose lands 2 m along the camera's −Z, and pixel steps move along the device axes. Real
  capture: the bottom of the upright depth map is lower in world Y than the top, and depth edges
  line up with image edges better than when the map is turned 180° or mirrored.

### Vetting (capture_import.py; counts go to `reconstruction.json` → `capture.vetting`)

1. Each video frame gets the pose nearest in ARKit time within `AUGUR_SYNC_TOLERANCE_MS`, and each
   pose gets the depth frame nearest in time. Matches outside the tolerance are rejected
   (`sync_rejected`, `sync_ms` max/median). Records flagged `dropped` are skipped and counted.
2. Frames whose tracking is not `normal`, or whose relocalization is not `stable`, are dropped.
3. Pose jumps (speed or turn rate between consecutive poses over the limits) split the walk into
   runs. Only the longest run is fitted. Each jump is recorded, along with the runs.
4. Frames turning faster than `AUGUR_MAX_ANGULAR_DEG_S` are dropped (motion blur, rolling shutter).
   A frame's rate is the faster of its two neighbouring pose steps. Pose steps at 30 Hz alias away
   an 8 Hz hand shake, so the 100 Hz gyro (`imu.jsonl` `gyroscope`, rad/s, CoreMotion device axes,
   `captureTimestamp` on the ARFrame clock) also measures the turn across the optical axis (x and y;
   z is roll) during each frame's `exposure.exposureDurationSeconds`. A frame is dropped
   (`dropped_motion_blur`) when that smear is over `AUGUR_MAX_BLUR_DEG` and over
   `AUGUR_BLUR_NEIGHBOUR_RATIO` times the median of its ±0.5 s neighbours. On b55e9c11 the median
   frame already smears 0.45° at 1/60 s while walking, so an absolute cut alone would drop half the
   walk; the relative rule drops 203 of 3347 (6%). Sharpness then picks between neighbouring
   frames, and a pick softer than `AUGUR_MIN_SHARPNESS_RATIO` times the median sharpness scored
   within 0.5 s of it is dropped (`dropped_soft_anchors`).
4b. Frame picking is farthest-point over camera position and view direction, and stops early when
   every frame left is within `AUGUR_MIN_VIEW_SEP` of a chosen one (`dropped_near_duplicates`), so
   a large `fit_frames` adds coverage, not copies.
5. Pauses longer than `AUGUR_FRAME_GAP_S` between video frames are recorded and do not stop the job.
6. Every `AUGUR_CAPTURE_HOLDOUT_EVERY`-th chosen frame is held out (`holdout_views`).
7. Frames are decoded upright, at the fit size on the LiDAR path, and their decoded size is checked
   against the cameras.

### Depth honesty (worker.py `usable_depth`)

A pixel counts as measured only when all of these hold:
- its confidence is at least `SPATIAL_LIDAR_MIN_CONFIDENCE` (2 = high);
- it is at most `SPATIAL_LIDAR_MAX_M` away;
- it is not a flying pixel, meaning the spread of its 3x3 neighbourhood is at most
  `SPATIAL_LIDAR_EDGE_FRAC` of its depth (invalid neighbours count as 0 m, so hole borders go too).

A depth frame without a confidence map is ignored. The depth is still `smoothedSceneDepth`, which
is filtered over time, and the mesh is not used.

### Request fields (schema.py)

| Field | Meaning |
|---|---|
| `geometry` | `"da3"` (default) or `"lidar"`. Lidar takes up to 300 images, needs `extrinsics`, `intrinsics` and depth, and skips DA3. |
| `depth_urls`, `depth_confidence_urls` | One per image (`null` = none), https:// or gs://. They point into the capture's own folder. |
| `depth_intrinsics` | One 3x3 K per depth map, for the upright depth map. |
| `depth_turns_cw` | Clockwise quarter turns that make the stored depth PNGs upright (1 for an upright phone). |
| `holdout_views` | Image indices left out of the fit and used only to score it. |
| `view_timestamps` | Seconds since the first chosen frame, used for the drift windows. |
| `capture_report`, `depth_source` | Vetting record and depth mode, copied into reconstruction.json. |

Capture job options: `geometry`, `fit_frames` (lidar, 3-300, default 200), `frames` (da3, 3-100),
`gaussian_render_max_side` (the fit size, default 960; lidar frames decode at this size), and
`use_poses`.

### Results (reconstruction.json, status.json)

- **Depth stats:** `depth_views_used`, `lidar_points_added`, `depth_loss_weight`, and
  `depth_scale_ratio` (DA3 path only: per-view median of LiDAR z / DA3 depth, plus median, min and
  max). Also `geometry`, `depth_source`, `capture`, and `gaussian_refinement.{depth_views,
  final_depth_loss, fit_views}`.
- **`evaluation`** (captures only): `holdout_psnr`, `holdout_ssim` (11x11 box window), the same two
  for the training views (`train_psnr`, `train_ssim`), and the median |render − LiDAR| depth
  residual. It also lists per-view rows and `windows`: time windows with PSNR and depth residual,
  so drift shows where the walk revisits a place. A warning is added when a later window's
  residual exceeds `SPATIAL_DRIFT_WARN_RATIO` times the first window's.
- **`compare.mp4`:** each held-out frame shown as photo | render | error heat map, 960 px wide at 2 fps.
- **`quality`:** `good`, `poor` or `unverified`, with `quality_reasons`, in both files. `poor`
  means the held-out PSNR is below `SPATIAL_MIN_HOLDOUT_PSNR`, drift was flagged, or the fit
  failed. The job still completes with every artifact, and its status message names the reasons.
- **LiDAR path outputs:** `cinematic.mp4` is a 1512x840 fly-through rendered from the fitted
  Gaussians along the smoothed ARKit path. `viewer_camera` comes from the fit cameras.

### Knobs

| Variable | Default | Meaning |
|---|---|---|
| `AUGUR_SYNC_TOLERANCE_MS` | 5 | Largest video↔pose↔depth time residual accepted. |
| `AUGUR_POSE_JUMP_M_S`, `AUGUR_POSE_JUMP_DEG_S` | 3, 360 | A step between poses faster than these is a tracking jump. |
| `AUGUR_MAX_ANGULAR_DEG_S` | 90 | Frames turning faster are skipped (blur, rolling shutter). |
| `AUGUR_FRAME_GAP_S` | 0.1 | Video pauses longer than this are recorded. |
| `AUGUR_CAPTURE_HOLDOUT_EVERY` | 10 | Every k-th chosen frame is held out (0 = none). |
| `SPATIAL_LIDAR_MAX_M` | 5 | LiDAR range treated as measured. |
| `SPATIAL_LIDAR_MIN_CONFIDENCE` | 2 | Lowest ARKit confidence level kept. |
| `SPATIAL_LIDAR_EDGE_FRAC` | 0.08 | Flying-pixel cut (3x3 spread / depth). |
| `SPATIAL_LIDAR_VOXEL_M` | 0.02 | Voxel size of the LiDAR seed and point cloud. |
| `SPATIAL_LIDAR_MAX_POINTS` | `gaussian_max_gaussians` (500k), capped by `max_points` | LiDAR points kept after voxelling. |
| `SPATIAL_DEPTH_LOSS_WEIGHT` | 0.5 | Weight of L1(1/rendered depth − 1/LiDAR depth), in 1/m. Not calibrated on a GPU yet. |
| `SPATIAL_MIN_HOLDOUT_PSNR` | 18 | Below this the quality is `poor`. |
| `SPATIAL_DRIFT_WINDOWS`, `SPATIAL_DRIFT_WARN_RATIO` | 6, 2 | Drift report windows and the warning ratio. |
| `SPATIAL_FLYTHROUGH_FRAMES` | 450 | Fly-through length (30 fps). |

The existing `SPATIAL_VRAM_GB`, `SPATIAL_REFINE_MAX_SIDE` and `SPATIAL_REFINE_MAX_GAUSSIANS` budget
the LiDAR fit the same way they budget the DA3 path. Fit targets now stay on the host as 8-bit RGB
and move to the GPU one per step on both paths.

### Limits

- A walk that never revisits a place hides VIO drift from every metric here. Only loop closure or
  ground truth could show it.
- Only the longest run between pose jumps is fitted. Fitting each run as its own sub-scene is not
  built yet.
- `smoothedSceneDepth` lags fast motion. The blur cut-off also limits how stale that depth gets.

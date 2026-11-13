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
is filtered over time, and the mesh is not used. The same filters apply to every seed depth frame.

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
| `seed_depth_urls`, `seed_depth_confidence_urls`, `seed_depth_extrinsics`, `seed_depth_intrinsics` | Every vetted depth frame of the capture (not only the fitted ones), minus those within 0.1 s of a held-out frame, each with its upright 3x4 OpenCV world-to-camera and upright depth K. About 0.6 MB of JSON for b55e9c11's 1400-1560 frames. |
| `densify`, `appearance`, `pose_refine`, `antialiased`, `sh_degree`, `depth_loss_weight`, `depth_loss_weight_end`, `eval_pose_steps` | LiDAR fit options, below. Unset means the env knob, then the built-in default. |

Capture job options: `geometry`, `fit_frames` (lidar, 3-1000, default 600; 300 is the fast option),
`optimization_steps` (lidar default max(6000, 20 per fit frame)), `max_points` (lidar default 2M), `frames` (da3,
3-100), `gaussian_render_max_side` (the fit size, default 960; lidar frames decode at this size),
`use_poses`, `seed_all_depth` (default true; `AUGUR_SEED_ALL_DEPTH=0` turns it off), and every LiDAR
fit option below.

### LiDAR fit options (worker.py `fit_options`, gaussian_refiner.py)

| Option (request / env) | What it does |
|---|---|
| `seed_all_depth` / `AUGUR_SEED_ALL_DEPTH` | Seed from every vetted depth map. Each passes `usable_depth`, is back-projected and fused into voxel means (`voxel_fuse`); past the point cap the voxel grows until the cloud fits, so coverage stays even (b55e9c11: 2 cm grows to 3.6 cm at 2M points). A voxel takes the median colour of the up to 3 fitted frames nearest in pose to the depth frame that first saw it, where it projects inside that frame and is not behind that frame's LiDAR depth (96% of voxels at 538 fit frames; the rest start grey). |
| `densify` / `SPATIAL_DENSIFY` | `"default"`: gsplat DefaultStrategy, stopped at the budget. `"mcmc"`: gsplat MCMCStrategy with the budget as its fixed `cap_max` (`SPATIAL_REFINE_MAX_GAUSSIANS`, else `hardware.gaussian_cap`: (VRAM GiB − 2) × 975k, 5.8M on the 8 GB card (measured 6.2 GB reserved, job 27f6ef91), or from a measured `bytes_per_gaussian`), plus the paper's opacity and scale regularisers. |
| `appearance` / `SPATIAL_APPEARANCE` | A per-view colour transform (3x3 + bias, identity start, lr 5e-3, pulled to identity with weight 0.1) applied to the render in training only. It absorbs auto-exposure and white-balance drift. |
| `pose_refine` / `SPATIAL_POSE_REFINE` | A per-view SE(3) nudge (`se3_exp`, zero start, lr 5e-4, from 10% of the steps, weight 0.1 toward zero) left-multiplied onto each world-to-camera. The fitted views are scored and flown with the refined cameras. |
| `antialiased` / `SPATIAL_ANTIALIASED` | gsplat `rasterize_mode="antialiased"` in training, scoring and the fly-through. |
| `sh_degree` / `SPATIAL_SH_DEGREE` | 0 or 1. Degree 1 adds view-dependent colour from 1/8 of the steps, written as Inria `f_rest_0..8` (scene.splat stays DC). Training evaluates SH with gsplat's own `spherical_harmonics` from a detached camera centre; letting pose gradients through the rasterizer's SH made each step 2.5x slower. |
| `depth_loss_weight`, `depth_loss_weight_end` / `SPATIAL_DEPTH_LOSS_WEIGHT`, `_END` | Inverse-depth L1 weight, cosine-decayed from the first to the second (equal = constant). |
| `eval_pose_steps` / `SPATIAL_EVAL_POSE_STEPS` | Test-time camera alignment of each held-out view: that many Adam steps on an SE(3) nudge and a colour transform at half resolution, the scene frozen. 0 = off. |
| LiDAR defaults (2026-11-09; `SPATIAL_LIDAR_FIT_FIXES=0` turns them off) | `lr_profile` "gsplat", `reg_per_visible` with `binary_reg` 0.1 and `flatten_reg` 0.1, `pose_gauge`, `holdout_pose_interp`, `affine_gauge`, `shuffle_views`, `k_center_fix`, `mcmc_reg_stop`, `detail_budget` 1.0, plus `da3_far`, `person_boxes`, `seed_people`, `detail_mesh`, a 1280 px fit (`hardware` FIT_SIDES) and 40 steps per frame. Corridor b55e9c11: colour-fit held-out 25.66 -> 27.06 dB, SSIM 0.778 -> 0.817 (job 27f6ef91 vs 5b72ef29), opaque thin surfaces, fit ~2.3x longer. Each is also a per-job option. |
| `flatten_floor` / `SPATIAL_FLATTEN_FLOOR` | 0.1 on the LiDAR path (since 2026-11-10; 0 elsewhere). Pull each drawn Gaussian's shortest/longest axis to this ratio instead of to 0: razor-thin discs turn into bright needles from new viewpoints. |
| `seed_discs`, `normal_reg` / `SPATIAL_SEED_DISCS`, `SPATIAL_NORMAL_REG` | On and 0.05 on the LiDAR path (since 2026-11-10; `SPATIAL_LIDAR_FIT_FIXES=0` reverts both and `flatten_floor`). Seed Gaussians start as discs lying in the local LiDAR surface (`orient_discs`), and a normal term keeps them there. Why: run a1b07998 had floor discs tilted a median 71 degrees from the floor and wall discs 52 degrees, which reads as broken, see-through walls from new viewpoints. Not yet scored on a held-out view: the fit A/B is pending. |
| `fog_carve` / `SPATIAL_FOG_CARVE` | On (since 2026-11-10). After the fit, `carve_fog` cleans `scene-splat.ply` against the LiDAR (`reconstruction.json` → `fog_carve`: counts per rule). Removed: Gaussians in measured free space (`fog_tol` 0.1 relative, at least `fog_min_views` 3 views); and, among Gaussians farther than `fog_off_surface_m` from every LiDAR seed point, those hidden behind a measured surface in 3 or more views and seen by none, and isolated floaters. Content the LiDAR could not measure (beyond 5 m, low confidence) is kept. |
| `fog_floor_m`, `fog_cap_m` / `SPATIAL_FOG_FLOOR_M`, `_CAP_M` | 0.03 and 0.10. The free-space tolerance is `fog_tol` x depth clipped to this range in metres. A purely relative 10% let fog sit up to 30 cm in front of a wall 3 m away (a1b07998: 46% of the fog was 15-50 cm off the surface). |
| `fog_off_surface_m` / `SPATIAL_FOG_OFF_SURFACE_M` | 0.15. How far from the LiDAR surface a Gaussian must be before the hidden and isolated rules may remove it. |
| `reseed_gaps` / `SPATIAL_RESEED_GAPS` | On. LiDAR seed points left with no Gaussian within 3 seed voxels after the cleanup come back as surface discs (`fog_carve.reseeded`). They are real measurements with their camera colour, but not photometrically optimised (`reseeded_note`). |
| `da3_far_agree` / `SPATIAL_DA3_FAR_AGREE` | On. Drop a DA3 far-depth point when 2 or more other views' depth measured free space through it (`far_contradicted`; `da3_far` rows report `contradicted_fraction`). |
| `wall_fill` / `SPATIAL_WALL_FILL` | On. SYNTHETIC. `wall_fill.py` finds vertical wall planes in the cleaned splat, inpaints the unobserved parts of each wall's texture (OpenCV Telea, a classical method, not a generative model) and writes them as discs on the wall plane to `scene-splat-wallfill.ply` (artifact `wallfill_synthetic`). Never merged into `scene-splat.ply`, which stays real capture. A hole stays open where 2 or more LiDAR views measured free space through it (door, window); holes are filled only within 0.5 m of observed wall. A pixel within 2 x a Gaussian's size counts as observed, so fill does not paint over real wall. A plane observed over less than 30% of its rectangle (`min_observed`) is skipped and counted in `skipped_weak_planes`; a plane that duplicates one already taken is skipped. `reconstruction.json` → `wall_fill`: planes, filled and skipped area. Self-check: `python -I local/test_fog_fill.py`. |
| `mcmc_dead_opacity` / `SPATIAL_MCMC_DEAD_OPACITY` | 0.005 (gsplat's). MCMC relocates Gaussians at or under it. Hidden Gaussians stall between 0.005 and the export cut 0.015 (1.4-1.65M of 5-5.8M per corridor fit); 0.02 relocates them to where error remains. |
| `eval_pose_tol` / `SPATIAL_EVAL_POSE_TOL` | Off (0). Stop a held-out view's alignment once 10 steps move no pose component more than this; changes the aligned score (`align_protocol` says so). |
| `exposure_knot_frames` / `SPATIAL_EXPOSURE_KNOT_FRAMES` | Off (0). Smooth per-frame exposure model over capture time; held-out gains interpolated from training frames (`gate_metric` says so). Auto-exposure moves sub-second, so only ~1 knot per training frame can predict it. |
| `prune_fraction`, `prune_at` / `SPATIAL_PRUNE_FRACTION`, `_AT` | Off (0). Prune and regrow (`compact.py`): at the MCMC refine step nearest `prune_at` x steps (default 0.6), score every Gaussian by its alpha-blending weight summed over all training views (one extra render + backward per view), and kill the lowest fraction. MCMC relocates them that same step (onto live Gaussians by opacity, or by remaining error with `detail_budget`), so the fit ends at the same cap. `gaussian_refinement.prune`: counts, score histogram, training-view PSNR before / right after the prune. |
| `prune_final` / `SPATIAL_PRUNE_FINAL` | Off (0). Drop that fraction of the exported Gaussians by the same score after the last step: a smaller `scene-splat.ply`, no regrow (`gaussian_refinement.prune_final`). |
| `compact_splat`, `compact_splat_sh` / `SPATIAL_COMPACT_SPLAT`, `_SH` | On (since 2026-11-09). Also write `scene.spz` (Niantic SPZ v2, gzip; read by the vendored GaussianSplats3D viewer): 24-bit positions (0.24 mm), 8-bit log-scale, rotation, opacity, colour and SH (SH dropped with `compact_splat_sh` false). Same world as `scene-splat.ply`, which stays the full-precision geometry. `reconstruction.json` → `compact_splat`: bytes, ratio, quantisation error. |

Not built: a depth-normal consistency term, and the ARKit mesh as a prior or seed. The mesh comes
from the same LiDAR that the all-depth seed already uses.

### Scoring

`evaluation.holdout_psnr` / `holdout_ssim` are raw: the ARKit camera and no colour fit. This is what
the quality gate uses: test-time fits cannot raise it, and it stays comparable with older runs.
`holdout_psnr_color` first fits a least-squares colour transform to the held-out photo (`fit_affine`,
the scene frozen). `holdout_psnr_aligned` / `holdout_ssim_aligned` also align the camera
(`eval_pose_steps`). The fitted views use their refined cameras, and `train_psnr_aligned` is
colour-fitted. On b55e9c11, raw versus colour-fitted differs by 3-4 dB: the walk's auto-exposure
drift is most of the raw error.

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
  means the raw held-out PSNR is below `SPATIAL_MIN_HOLDOUT_PSNR` or the fit failed. Drift is
  flagged only when the late residual is over `SPATIAL_DRIFT_WARN_RATIO` times the first window's
  AND over `SPATIAL_DRIFT_MIN_M`; it is listed in `quality_reasons` but does not make the quality
  `poor` on its own. The job still completes with every artifact, and its status message names
  the reasons.
- **LiDAR path outputs:** `cinematic.mp4` is a 1512x840 fly-through at `SPATIAL_FLYTHROUGH_HFOV_DEG`
  across. It follows the moving average of the fitted (refined) camera path, which is free space:
  the phone was there. It looks level along the smoothed direction of travel, or along the
  cameras' own view where the walker stood still. Every point is pushed `SPATIAL_FLYTHROUGH_CLEARANCE_M`
  clear of the LiDAR seed points (`clear_path`, a KD-tree). A frame is left out when its opaque
  share is under `SPATIAL_FLYTHROUGH_MIN_COVERAGE` and under 80% of the path's median (a quarter-size
  first pass measures it, so a sparse scene is not judged by a dense one's bar), or when over a
  fifth of it is nearer than the clearance. `flythrough` counts the frames, the skipped ones and the nudged ones.
  `viewer_camera` comes from the fit cameras. `timings_s` gives the seed, fit and fly-through
  seconds, and `evaluation.eval_s` the scoring time.
- **Walk cinematic (`cinematic_mode: "walk"`, per job; default `"follow"`, or `SPATIAL_CINEMATIC_MODE`):**
  instead of following the phone, the video walks a synthetic path (`walk_path` in worker.py), on both
  the LiDAR and the photo/Mentra paths. Path: a centripetal Catmull-Rom curve through the fitted camera
  centres taken every `SPATIAL_WALK_SPACING_M` (0.75 m; standing still adds no knots), never more than
  `SPATIAL_WALK_MAX_OFFSET_M` (0.25 m) from the real walk (free space: it cannot cut a wall at a corner),
  pushed `SPATIAL_FLYTHROUGH_CLEARANCE_M` clear of LiDAR points, at eye height (camera height smoothed over
  ~2 m: constant on a flat floor; +Y up). Motion: `cinematic_speed` m/s (default `SPATIAL_WALK_SPEED_M_S`,
  1.1), from rest to rest at `SPATIAL_WALK_ACCEL_M_S2` (0.5), slower only where the view would turn faster
  than `SPATIAL_WALK_MAX_YAW_DEG_S` (35 deg/s, planned at 85% of it) or the path bends tighter than
  1 m/s^2 sideways allows (a U-turn becomes a slow pivot); video length = path / speed, the speed scaled
  so it lasts 15-180 s. View: the path direction over the next `SPATIAL_WALK_LOOKAHEAD_M` (1.75 m), yaw rate
  limited (forward and backward limited passes averaged, then smoothed), pitch `SPATIAL_WALK_PITCH_DEG`
  (-5), no roll, `cinematic_hfov` degrees across (default `SPATIAL_WALK_HFOV_DEG`, 65). Coverage: on the
  quarter-size pass, frames whose opaque share is under `SPATIAL_WALK_MIN_COVERAGE` (0.9) turn toward
  where the capture camera looked there (only if that sees more), then zoom in toward the capture's HFOV
  (photo path: `SPATIAL_WALK_MIN_HFOV_DEG`, 45), both eased over ~1.5 s, yaw still rate limited.
  Same renderer as follow mode (supersample, floater clean, empty ends cut). `flythrough` records `mode`,
  `path_length_m`, `speed_m_s`, `duration_s`, `yaw_rate_max_deg_s`, `yaw_rate_p95_deg_s`, `eye_height_m`,
  `max_offset_m`, `first_frame` and `steer` (frames turned / zoomed, coverage p10 before and after).
  A capture that walked under 2 m falls back to follow mode.
- **`walk_path.json`** (walk mode; `artifacts.walk_path`): the walk as cameras for a web viewer.
  `schema` `augur.walk_path.v1`; world = reconstruction.json's (`extrinsic`, `scene.splat`), metres, +Y up;
  cameras in three.js convention (look down -Z, +Y up, +X right). Fields: `fps` (array rate, 10),
  `video_fps` (30), `aspect` (video width / height), `hfov_deg` (base), `path_length_m`, `speed_m_s`,
  `duration_s`, `eye_height_m`, and parallel arrays `t` (s), `position` ([x, y, z]), `quaternion`
  ([x, y, z, w], camera-to-world), `hfov` (degrees across the width; smaller where the walk zooms).
  Interpolate positions linearly and quaternions with slerp. The video starts at `flythrough.first_frame`
  of the walk (empty ends are cut). Written even when the render fails.
- **Level:** `up` is `[0, 1, 0]` in every export (scene.ply, scene-splat.ply, scene.splat,
  scene.glb, cameras, viewer_camera). `up_source` is `arkit_gravity` for jobs with ARKit cameras,
  which are untouched. Photo uploads have no gravity, so their world is turned by `level_rotation`
  (recorded as `level_rotation`, a 3x3): `camera_mean` when up comes from the mean camera up axis,
  or `floor_plane` when a RANSAC floor in the lowest quarter of scene.ply, below the cameras,
  refines it. Means, quaternions, normals, the GLB and the cameras turn together. On b55e9c11 the
  fitted floor is 0.14° from +Y. DA3 photo job 5920a6ff had up = −Y (DA3's OpenCV frame), so
  until now it opened upside down; levelling turns it 180°.

### Ablation on b55e9c11 (RTX 5060 Laptop, 8 GB; 2026-11-04)

Every 538-frame run below fits the same import (job 1f54c29e: 600 frames picked, 60 held out, 2
lost to the sharpness gate) and scores the same 60 held-out frames. PSNR/SSIM are held-out means.
"Aligned" adds a colour fit and 100 steps of test-time pose alignment. Fit and eval times are
minutes on the GPU; the import (4K HEVC decode, CPU) adds about 5.5 min. VRAM is the whole card's
nvidia-smi peak, of which about 2.3 GB is other processes.

| Run | Fit frames / steps | Settings | Raw PSNR / SSIM | Aligned PSNR / SSIM | Train PSNR | Depth res. held-out / train | Gaussians | Fit + eval min |
|---|---|---|---|---|---|---|---|---|
| v1 70cd0011 | 90 / 3000 | old: 500k seeds from fitted frames | 14.35 / 0.499 | – | 22.91 | 3.9 / 1.3 cm | 0.72M | ~5 total |
| v2 9f3b05b4 | 270 / 6000 | old, 2M seeds | 21.19 / 0.708 | – | 23.33 | 2.8 / 1.8 cm | 2.12M | 4.5 + 1 (3.4 GB) |
| A 434b8069 | 538 / 12000 | v2 settings | 21.97 / 0.726 | 23.37 / 0.741 | 22.83 | 2.9 / 2.3 cm | 2.13M | 10.9 + 1.9 |
| **D 5d479704** | 538 / 12000 | all-depth seeds, pose refine, antialiased, SH1, depth 2→0.2 | **22.07 / 0.720** | 23.60 / 0.743 | 23.05 | 2.8 / 2.0 cm | 1.88M | 11.2 + 6.8 |
| all on e8b21d8d | 538 / 12000 | D + appearance + MCMC (3M budget) | 21.44 / 0.740 | **25.40 / 0.769** | 22.67 | 3.0 / 2.5 cm | 2.96M | 24.2 + 10.7 (6.0 GB) |
| all on 1f54c29e | 538 / 12000 | same, before the SH fix | 21.42 / 0.740 | 25.40 / 0.769 | 22.68 | 2.9 / 2.6 cm | 2.96M | 34.8 + ~11 |
| 1000 29fb7a2b | 892 / 20000 | D | 22.31 / 0.733 | 24.08 / 0.755 | 23.46 | 3.0 / 2.6 cm | 1.96M | 18.7 + 11.4 (6.0 GB) |

What it shows:
- **More frames is the big win.** v2's settings at 538 frames instead of 270 add 0.8 dB raw. 892
  frames add another 0.24 dB over D for 67% more fit time.
- **D against A** is a tie on raw PSNR/SSIM (+0.1 dB, −0.006) at the same time, with a lower depth
  residual and fewer empty fly-through frames (48 against 59 of 450). With all-depth seeds the
  holes of v1 are gone in both. Its parts were not ablated one by one.
- **Appearance + MCMC** give the best aligned scores (+1.8 dB) and SSIM, but lose 0.6 dB raw
  and double the fit time. The appearance model takes each view's exposure out of the scene, so a
  held-out photo's own exposure no longer matches. The result is smoother and exposure-consistent.
  The user preferred this look (1f54c29e), so it is the default; D's settings are the faster
  option.
- SH1 with pose refinement inside gsplat's rasterizer made each step 2.5x slower (pose gradients
  through every Gaussian's SH). The detached-centre evaluation fixed that (24 against 35 min).
- `eval_pose_steps` 100 costs 5-10 min per run and only moves the aligned score.

**Defaults now (user's choice, the 1f54c29e look):** `fit_frames` 600, `optimization_steps`
max(6000, 20 per frame) = 12000, every option in the "all on" row (MCMC, appearance, pose refine,
antialiased, SH1, depth 2→0.2, all-depth seeds, 2M seed points) and `eval_pose_steps` 100. On this
2-min capture that is about 5.5 min of import, 24 min of fit, 11 min of scoring and 1 min of the
rest: **~40 min wall** for one job. Faster, raw-PSNR-best: `{"densify": "default", "appearance":
false, "eval_pose_steps": 0}` (D: ~11 min fit, ~19 min wall). Fast: add `"fit_frames": 300`
(~5 min fit). More frames: `{"fit_frames": 1000}` (+0.24 dB with D's options, ~19 min fit with them;
not run with the defaults).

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
| `SPATIAL_LIDAR_VOXEL_M` | hardware profile: 0.02 on today's box (finer with more RAM and VRAM) | Voxel size of the LiDAR seed and point cloud. |
| `SPATIAL_LIDAR_MAX_POINTS` | hardware profile: 2,000,000 on today's box (2M x RAM / 12 GiB, at most 70% of the Gaussian cap), capped by the request's `max_points` (the importer sends the same) | LiDAR seed points after voxel fusion; past it the voxel grows. |
| `SPATIAL_DEPTH_LOSS_WEIGHT`, `_END` | 2.0 → 0.2 on the LiDAR path (cosine); 0.5 on the DA3 path | Weight of L1(1/rendered depth − 1/LiDAR depth), in 1/m. |
| `SPATIAL_DENSIFY`, `SPATIAL_APPEARANCE`, `SPATIAL_POSE_REFINE`, `SPATIAL_ANTIALIASED`, `SPATIAL_SH_DEGREE` | mcmc, on, on, on, 1 | LiDAR fit options (above). |
| `SPATIAL_EVAL_POSE_STEPS` | 100 | Test-time pose steps per held-out view (7-11 min a run on b55e9c11; 0 = off). |
| `SPATIAL_EVAL_TRAIN_VIEWS` | 100 | Fitted views scored, evenly spaced. All held-out views are always scored. |
| `SPATIAL_DRIFT_MIN_M` | 0.05 | A drift warning also needs the late window's residual above this. |
| `SPATIAL_FLYTHROUGH_HFOV_DEG`, `_CLEARANCE_M`, `_MIN_COVERAGE` | 75, 0.3, 0.85 | Fly-through field of view, clearance from measured surfaces, and the opaque share a frame needs. |
| `SPATIAL_FLYTHROUGH_FRAMES`, `SPATIAL_FLYTHROUGH_MAX_OFFSET_M` | 450, 0.15 | Shortest fly-through (frames at 30 fps); longer captures get ~1.5 frames per fitted camera, up to 1800. The smoothed path stays within the offset of the real camera path. Only empty runs at the start and end are cut; iPhone fly-throughs follow where the phone looked, no wider than its field of view. |
| `AUGUR_FIT_FRAMES`, `AUGUR_MIN_FIT_STEPS` | 600, 6000 | Default `fit_frames` of a LiDAR capture job; `optimization_steps` defaults to max(6000, 40 per frame). |
| `AUGUR_FRAME_PICK`, `AUGUR_FIT_FPS`, `AUGUR_TIME_FIT_CAP` | time, 4, hardware profile (1000 on 12 GiB of RAM) | Job options `frame_pick` (`"pose"`: farthest-point; `"time"`: the sharpest frame in each 1/`fit_fps` s slot, slots widened so at most `fit_frames` come back, default the cap) and `fit_fps` (0.5-15). Time picking steps 40 per picked frame. The cap is RAM (frames sit on the host at the fit size); the spatial timeout grows with the planned work (`hardware.spatial_timeout_s`, ~2.9 s of fit and scoring per picked frame, x1.5, at least 60 min). |
| `AUGUR_MAX_BLUR_DEG`, `AUGUR_BLUR_NEIGHBOUR_RATIO` | 0.15, 2 | Gyro smear cut: both must be exceeded. |
| `AUGUR_MIN_SHARPNESS_RATIO` | 0.6 | A pick softer than this times its ±0.5 s neighbours is dropped. |
| `AUGUR_MIN_VIEW_SEP` | 0.01 | Near-duplicate cut for frame picking (m; 1 rad of view direction counts as 1 m). |
| `AUGUR_SEED_ALL_DEPTH` | 1 | Seed from all vetted depth frames (`seed_all_depth` per job). |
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

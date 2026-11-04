# Ground-truth end-to-end suite

Proves the iOS capture → 3D Gaussian world pipeline against known answers. Each scenario renders a
synthetic capture of a scene whose geometry, appearance and camera path are known exactly, in the
byte layout of a real Sixthsense run. The suite pushes it through a running Augur server and scores
the result in metres and dB.

| File | What it does |
|---|---|
| `make_synthetic_capture.py` | Ray casts (numpy only) two textured rooms, a corridor and furniture along a handheld ARKit trajectory. Writes `<RUN_ID>.zip` (HEVC, depth/confidence PNGs, pose/frame/depth/IMU records, mesh, audio) and `ground_truth.json`. |
| `run_suite.py` | Generates (cached), uploads, checks the capture summary, creates the spatial job, checks the importer's chosen frames and cameras, waits, scores, prints a table, writes `report.json`, and exits 1 on any miss. |
| `test_make_synthetic_capture.py` | CPU-only self-check that the generator agrees with its own ground truth and with the real run's structure. Takes about 15 s. |

## Run it

Everything runs in the augur container's DA3 venv, which has numpy, Pillow, ffmpeg with libx265, and
gsplat. Until the image is rebuilt with this folder, copy it in first:

```bash
docker compose -f local/docker-compose.yml cp local/e2e augur:/app/local/e2e
# generator self-check (no server, no GPU)
docker compose -f local/docker-compose.yml exec augur /mnt/models/venv/bin/python local/e2e/test_make_synthetic_capture.py
# importer only: upload and check the summary, no GPU job
docker compose -f local/docker-compose.yml exec augur /mnt/models/venv/bin/python local/e2e/run_suite.py --scenario all --summary-only
# the GPU suite: the smoke test first, then everything
docker compose -f local/docker-compose.yml exec augur /mnt/models/venv/bin/python local/e2e/run_suite.py --scenario upright_small
docker compose -f local/docker-compose.yml exec augur /mnt/models/venv/bin/python local/e2e/run_suite.py --scenario all
```

The run uses the server's own `local/capture_import.py` and `spatial/service/worker.py`, so restart
the server after code changes. Flags:
- `--base-url` (default `http://127.0.0.1:8787`, or `$AUGUR_URL`);
- `--key` (default `$AUGUR_API_KEY`);
- `--out` (default `/tmp/augur-e2e`, which holds the captures, their ground truth and `report.json`);
- `--timeout` (seconds per job, default 7200);
- `--regenerate`.

Captures are cached per scenario and rebuilt when their knobs change. Generating them is CPU-only:
upright_small takes about 10 s and corridor_walk about 45 s on an idle box. A scenario list such as
`--scenario pose_jump,depth_noise` also works.

## What is measured

The world is ARKit's: metres, +Y up, origin where tracking started. Cameras are ARKit
camera-to-world in the sensor-landscape layout. `ground_truth.json` → `conventions` spells this out.
No alignment is ever fitted: ARKit poses are metric, so a reconstruction that is scaled, tilted or
shifted is wrong, not "equivalent".

1. **Summary.** Every field of `PUT /captures` → `summary` must equal the truth: run id,
   duration, segments, frames, size, rotation, poses, posed frames, depth and IMU counts, streams,
   and an empty `problems` list.
2. **Importer.** These checks read the job response, `request.json` and the input images.
   - `bad_inputs`: no input frame was dropped by the writer, had limited or relocalizing tracking,
     or had an ARKit pose that drifted more than 5 cm or 1°.
   - `blurred_inputs`: no input frame is smeared by more than 3 px.
   - `input_colour_err`: each input image, projected through its own `request.json` camera, shows
     the true colour of the ground-truth points seen from that frame. This is the worst median
     |RGB| error over the inputs; a turned, transposed or off-by-one camera scores 40 or more.
   - `inputs_upright`: the share of inputs whose camera's image-down axis points down in the world.
3. **Appearance.** `holdout_psnr` (mean) and `holdout_view_psnr` (worst view) come from
   `reconstruction.json` → `evaluation`, the job's own held-out frames. Without that block, the
   suite renders ground-truth images of 8 unseen frames and scores `scene-splat.ply` with
   `gaussian_refiner.evaluate_views`, which needs gsplat on CUDA.
4. **Geometry** (`scene.ply`, no alignment).
   - `acc_median_m` and `acc_p90_m`: the exact distance from reconstructed points to the true
     rectangles.
   - `recall_5cm`: the share of true surface points, seen by fitted frames within 5 m, that have a
     reconstructed point within 5 cm.
   - `precision_5cm` is reported but not gated.
5. **Cameras** (`reconstruction.json` → `extrinsic`, the fitted views).
   - `cam_center_err_m`: the median error of the camera centres.
   - `scale_err`: the spread of the camera centres against the truth.
   - `up_err_deg`: the tilt of the reconstructed world, from a rotation fitted to the camera
     offsets and view directions. These are independent of how the images were turned.

## Scenarios

| Scenario | Stresses | Notes |
|---|---|---|
| `upright_small` | Nothing. This is the nominal baseline: landscape (rotation 0), one segment, 4 s. | Smoke test: `fit_frames` 40 and 1000 steps, a few GPU minutes. |
| `rotated90_segments` | Portrait (rotation 90) over three segments: per-segment PTS, and the frame id each new segment skips. | 10 s loop around room A. |
| `dropped_and_limited` | Rotation 270, six frames dropped by the writer (PTS gaps), 0.7 s initializing with frozen translation, and 0.5 s excessiveMotion with an 8 cm wander. | Walks into the corridor. |
| `pose_jump` | VIO drifts 0.6 m and 6° over 3 s while still reporting normal tracking, then 0.6 s of relocalizing, then a snap back at the start of segment 2. | Only the post-jump run is trustworthy. A correct importer fits only that run. |
| `depth_noise` | LiDAR noise (1 cm + 1 %), 6 % holes, and flying pixels at depth edges, near furniture. | Geometry bars are slightly looser. |
| `corridor_walk` | Closest to the real run: portrait, 5 segments (4 full plus a short tail), 1.3 s initializing, drops, four hand-shake blur bursts, 0.3 ms timestamp jitter, 21 m from room to corridor to room. | The real capture's DA3 path collapsed here (17 dB on view 0, 5-12 dB elsewhere). |

Every scenario also has ARKit-like focus breathing (fx ±0.4 %), an off-centre principal point,
depth confidence that falls with range, depth beyond 10 m written as 0, and frame 0 missing from
the video, as in the real run.

## Thresholds

All bars live in `THRESHOLDS` at the top of `run_suite.py`, each with the reason for its value.
Defaults:
- `bad_inputs` 0, `blurred_inputs` 0;
- `input_colour_err` ≤ 15, `inputs_upright` = 1;
- `holdout_psnr` ≥ 20 dB, worst view ≥ 15 dB;
- `acc_median` ≤ 3 cm, `acc_p90` ≤ 8 cm, `recall_5cm` ≥ 0.6;
- `cam_center_err` ≤ 5 cm, `scale_err` ≤ 2 %, `up_err` ≤ 2°.

`depth_noise` and `corridor_walk` relax a few of them. The values come from reasoning about the
synthetic scene, not from GPU runs. Tighten them against the first green run.

## Adding a scenario

1. Add an entry to `SCENARIOS` in `make_synthetic_capture.py`.
   - `path` rows are `(x, z, yaw°, pitch°)` waypoints inside the floor plan (room A x ±2.5,
     z −4..2; corridor x ±0.7, z −10..−4; room B x ±3, z −15..−10; camera ~1.35 m above the floor).
   - Knobs: `rotation` 0/90/180/270, `duration`, `segment` (s), `size`, `dropped` (count),
     `limited` ((start s, length s, ARKit reason) …; `initializing` freezes translation, any other
     reason wanders), `jump` (`segment`, `ramp`, `move`, `yaw`, `relocalizing`), `blur` (shake
     bursts), `depth_noise` (`sigma`, `rel`, `holes`, `flying`), `jitter_ms`.
   - Keep the walk under ~1.5 m/s and 90°/s outside blur bursts, or the importer will rightly treat
     the motion as jumps or blur.
2. If needed, add job options to `JOBS` and threshold overrides to `THRESHOLDS` in `run_suite.py`.
3. Check the walk with `make_synthetic_capture.py --scenario <name> --out /tmp/x` and then
   `--summary-only`.

## Known limits

- The scene is unlit and view-independent, with no specular surfaces or exposure changes. This
  makes it easier than a real room.
- The written `mesh.ply` is the exact geometry. A pipeline that reads it gets an easy ride.
- The IMU is a kinematic stub, because Augur only counts its lines.
- `sync.json` is not written. The app only writes it for two-device Lockstep sessions, and the real
  single-phone run has none.

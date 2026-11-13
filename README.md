# Augur

Augur is Sixth Sense Labs' local GPU job server. It runs on one consumer card: RTX 5060 8 GB, or RTX 3080 10/12 GB. It turns captures and prompts into 3D Gaussian worlds, camera-move videos, panoramas and 3D objects. The Sixthsense backend calls it through its `augur` queue (see SextusSensus/backend, `docker-compose.augur.yml`).

## What it is for: humanoid robot training data

Every capture Augur processes becomes training data for humanoid robots: world models, VLA policies, and sim scenes for evaluation. A good-looking render is not the goal. Geometry, scale and timing that a robot can learn from are.

Capture sources:

| Source | What it gives | Role |
|---|---|---|
| iPhone capture app (`capture-app-ios`, run zips with `run.json`) | 4K video, ARKit 6-DoF poses, LiDAR depth, IMU | Third-person view; metric, gravity-aligned scene geometry and camera track |
| Mentra Live glasses (`mentra-glasses-<stamp>.zip`, `manifest.json` source `mentra-live`) | First-person JPEGs (~1 fps), 2D hand joints (~8 Hz), YOLO detections | What the worker sees and does with their hands. Its `poses.jsonl` is a placeholder (fixed position, yaw only): never use it as geometry |
| Modulus mobile app world scans | Format not yet documented | Scene scans for robotics; add an importer when a sample arrives |

Rules for anything that touches capture outputs:

- Keep metric units (metres) and record the world "up" direction. Never rescale or re-orient a real capture without saving the transform.
- Keep one world frame per session, and per-sample timestamps, so views from different devices can be lined up and actions computed.
- Keep provenance with every output: capture id, device, source app, and which frames were fitted or held out.
- Generative engines (FrameCrafter, Qwen-Image panoramas, WorldGen, FLUX/TRELLIS objects) produce synthetic data. Label it synthetic; never mix it into real-capture ground truth.
- Report measured quality (held-out PSNR/SSIM, pose and depth sync), not only renders.

Planned: align Mentra frames into the iPhone LiDAR world (metric head poses), lift hands and detections to 3D, and export sessions as LeRobot v3 episodes.

## Quick start

From the repo root:

```bash
cp local/.env.example local/.env      # AUGUR_API_KEY is optional; empty = open, host-only port
docker compose -f local/docker-compose.yml up -d --build
```

Open **http://localhost:8787/** for the dashboard. It shows GPU status, the job queue, results and worker logs, and has an iOS capture uploader.

Each engine's venv and weights live on the `augur-mnt` volume. Install an engine once by running its bootstrap script inside the container:

```bash
docker compose -f local/docker-compose.yml exec -e HF_HOME=/mnt/models/huggingface augur \
  bash spatial/scripts/worker-bootstrap.sh
```

In Git Bash on Windows, prefix that command with `MSYS_NO_PATHCONV=1`. Without it, Git Bash rewrites `/mnt/...` into a Windows path, and the weights land outside the volume.

Verified on an RTX 5060 Laptop (8 GB): a 2-view spatial job peaks at 6.8 GiB of GPU memory, including the Windows desktop's share, and produces the PLY, splat, GLB and cinematic.

`local/README.md` covers:
- the hardware table (VRAM and RAM per job kind);
- every engine's bootstrap;
- the HTTP API;
- the iOS capture bundle format.

## Layout

| Path | What |
|---|---|
| `local/` | Job server (stdlib Python), dashboard, iOS capture importer, Docker image and compose, self-test (`python -I local/test_server.py`) |
| `spatial/` | Photos or captures to 3D Gaussian world (Depth Anything 3 + gsplat), camera-move video (FrameCrafter / Wan2.1) |
| `worldbuilder/` | Text to 360° panorama (Qwen-Image), panorama to 3D world (WorldGen), text/image to 3D object (FLUX + TRELLIS.2) |
| `worldmodel/` | CPU physical world model behind `POST /decide` (trained artifacts not included) |

Every worker picks a low-VRAM profile on 8–12 GB cards automatically. On cloud-size cards it keeps the original behavior.

## Floaters: the fit's surface lock

For LiDAR captures, the fit keeps no Gaussian more than 10 cm from its seed points: the LiDAR cloud plus the depth-estimated far seeds (`da3_far`). Gaussians that drift off are moved back onto the surface during the fit and cut at export (`surface_lock_m`, default 0.1 for LiDAR captures since 2026-11-12; set 0 to turn it off). Glasses-only and photo-only fits keep it off.

Measured on one corridor scan (b55e9c11), against the same fit without the lock:

| | Without | With the lock | Lock on the LiDAR alone (`da3_far` off) |
|---|---|---|---|
| Held-out PSNR / SSIM | 22.60 / 0.799 | 22.70 / 0.797 | 22.19 / 0.789 |
| Visible weight more than 15 cm off the LiDAR | 10.1 % | 6.3 % | 0 % |
| Visible weight more than 50 cm off the LiDAR | 5.5 % | 3.3 % | 0 % |
| K1 walks the recorded route | yes | yes | yes |

Paired over the same 45 held-out views, the lock changes held-out PSNR by +0.10 +- 0.40 dB and the LiDAR-only lock by -0.41 +- 0.78 dB: both within noise. Every off-LiDAR number in this section is measured the same way, with `spatial/scripts/score_pair.py`: 300,000 Gaussians sampled per fit, their distance to the capture's own LiDAR, weighted by opacity and footprint; the held-out differences come from the same script, paired view by view. An earlier measurement with a different sample and reference read about half a point lower (5.7 % against 6.3 % for the lock), so compare numbers within one method only.

The LiDAR-only lock has no fog off the LiDAR at all, but everything past the LiDAR's range (about 5 m) is gone and renders black. It stays an option.

A second scan (8efde667, same settings, fits 49b5e579 and 0d9c799a) confirms the fog cut: weight more than 15 cm off the LiDAR fell from 7.3 % to 3.1 % with the lock, more than 50 cm from 3.4 % to 1.8 %. Held-out PSNR / SSIM went from 22.92 / 0.807 to 22.75 / 0.807. Paired over the same 88 held-out views that is -0.17 +- 0.22 dB, within noise; after the per-view pose and colour fit it is -0.39 +- 0.23 dB, a small real cost. On this scan the fit without the lock left a floater about 12 x 12 cm and up to 13 cm tall on the floor that blocked the recorded route for K1 (100 of 118 waypoints skipped, 16.6 m walked); with the lock the route is open (21 skipped, 52.9 m). The lock is confirmed on these two scans only (b55e9c11 and 8efde667), both indoor LiDAR walks.

Capping every Gaussian at 10 cm as well (`max_gaussian_m` 0.1, on b55e9c11) cost 1.7 dB held-out and left more black in off-path views, so it is not a default. K1 also fell on that fit before 2026-11-12; the cause was floor holes in the robot simulator, fixed since (see Robot tasks).

## World cleaner

`spatial/service/world_clean.py` cleans a finished spatial job on the CPU. It writes new files into `<job>/clean/` and never overwrites what the fit made:

| File | What | Real or synthetic |
|---|---|---|
| `scene-splat-clean.ply`, `scene-clean.spz` | The fitted splat with Gaussians removed only: LiDAR free space, floaters in the air, streaks across depth edges, spots in front of flat walls and ceilings. Two rules are off by default because they removed real surface and lowered held-out PSNR: Gaussians inside walls (-1.0 dB on a1b07998; `--remove-inside-walls`) and dark blotches seen only edge-on (-0.16 to -0.19 dB on three fits; `--remove-edge-on`) | Real |
| `scene-splat-clean-walls.ply` (and `scene-clean.spz`, built from it) | The clean splat with photo surfaces: on wall planes the LiDAR measured, flat discs every 1.5 cm, coloured from the training photos that see them (blended; no inpainting). The same is done for floors and ceilings. The fit's Gaussians are kept by default (`--photo-walls add`): a disc on every measured cell. `gaps` places discs only where no flat Gaussian of the fit covers the cell, set 4 cm behind the surface; `hybrid` and `replace` also drop the fit's edge-on or all surface Gaussians next to a disc; `off` skips the step. On 01c71bab, held-out on the capture path: 22.25 dB without, 21.45 gaps, 21.35 add, 20.86 hybrid, 20.36 replace; off-path views show closed surfaces with all of them | Real |
| `scene-detail-clean.ply`, `.glb` | The detail mesh without loose or floating pieces and spikes, with trimmed borders, floors, walls and ceilings snapped flat (at most 1.5 cm), holes up to 25 cm closed (counted) | Real (hole fill counted in the report) |
| `scene-detail-points-clean.ply`, `scene-points-clean-web.ply` | Dense cloud; each point's `source` is 0 LiDAR, 1 Gaussian centre, 2 mesh sample | Real |
| `scene-splat-clean-wallfill.ply`, `scene-clean-fill.spz`, `scene-detail-clean-wallfill.ply` | Wall, ceiling and floor holes filled only where LiDAR points lie on that surface and the splat has none (never where the LiDAR measured nothing or saw through; those areas stay empty and are counted as `unconfirmed_m2`). Position is measured; colour is classical inpainting | **Synthetic** |
| `clean_report.json`, `clean_status.json` | What every pass did, with before / after measurements | — |

```bash
CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I spatial/service/world_clean.py /data/local/spatial-jobs/<job id>
CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I spatial/service/clean_check.py /data/local/spatial-jobs/<job id> /data/local/spatial-jobs/<job id>/clean <out dir>
```

`clean_check.py` scores the original and the clean splat on the held-out photos (CPU renders) and draws them side by side. The dashboard labels cleaned worlds (`cleaned` on the card, CLEANED / ORIGINAL in the viewer) and shows the synthetic fill as an overlay you can switch off.

## Robot tasks from prompts (synthetic datasets)

A prompt such as "pick up the box on the table and put it on the counter" becomes a simulated robot episode in a scanned world, and episodes collect into a LeRobot v3.0 dataset with the prompt as each episode's task. The data is **synthetic**: the robot, its policy and any props and objects are simulated, only the world is a real scan.

1. Claude (in chat) turns the prompt into a plan: the robot, the scan, objects and props to add, and steps (`go`, `face`, `pick`, `place`, `release`, `grip`, `wait`). Places are named in the scan with `spatial/service/places.py`; `route_start` and `route_end` come from the capture's own walk.
2. `spatial/service/robot_task.py` runs the plan on the robot simulator (`robot_sim.py`):
   - walking is the robot's own walking policy, steered by A* over the scan;
   - T2 reaches with damped least-squares IK and gravity compensation on its arm, while its walking policy keeps balancing;
   - the grippers close and open.
3. `spatial/service/robot_camera.py` renders the robot's-eye video from the scan's Gaussian splat. It runs on the GPU only between fits (it takes the same GPU lock), so the video can arrive later than the episode.
4. `spatial/service/robot_dataset.py` writes the dataset. The provenance in `meta/augur_provenance.json` covers the prompt, the plan and who wrote it, the result of every step, the objects and props, the scan, and the robot licences.

```bash
CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python spatial/service/robot_dataset.py add /data/local/robot-datasets/<name> \
    --prompt "..." --plan plan.json            # simulate, start the video render, rebuild the dataset
CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_robot_task.py   # self-check (~3 min)
```

What the robots can do, measured in the simulator:
- **T2** picks a 200 g box off a table and sets it down on another one. The box was placed 3 mm from its target.
- **G1, H1 and H1-2** walk, carry a handed-over object and release it. G1 and H1-2 have arm joints, taken from Unitree's full models. The walking policy still commands only the legs; the arms hold the walking pose until a task moves them. H1-2 can point a gripper down at table height only beside its hips (an IK sweep; no simulated pick yet). G1 cannot point a gripper down at table height (its wrist only rolls), and H1 keeps a rigid upper body, so for both `pick` fails with that reason rather than faking it.
- **Tien Kung 2 Lite** (X-Humanoid's open humanoid, with TienKung-Lab's walking policy) walks and carries a handed-over 200 g box in either hand; a 1 kg box slid out. Its arms have no wrist, so it cannot point a gripper down at a table and has no `pick`.
- **Galbot S1 and Galbot One Golf** are wheeled humanoids. The base follows the commanded velocity through a scripted controller, not a learned policy: wheel traction is modelled as a force at the base. They use Galbot's own grippers and carried a 2 kg box at 0.5 m/s. Their 7-joint arms can reach a table-height object pointing down (an IK sweep, `ARMS` in `robot_sim.py`); `robot_task.py` does not drive them yet.
- Payload per robot (12 s carry at 0.5 m/s): T2 and both Galbots held 2 kg, the heaviest tried; G1, H1 and H1-2 held 1 kg and dropped 2 kg; Tien Kung held 0.2 kg.
- Augur's gripper (T2, G1, H1, H1-2, Tien Kung) opens 12 cm since 2026-11-12 (8 cm before): T2 and G1 carry a cup-sized box, 8.5 cm across and 0.3 kg. Episodes and Mentra claw exports from before then used 8 cm.
- The floor robots walk on is the scan's own geometry. Since 2026-11-12 a capture hole in scanned floor, or on the capture's walk, takes the height of measured floor within 60 cm, and each episode's outcome.json counts these cells under its path (`height_filled_path_cells`). Before, a hole sat at the fitted floor plane: on corridor b55e9c11 up to 7 cm off the real floor, enough to trip K1 on one fit (581865b3); other routes passed only because no hole lay under a foot.
- One dataset holds one robot.

## Licensing

- The GPU workers and the world model come from an upstream research codebase (XL-Prototype). That codebase has no license file, so this repo stays private until redistribution rights are confirmed.
- Some model weights are non-commercial: Depth Anything 3 Giant (CC BY-NC 4.0), DUSt3R (CC BY-NC-SA 4.0) and RMBG-2.0 (Bria).
- DINOv3 is gated under Meta's license.

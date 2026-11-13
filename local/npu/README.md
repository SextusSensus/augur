# Augur NPU service (AMD Ryzen AI, Windows host)

This service gives Augur person masks and object boxes from the AMD Phoenix NPU in the Ryzen 9 270.
- **Masks:** person masks cover the wearer's own hands and arms. Augur uses them to leave moving people and arms out of the 3D worlds it builds from Mentra glasses captures.
- **Boxes:** labelled object boxes for the robotics data.

Why it runs natively on Windows:
- Docker Desktop's WSL2 VM cannot see the NPU (there is no `/dev/accel` in WSL).
- So the service runs with the Ryzen AI conda python on Windows and binds to `127.0.0.1:8790`.
- The `augur-augur-1` container reaches it at `http://host.docker.internal:8790`. This was verified from inside the container.

| File | What |
|---|---|
| `npu_service.py` | stdlib HTTP server: `GET /health`, `POST /segment`, `POST /detect`; `--bench`, `--selftest` |
| `build_models.py` | Rebuilds `models/` (export, download, Quark INT8) |
| `start_npu_service.ps1` | Sets `RYZEN_AI_INSTALLATION_PATH` and starts the service in the foreground |
| `mentra_masks.py` | Offline CLI: masks + `detections.jsonl` + overlays + a measured hand check for a Mentra run (zip or folder) |
| `../npu_client.py` | stdlib client for the container; returns `None` when the service is off or slow |
| `../test_npu_client.py` | Self-check of the client against a fake server (`python -I local/test_npu_client.py`; also passes in the container's Python 3.10) |

## Setup (once)

1. Install Ryzen AI Software 1.7.1 at `C:\Program Files\RyzenAI\1.7.1` and create its conda env `ryzen-ai-1.7.1` (Python 3.12, onnxruntime-vitisai 1.23.3, AMD Quark 0.11).
   - The quicktest must pass: `RYZEN_AI_INSTALLATION_PATH` must be set, and it prints "Setting environment for PHX/HPT".
2. Install torchvision into that env. It is needed only to export the segmenter.
   - Use `--no-deps` so the env's torch 2.4.1 is left alone.
   - The command is in the code block after this list.
3. Rebuild the models.
   - Calibration uses 16 random frames from Mentra runs you name. These should not be the runs you evaluate on: here they came from `163656` and `163944`.
   - It takes about 35 minutes; AdaRound on the segmenter is about 26 of them.
   - It needs about 3 GB of free RAM. Quark holds every activation of every calibration frame in memory (about 130 MB per frame), so keep `--limit` small.
   - `--only seg|det` rebuilds one model.
   - **After every rebuild, re-run `mentra_masks.py` on a held-out run and compare the hand check**: INT8 has to be earned (see "Mask quality").

```powershell
$py = "$env:USERPROFILE\anaconda3\envs\ryzen-ai-1.7.1\python.exe"
& $py -m pip install --no-deps torchvision==0.19.1
$env:RYZEN_AI_INSTALLATION_PATH = 'C:\Program Files\RyzenAI\1.7.1\'
& $py local\npu\build_models.py --calib $env:USERPROFILE\Downloads\mentra-glasses-20261104-163656.zip `
                                --calib $env:USERPROFILE\Downloads\mentra-glasses-20261104-163944.zip
```

`models/` then holds the following files. All of them are git-ignored (`models/.gitignore`).
- `seg_fp32.onnx` and `seg_int8.onnx`.
- `det_fp32.onnx` and `det_int8.onnx`.
- `yolox_s.onnx`: the original release download.
- Quark's `quantized_info.csv`.
- `cache/`: the VitisAI partition reports.

## Run

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File local\npu\start_npu_service.ps1
```

- **Execution policy.** This machine's execution policy is undefined, which means Restricted, so `.\start_npu_service.ps1` alone is blocked. `-ExecutionPolicy Bypass` applies to that one process only and changes no setting.
- **Startup.**
  - The service binds the port first, so a second copy fails within about 2 s (`WinError 10048`). It does not use `SO_REUSEADDR`, which on Windows would let two copies share the port silently.
  - It then compiles the models placed on the NPU: about 40 s per model.
  - It prints one JSON line with the placement, providers and op split.
- **Stopping.** Ctrl+C stops it.
- **Environment variables.**

| Variable | Effect |
|---|---|
| `AUGUR_NPU_SEG_PROVIDER=npu\|cpu` | Segmenter placement. Default **npu**: the AdaRound int8 model matches fp32's hand recall. `cpu` runs the fp32 graph. |
| `AUGUR_NPU_DET_PROVIDER=npu\|cpu` | Detector placement. Default **npu**: 3x to 7x faster than fp32 on the CPU. |
| `AUGUR_NPU_FORCE_CPU=1` | Puts both models on the CPU, by choice |
| `AUGUR_NPU_PORT` | Port (default 8790) |
| `AUGUR_NPU_PYTHON` | A different python for the `.ps1` |
| `AUGUR_NPU_URL` | Client side: overrides `http://host.docker.internal:8790` |

**Autostart (not installed; do it yourself if you want it).** Pick one of these:
- **Task Scheduler.** Create a task with trigger "At log on" and "Run only when user is logged on". The NPU driver needs the user session.
  - Action: `powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "<repo>\local\npu\start_npu_service.ps1"`.
- **Startup folder.** Put a shortcut with that same command line in `shell:startup`.

### API

| Call | In | Out |
|---|---|---|
| `GET /health` | | Details below |
| `POST /segment` | JPEG body | PNG, frame size, 0/255. 255 = person, including the wearer's hands and arms. |
| `POST /detect` | JPEG body | Box JSON, details below |

`GET /health` returns `{"ok", "providers", "npu_device": "NPU Phoenix (firmware 1.5.5.391)", "fallback": bool, "models": {"seg"|"det": {"placement", "provider", "fallback", "file", "error", "ops": {"nodes", "npu_nodes", "cpu_nodes", "npu_share"} | null}}}`.

`POST /segment` also sets these headers:
- `X-NPU-Provider`.
- `X-NPU-Fallback`: `0` or `1`.
- `X-Mask-Fraction`.
- `X-Inference-Ms`.

`POST /detect` returns:
- `detections`: a list of `{className, classId, confidence, x, y, width, height}`. Boxes are in frame pixels and `x`, `y` are the top-left corner, like the phone's `detections.jsonl`.
- Also: `frameWidth`, `frameHeight`, `detector`, `provider`, `fallback`, `inferenceMs`.

Limits:
- Bodies over 20 MB get 413. An undecodable image gets 400.
- One request runs at a time (a global lock).
- There is no authentication: the port is bound to localhost only.

`"fallback": true` (top level, per model, and `X-NPU-Fallback: 1`) means a model **placed on the NPU could not get it**. Either the session failed, or the EP's fresh partition report shows 0 NPU ops: the EP stays "active" even when its compiler gives up. That model then runs fp32 on the CPU, and its answers are still valid.

A model placed on the CPU by choice is *not* a fallback.

## What runs where

Ryzen AI 1.7.1 requires a QDQ INT8 model for the Phoenix CNN target (`target X1`, `phoenix/4x4.xclbin`). Both models are quantized with AMD Quark `XINT8`: int8 weights and activations, power-of-two scales, cross-layer equalisation. The segmenter also gets **AdaRound**. The op counts below come from the VitisAI EP's own partition report (`models/cache/<name>/vitisai_ep_report.json`, also served by `/health`).

| Model | NPU ops | On the CPU |
|---|---|---|
| **Segmenter**: DeepLabV3-MobileNetV3-Large, torchvision `COCO_WITH_VOC_LABELS_V1`; input 1x3x360x640, output 21x23x40 logits | **686 / 706 (97.2%)**, in 2 NPU subgraphs | See below |
| **Detector**: YOLOX-S, Megvii 0.1.1rc0 release; input 1x12x320x320, outputs 3 head maps | **1143 / 1147 (99.7%)**, in 1 NPU subgraph | See below |

On the CPU, for the segmenter:
- The three dilated ASPP convs (dilation 12/24/36), which the NPU compiler rejects. They take about 33 ms per frame on an idle CPU and run as float on the CPU.
- 14 Q/DQ boundary ops.
- Resizing and normalising the frame to 640x360 (letterboxed if the frame is not 16:9).
- Upsampling the person-vs-rest logit margin to frame size, and thresholding it.

On the CPU, for the detector:
- 4 Q/DQ ops.
- Letterboxing to 640 and the Focus space-to-depth step (numpy).
- Grid/stride decoding and class-wise NMS (OpenCV).

The YOLOX graph is cut on purpose. With the release graph as it is, the Ryzen AI 1.7.1 compiler aborts (`std::out_of_range: invalid map<K, T> key`) and silently runs **0** ops on the NPU, which made it slower than the CPU. `build_models.py` therefore cuts off two parts and the service does them in numpy:
- The input Focus slicing.
- The output reshape/concat/transpose.

This is exact: the max difference from the full graph is 0.0.

## Benchmarks

The columns of the table below are:
- **Frame:** preprocess + inference + post-process, with JPEG decode and HTTP excluded.
- **Model:** `session.run` alone.

Numbers are p50 over 20 runs, measured on 2026-11-04/05 on 16 Mentra frames (1280x720), Ryzen 9 270.

The two load conditions:
- **CPU idle:** Augur's Docker stack up, little else.
- **CPU loaded:** Windows reported 97% CPU, with GPU Mentra jobs and a second service running.

| 1280x720 frame | Load | NPU int8: frame | NPU int8: model | CPU fp32: frame | CPU fp32: model |
|---|---|---|---|---|---|
| Segment | idle | 70 ms | 54 ms | 53 ms | 37 ms |
| Segment | loaded | 117 ms | 87 ms | 105 ms | 77 ms |
| Detect | idle | 41 ms | 22 ms | 117 ms | 96 ms |
| Detect | loaded | 63 ms | 28 ms | 258 ms | 207 ms |

The same int8 graphs on the CPU EP are slower still: segment 104 to 196 ms and detect 138 to 244 ms per model run.

HTTP round trip through `npu_client` from the host, both models on the NPU, p50 / p95, including JPEG upload, decode and PNG encode:

| Frame | `/segment` | `/detect` |
|---|---|---|
| 1280x720 | 96 / 119 ms | 61 / 72 ms |
| 1920x1080 | 122 / 136 ms | 67 / 84 ms |
| 540x960 (portrait) | 95 / 110 ms | 54 / 68 ms |

From inside `augur-augur-1` via `host.docker.internal` at 1280x720: `/segment` 98 ms and `/detect` 75 ms. So a 60-frame Mentra job spends about 10 s on masks plus boxes.

What the numbers mean:
- **Detection:** the NPU is the clear win. It is 4x faster (model, idle) to 7x faster (model, loaded) than fp32 on the CPU, and it barely slows down when the CPU is busy.
- **Segmentation:** the NPU path is not faster than the CPU, because the three ASPP convs it cannot take run on the CPU either way. What it buys is less CPU work per frame while Augur's own jobs use the CPU.

Reproduce with `python local\npu\npu_service.py --bench <jpegs>`.

## Mask quality on the two Mentra runs

Reproduce with `python local\npu\mentra_masks.py <run.zip>`; `--seg npu|cpu` picks the segmenter. It writes into `../augur-robotics-out/npu/<run>/`:
- `masks/`.
- `detections.jsonl`.
- `summary.json`, with per-frame stats and provenance.
- Three `overlay-*.png` files: the frame with the most hand joints, the frame with the worst joint recall, and the frame with the largest mask.

The outputs there come from the **default placement**: both models int8 on the NPU, segmenter with AdaRound.

The check:
- It uses the phone's Apple Vision hand joints (`hand_arm_poses.jsonl`, confidence 0.3 or higher, same `frameId`) as ground-truth points.
- It counts how many joints fall inside the mask (with an 8 px tolerance).
- This measures hands only. Arms and held objects are judged on the overlays.

Joint recall, with the number of frames with hands that got any joint masked:

| Run | Frames / with hands | NPU int8 AdaRound (default) | CPU fp32 | NPU int8, plain XINT8 (first build) |
|---|---|---|---|---|
| `164325` (fridge, bottle) | 24 / 8 | **0.88** (125/142), 8/8 frames | 0.87 (123/142), 8/8 | 0.73 (104/142), 7/8 |
| `163110` (coffee machine) | 142 / 51 | **0.88** (1270/1437), 51/51 frames | 0.89 (1273/1437), 51/51 | 0.68 (970/1437), 43/51 |

Agreement with fp32:
- **Masks (mean IoU against fp32):**
  - AdaRound: 0.81 and 0.79.
  - Plain XINT8: 0.64 and 0.45.
  - Keeping only the head in float did not help plain XINT8 (recall 0.69/0.72), so the loss was in MobileNetV3's depthwise backbone, which AdaRound fixes.
- **Boxes:** the detector int8 finds 82% of fp32's boxes (same class, IoU 0.5 or higher): 72/85 and 849/1037. Most of the misses are near the 0.35 score threshold.

Median mask fraction:
- On frames with hands: 2.9% and 7.1%.
- On frames without: 0.6% and 0.0%.

What works:
- Whole forearms and hands, with watches, are masked from the frame edge to the fingertips.
  - Frames 3086, 940 and 12153 reach 42/42, 19/19 and 18/21 joints.
- The arm reaching into the fridge (12213) is masked from shoulder to hand.
- Small hands that plain XINT8 missed are now found:
  - Frame 310, a hand holding a phone: 21/21.
  - Frame 12273, a hand at the lower-left edge: 18/20.

Honest failure cases:
- **Fingertips at contact edges:**
  - Frame 2858: fingers pressed against the coffee machine's drip tray reach 3/21 joints.
  - Frame 12183: fingers wrapped around a bottle reach 10/21. The mask stops at the knuckles.
- **False positives on skin-toned, motion-blurred clutter.** In frame 3086, crackers and wood in a tray come out as person: about 8,000 px, 0.9% of the frame. Over-masking only drops room pixels from the fit, but these pixels must not be read as "person" labels.
- **Coarse edges.** The logits are 1/16 of the input, which is about 32 px at 1280x720, so edges are blobby. Dilate before using the masks (see the integration notes).
- **Held objects are not "person".** The bottle in 12213 and 12183 is masked only where the hand covers it. Use the boxes (`bottle`, `cup`, `cell phone`) for held objects.
- The masks are per frame, with no temporal smoothing.
- **Small sample.** These are two runs in one building, with a handful of frames each, so the numbers are a sanity check, not a benchmark.

## Limits

- **Segmenter training data.** It was trained on COCO images with the 20 VOC classes, from a third-person point of view. It has never been trained on egocentric forearms. "Person" is the only class used, so mannequins, people on posters and phone screens showing people also come out as person.
- **INT8 quality depends on calibration.** AdaRound was fit on 16 frames from two other runs in the same building. A new site, new lighting or the iPhone's third-person view needs the hand check re-run. `AUGUR_NPU_SEG_PROVIDER=cpu` is the fallback that needs no calibration.
- **Portrait frames are coarser.** A portrait frame (540x960) is letterboxed into the 640x360 input and fills only 202x360 of it. A second static 360x640 model would fix that.
- **YOLOX-S detects the 80 COCO classes.** It finds no tools or parts outside COCO. Its boxes are 2D only; lifting them to 3D is Augur's job (DA3 depth or LiDAR). The detector was not AdaRound-tuned; that would take about an hour of CPU.
- **Static shapes.** The NPU needs static shapes; any other input size means a new export and compile.
- **No authentication.** The service is bound to localhost only, and one request runs at a time.

## Licences

| Component | Licence |
|---|---|
| torchvision code and DeepLabV3-MobileNetV3 `COCO_WITH_VOC_LABELS_V1` weights | BSD-3-Clause. The weights were trained on COCO, whose images carry Flickr licences: the usual caveat for every COCO-trained model. |
| YOLOX code and `yolox_s.onnx` (Megvii-BaseDetection, release 0.1.1rc0) | Apache-2.0 |
| Ryzen AI Software, VitisAI EP and AMD Quark | AMD's EULA. Installed locally and not redistributed. |

There is no Ultralytics YOLO (AGPL) and there are no non-commercial weights. Note that the phone's own `detections.jsonl` comes from Ultralytics YOLO11m. `/detect` is a commercially licensed replacement for it.

## Integration proposal for the main thread

The main thread is already wiring this in:
- `local/npu_annotate.py`.
- `capture_import.npu_store` (writes to `captures/<id>/npu/`).
- `mask_urls` in `spatial/service/schema.py`.
- `read_masks`/`resize_mask` and the union with the moving-content masks in `worker.py`'s DA3 path.

That matches what this service was built for. Points to keep, or to check:

1. **Masks must not go into `files`.**
   - `server.write_inputs` turns every entry of `files` into an image URL, so it would become an extra view.
   - Store the masks next to the capture and pass `request["mask_urls"]`, aligned 1:1 with `image_urls`. For Mentra, that is the `picked` order in `mentra_import.spatial_inputs`.
   - This is what `npu_store` does.
2. **Alignment through the DA3 path.**
   - The masks follow `train` *after* the low-VRAM `index` subsampling reassigns `train`. Building `people` from `train` at the union point does this correctly.
   - DA3 keeps the whole field of view (the worker's own comment on `depths=`), so a nearest-neighbour resize from frame size to `prediction.depth.shape[1:]` is valid, with no crop.
   - Images and masks are both computed from the same upright JPEG, so there is no `depth_turns_cw` turn.
3. **Dilate the NPU masks before the union.** Logits at 1/16 resolution mean the masks come up short at fingertips.
   - Grow `people` by about 1.5 to 2% of the width before:
     - `trusted &= ~people`;
     - `moved |= people`.
   - The refiner's single `dilate` is too little.
   - Over-masking only drops pixels from the loss, and other views still see the room behind.
4. **Held objects and missed hands.**
   - Union in the `/detect` boxes of portable COCO classes (`bottle`, `cup`, `cell phone`, `book`, ...) that hold a measured hand joint (Mentra `hand_arm_poses`), or that are at least 30% widened person mask. Merely overlapping a person box is not enough: on Mentra 163110 that masked standing bottles, a vase, cups and a phone on a tripod (masked area 3.3% -> 9.4%).
   - For `person` boxes that touch the bottom edge of a frame, union in only the person mask grown by 2% of the width inside the box, not the whole box (`npu_annotate.mask_boxes`).
   - Boxes over-mask, which is acceptable for removal and not acceptable as ground-truth labels.
5. **The CPU fallback is not 10x slower.** On the CPU it costs about the same as the NPU for segmentation, and 3x to 7x more for detection; see "Benchmarks". Cap fallback jobs by measured time, not by an assumed 10x.
6. **Provenance (the README rules).** Keep in the capture report:
   - `npu.models` from `/health`: placement, provider, op split and file;
   - `fallback`;
   - the `detector` string;
   - the frame ids each mask and box belongs to.

   Keep the NPU boxes separate from the phone's YOLO11m `detections.jsonl`, under their own `detector` label. Neither is ground truth.
7. **Failure policy.**
   - `health()` once per job (2 s timeout), then `segment`/`detect` per frame (10 s timeouts).
   - Any `None` means geometric removal only for that frame. A job never fails because the NPU is off.
   - Report `npu_masked_views` and the person-pixel fraction next to the geometric `transient` numbers, so the effect is measured, not assumed.
8. **Next measurement.**
   - Fit the same Mentra run twice: geometric removal only, and geometric plus NPU masks.
   - Compare held-out PSNR/SSIM with the arm pixels excluded, and how many Gaussians remain where the arm was.
   - That shows whether the masks make the world cleaner, rather than relying on the overlays.

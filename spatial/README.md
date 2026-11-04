# Spatial Forge

Spatial Forge turns overlapping scene images into a navigable Gaussian world and a directed cinematic camera output. It is the visual world-building surface paired with the structured Physical World Model.

## Product flow

```text
overlapping scene images
    -> camera and depth recovery
    -> Gaussian scene initialization
    -> multi-view photometric optimization
    -> interactive native-Ply viewer
    -> camera-conditioned cinematic generation
    -> accepted views fused back into one spatial context
```

The local interface supports image upload, reconstruction progress, free Gaussian exploration, direct point-cloud inspection, cinematic playback, and artifact download. Cinematic mode is the default completed-job presentation; Explore remains available for spatial inspection.

## Quality design

The reconstruction path preserves anisotropic Gaussian scale, orientation, and opacity from initialization, then applies split, duplicate, and prune optimization against all observed cameras. Original-resolution photos can supervise the final fit while camera intrinsics are rescaled into native pixel coordinates. The web viewer loads the floating-point PLY representation directly to avoid the visible quantization of the compact legacy format.

Quality depends heavily on capture coverage. Eight or more overlapping views around a scene are the normal path. Wider baselines improve geometry, while consistent exposure and sharp source images improve appearance. Sparse inputs can still produce a preview, but unseen regions require generative completion and consistency checks before they are added to the world.

## Cost controls

- The API and job controller run on CPU.
- GPU workers are created only for reconstruction or cinematic generation.
- Workers use interruptible capacity and delete themselves after a terminal job.
- Warm model disks and caches remove repeated download and compilation costs.
- Camera/depth recovery is performed once and reused by cinematic generation.
- Low-resolution previews can validate a path before a higher-quality render.
- Gaussian count, fitting resolution, optimization steps, and generated-view count are explicit quality/cost controls.
- Artifacts live in object storage so the frontend does not hold an accelerator open.

The validated high-quality profile uses original image supervision up to 960 pixels on the long side, a 500,000-Gaussian optimization budget, and 3,000 fitting steps. Lower tiers can reduce these values for previews; higher settings should be promoted only after visual and reprojection checks.

## Run the interface locally

```powershell
cd spatial/frontend
npm install
npm run dev
```

Open `http://localhost:3000`. Configure the server-side environment with the Spatial API URL and API key. Secrets must remain outside source control.

## Service layout

- `service/controller.py`: authenticated reconstruction API and ephemeral worker launch.
- `service/worker.py`: camera/depth recovery, Gaussian packaging, and refinement orchestration.
- `service/gaussian_refiner.py`: multi-view photometric fitting, densification, and pruning.
- `service/framecrafter_worker.py`: camera-conditioned cinematic generation and reconstruction handoff.
- `frontend/app`: local upload, progress, Explore, Direct, and Cinematic experience.
- `scripts`: worker bootstrap, deployment, conversion, and test-data utilities.

## Shareable and hosted boundaries

The repository includes the controller, workers, optimization code, frontend, deployment definitions, and tests. It does not include hosted model weights, private scene data, production object storage, credentials, service-account keys, warm provider disks, GPU images, caches, quotas, or billing relationships.

Google Cloud and Nebius provide replaceable inference capacity. The source can run against compatible endpoints and storage. Exact parity with the existing hosted service also depends on separately provisioned model artifacts, cloud configuration, data rights, and provider accounts.

## Current boundary

Spatial Forge reconstructs captured space and generates camera-directed novel views. It does not yet claim unrestricted simulation of dynamic worlds or guaranteed completion of every unseen region. Generated views are kept separate until camera adherence and cross-view consistency checks accept them. The UI and artifacts clearly distinguish captured reconstruction from generated completion.

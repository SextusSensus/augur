# Infrastructure and pipeline

## Active architecture

1. The Cloud Run controller accepts a text prompt and creates a job record in Cloud Storage.
2. It creates one Spot `a2-ultragpu-1g` Compute Engine worker from `qwen-360-worker-v1`.
3. The worker mounts the persistent, read-only `qwen-360-models` disk.
4. Qwen-Image 20B and the Qwen 360 Diffusion LoRA load with Quanto INT8/BF16 precision.
5. Three native 2048x1024 panoramas are scored automatically.
6. The winner receives seam repair. Optional quality-gated tangent finishing produces an 8192x4096 presentation image without replacing the native output.
7. Outputs are stored in Cloud Storage and displayed in the built-in Three.js spherical viewer.
8. The worker deletes itself in every terminal path. A one-hour process timeout is the final billing guard.

## Persistent resources

- One 150 GB model disk containing Qwen-Image, Qwen 360 Diffusion, and its ready marker.
- One Cloud Storage bucket for job state and panorama outputs.
- Two Artifact Registry images: controller and panorama worker.
- One Cloud Run controller, which scales to zero.

## Refined 3DGS world build

The panorama-to-world path uses one ephemeral Spot A100 and the SPAG-4D + OmniRoam pipeline:

1. DA360 estimates seamless spherical depth from the accepted panorama.
2. SPAG-4D initializes a dense, source-anchored Gaussian scene at stride 1.
3. OmniRoam generates coherent forward, backward, left and right nearby trajectories.
4. Reliable novel views seed uncovered regions and refine geometry and appearance while preserving the source panorama.
5. Quality checks measure source-view fidelity and remaining hole coverage.
6. The refined PLY and navigation manifest are uploaded to Cloud Storage and loaded progressively in the browser viewer.

The worker is created per request and deletes itself on success, cancellation, timeout or failure. The persistent `hy-world-a100-models` disk stores only the active SPAG-4D/OmniRoam environment and weights; it does not incur GPU runtime charges.

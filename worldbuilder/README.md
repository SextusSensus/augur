# Aetheria Panorama Studio

This repository provides text-to-panorama generation followed by single-GPU panoramic depth estimation and overlapping-view 3D Gaussian reconstruction. Each heavy stage runs on an ephemeral GPU worker.

Pipeline: prompt -> native 2048x1024 candidates -> spherical-quality selection -> seam repair -> optional tangent 8K finishing -> 360 inspection -> spherical depth -> ten overlapping 110-degree reconstruction fields -> per-pixel radial alignment -> robust filtering -> Three.js-axis PLY -> navigable 3DGS viewer.

The retired HY-Pano, DiT360, WorldStereo, HY-World and local reconstruction paths are not part of this build. GPU workers are created per request and delete themselves after completion, cancellation, failure or timeout.

See `CLOUD_DEPLOYMENT.md` for deployment and `INFRASTRUCTURE_AND_PIPELINE.md` for the architecture.

See `QUALITY_ENHANCEMENT_PIPELINE.md` for the Scene Director, material and lighting knowledge, generation constraints, post-processing, and quality-gating design.

## Run locally

Start the local UI and its Google Cloud controller configuration with:

```powershell
.\run-local.ps1
```

Then open `http://127.0.0.1:3080/`. The local process uses Application Default Credentials from `gcloud auth application-default login` to create an ephemeral GPU worker. The underlying models must be deployed separately; Nebius is the intended hosted inference environment.

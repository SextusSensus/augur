# WorldGen panorama-to-3DGS

The world stage preserves Aetheria's Qwen 360 panorama generator and replaces all previous Gaussian reconstruction backends with one cloud path:

`approved 2:1 panorama -> DA-2 spherical RGB-D -> WorldGen native back-projection -> Three.js-axis PLY -> Aetheria 3DGS viewer`

Only the panorama reconstruction modules are loaded. WorldGen's FLUX text-to-panorama model is deliberately excluded because Qwen 360 already supplies the approved panorama.

## Cloud lifecycle

- Template: `worldgen-a100-v1`
- Persistent model disk: `worldgen-a100-models` (100 GB)
- Compute: one Spot A100 worker per request
- Timeout: one hour
- Shutdown: the worker deletes itself on success or failure
- Durable files: GCS `worlds/<job>-worldgen.ply` and its JSON manifest

The first job installs and caches DA-2, PyTorch, and the depth checkpoint. Later jobs reuse the persistent disk. SHARP is deliberately excluded: WorldGen labels that route experimental, and independently reconstructed perspective crops produced incoherent cross-view geometry in our tests. Verbose model logs go to `/var/log/aetheria-worldgen.log` instead of Compute Engine's startup scanner.

## Coherence and movement contract

The production result is one spherical RGB-D surface. Every rendered Gaussian comes from the same panorama and depth prediction, so the start view remains coherent and matches the panorama. Movement is deliberately bounded close to the capture origin because a single panorama contains no observations of surfaces hidden behind furniture, walls, or columns. Large room-scale movement requires additional generated or captured viewpoints plus a true multi-view reconstruction/optimization stage; increasing the splat count cannot invent that missing geometry.

The former ten-view SHARP merger was removed from production. It generated perspective views independently and merged them without shared camera optimization, which caused floating fragments, duplicated surfaces, and contradictory depth.
# Viewer compatibility

WorldGen's native Viser demo renders activated opacity values directly from
memory. Standard 3DGS PLY viewers expect the `opacity` property to contain a
pre-sigmoid logit. The production worker therefore clips and converts alpha
with `log(alpha / (1 - alpha))`, and removes Gaussians below the configured
confidence threshold before upload. This avoids the foggy, over-opaque output
caused by applying sigmoid twice.

Viser remains useful for reconstruction diagnostics, but it is not deployed as
the public viewer because it requires a live Python rendering process. The web
viewer can remain static and works with the project's scale-to-zero lifecycle.

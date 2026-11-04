# Qwen 360 quality enhancement pipeline

## Purpose

This layer improves prompt fidelity, object realism, material readability, lighting, and perceived detail without replacing Qwen 360 Diffusion or changing panorama geometry.

The active flow is:

`user prompt -> Scene Director -> Qwen 360 candidates -> automatic quality selection -> seam repair -> scene-aware photographic finish -> optional 8K tangent refinement -> 360 viewer`

## Scene Director

The deterministic Scene Director is implemented in `service/prompt_director.py`. It preserves the user's request while adding generation details that are commonly omitted from short prompts.

It detects these scene families:

- Interior: rooms, halls, kitchens, bedrooms, offices, lobbies, and castles.
- Urban: cities, streets, alleys, plazas, stations, and cyberpunk environments.
- Nature: forests, mountains, beaches, deserts, valleys, jungles, and gardens.
- General environment: fallback for scenes outside the known families.

The enhanced prompt adds:

- A coherent floor plan or connected environment.
- Continuous architecture and surfaces.
- Believable structural support and construction.
- Correctly scaled objects and usable circulation.
- Clear foreground, midground, and background hierarchy.
- Real-world object construction, attachment, and contact shadows.
- Exact 2:1 equirectangular projection requirements.
- One fixed eye-level viewpoint and a level horizon.
- Explicit left/right wrap continuity.

The original user prompt remains at the beginning of the enhanced prompt so its intent stays dominant.

## Material knowledge

The director recognizes both broad material names and common aliases.

| Material family | Example aliases | Added physical detail |
| --- | --- | --- |
| Wood | oak, walnut, timber, mahogany | Grain direction, joinery, pores, edge wear, roughness |
| Stone | marble, travertine, limestone, granite, slate | Mineral variation, fine pores, cut edges, mortar, weathering |
| Metal | brass, bronze, steel, iron, aluminum, chrome | Metallic reflections, brushed/cast microtexture, crisp edges |
| Glass | windows, glazed surfaces | Transmission, controlled reflections, readable exterior |
| Fabric | bouclé, velvet, linen, wool, upholstery | Weave, seams, piping, folds, contact shadows |
| Leather | leather, suede | Grain, stitching, creasing, semi-matte response |
| Water | pool, lake, ocean, river | Fresnel reflections, depth, coherent ripples, transparent shallows |

When no known material is specified, the prompt asks for physically based materials with readable microtexture, plausible roughness, clean edges, contact shadows, and scale-appropriate construction.

## Lighting direction

Lighting is inferred from the prompt and assigned one of four profiles:

- Night: controlled practical lights, preserved shadow detail, restrained highlights, and readable dark materials.
- Golden hour: warm directional sunlight, soft bounce light, highlight preservation, and dimensional contact shadows.
- Interior: motivated practical lighting, window fill, realistic global illumination, and balanced interior/exterior exposure.
- Daylight: directional natural light, atmospheric depth, balanced dynamic range, and grounded shadows.

## Generation constraints

The Qwen worker now sends realism-focused negative constraints during candidate generation. These discourage:

- Blurry or soft-focus output.
- Waxy, plastic, or textureless materials.
- Malformed, fused, duplicated, or floating objects.
- Warped architecture.
- Overexposed windows and crushed shadows.
- Excessive bloom.
- Unrequested text and watermarks.

The seam inpainting pass uses a smaller constraint set focused on discontinuity, duplicated objects, blur, and malformed structures.

## Scene-aware photographic finishing

`service/quality.py` contains `finish_panorama()`, a geometry-preserving finishing pass applied after seam repair.

It performs:

- Gentle local-contrast enhancement for material readability.
- Highlight compression to preserve bright windows and lights.
- Shadow recovery for dark objects and night scenes.
- Small lighting-dependent color-temperature adjustments.
- Restrained color enhancement.
- Wrap-safe sharpening with horizontal panorama padding.

The operation is applied in pixel space and cannot move objects, alter the floor plan, or invent missing geometry. Horizontal wrapping is used during filtering so the left and right boundaries remain compatible.

## Candidate selection and panorama repair

Each full-quality request generates three native 2048x1024 candidates by default. Candidate seeds are separated deterministically, and each image is scored using:

- Sharpness.
- Local contrast.
- Exposure clipping.
- Detail balance across six yaw directions.
- Left/right seam compatibility.

The strongest candidate is selected before seam inpainting. The repaired panorama must pass the spherical quality gate before optional 8K tangent refinement is attempted.

## UI and API

The create UI now includes a **Scene Director** explanation and a **Preview direction** button. This calls:

`POST /api/direct-prompt`

Example request:

```json
{
  "prompt": "A modern living room with a bouclé sofa, walnut table and glass windows at blue hour"
}
```

The response includes:

- `prompt`: the full enhanced generation brief.
- `scene_type`: detected scene family.
- `lighting`: selected lighting profile.
- `materials`: detected material families.

Generation automatically uses the enhanced prompt even if the user does not preview it.

The final generation event also includes `prompt_plan` and `enhanced_prompt` for inspection and future evaluation.

## Tests

The automated test suite verifies that:

- The active engine is Qwen-Image 20B with Qwen 360 Diffusion.
- The active worker template is `qwen-360-worker-v1`.
- No 3D-world routes are exposed.
- Worker completion and cleanup behavior remain intact.
- Scene type and lighting are inferred correctly.
- Material aliases are expanded correctly.
- The enhanced prompt contains the exact spherical projection contract.

Run the tests with:

```powershell
python -m pytest -q
```

Current result: `6 passed`.

## Deployment and cost behavior

- The Cloud Run controller contains the prompt API and updated UI.
- The worker container contains prompt direction, negative constraints, seam repair, finishing, and optional refinement.
- Generation workers use ephemeral Spot A100 instances.
- The GPU VM self-deletes after success, cancellation, failure, or timeout.
- No GPU remains running while the application is idle.

## Current limitations

Pixel-domain finishing can improve the visibility of existing details, but it cannot reconstruct a chandelier, chair, facade, or material feature that the diffusion model failed to create. The most important quality improvement therefore happens before and during generation through scene direction, material vocabulary, multiple candidates, and automatic selection.

The optional 8K Real-ESRGAN refinement currently has a safe fallback: if its weights are unavailable, the completed native panorama is preserved instead of failing the generation. Bundling the upscaler weights directly into the worker image or model disk remains the recommended reliability upgrade.

## Navigable 3DGS viewer

The UI contains a separate browser-based Gaussian-splat viewer in `static/splat-viewer.js`. It accepts `.ply`, `.splat`, and `.ksplat` files from a URL or local file selection and progressively displays splats while they load.

Viewer controls include mouse orbit and pan, WASD movement, Q/E vertical movement, Shift acceleration, a 55–110 degree field-of-view control, configurable X/Y/Z movement boundaries, persistent starting-camera storage, reset, and fullscreen mode. A future reconstruction response can provide `splat_url`; the panorama UI dispatches that URL directly to the 3DGS viewer through the `aetheria:splat-ready` event.

## Primary references

- [Qwen 360 Diffusion model documentation](https://huggingface.co/ProGamerGov/qwen-360-diffusion)
- [Official Qwen-Image repository and prompt enhancement guidance](https://github.com/QwenLM/Qwen-Image)
- [Official Qwen prompt enhancement implementation](https://github.com/QwenLM/Qwen-Image/blob/main/src/examples/tools/prompt_utils.py)

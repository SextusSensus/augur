"""One-shot Qwen 360 Diffusion worker using calibrated Quanto INT8."""

import gc
import json
import os
import shutil
if os.environ.get("LOCAL_STORAGE_ROOT"):
    import localgcs as storage  # local GPU box: same Blob API over a directory
else:
    from google.cloud import storage
import time
import traceback
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from service.quality import score_panorama
from service.prompt_director import direct_prompt

BUCKET_NAME = os.environ["GCS_BUCKET"]
JOB_ID = os.environ["JOB_ID"]
MODEL_ROOT = Path(os.getenv("MODEL_ROOT", "/mnt/models/Qwen-Image"))
LORA_ROOT = Path(os.getenv("LORA_ROOT", "/mnt/models/qwen-360-diffusion"))
WORK_ROOT = Path(os.getenv("WORK_ROOT", "/mnt/work")) / JOB_ID
WORK_ROOT.mkdir(parents=True, exist_ok=True)
NEGATIVE = "blurry, soft focus, waxy materials, plastic texture, malformed objects, fused furniture, duplicate objects, floating objects, warped architecture, overexposed windows, crushed shadows, excessive bloom, text, watermark"
SEAM_NEGATIVE = "visible seam, discontinuous wall, duplicate object, blur, malformed structure"

# VRAM to plan for, in GiB. PANO_VRAM_GB overrides the card's reported size:
# lower it if a small card runs out of memory, or set it to 22+ to force the
# original whole-model offload path.
VRAM_GB = float(os.getenv("PANO_VRAM_GB") or torch.cuda.get_device_properties(0).total_memory / 2**30)
# The int8 transformer alone is ~19 GiB, so whole-model CPU offload needs an
# L4/24 GB-class card. Smaller cards stream transformer blocks from system RAM.
LOW_VRAM = VRAM_GB < 22
EMBEDS = {}  # prompt text -> (embeds, mask), encoded up front on the low-VRAM path

client = storage.Client()
bucket = client.bucket(BUCKET_NAME)


def blob(name: str):
    return bucket.blob(f"jobs/{JOB_ID}/{name}")


def emit(kind: str, progress: int, message: str, **extra):
    blob("status.json").upload_from_string(
        json.dumps({"type": kind, "progress": progress, "message": message, **extra}),
        content_type="application/json",
    )


def cancelled():
    return blob("cancel").exists()


def shift_equirectangular(image: Image.Image) -> Image.Image:
    pixels = np.asarray(image)
    return Image.fromarray(np.roll(pixels, pixels.shape[1] // 2, axis=1))


def seam_mask(width: int, height: int, fraction: float = 0.08) -> Image.Image:
    mask = np.zeros((height, width), dtype=np.uint8)
    seam_width = max(8, int(width * fraction))
    center = width // 2
    mask[:, center - seam_width // 2:center + seam_width // 2] = 255
    return Image.fromarray(mask, "L")


def upload(image: Image.Image, name: str) -> str:
    path = WORK_ROOT / name
    image.save(path, format="PNG", compress_level=4)
    bucket.blob(f"panoramas/{name}").upload_from_filename(path, content_type="image/png")
    return f"/outputs/{name}"


def text_inputs(prompt: str, negative: str) -> dict:
    """Text arguments for a pipeline call: the strings, or their precomputed embeddings."""
    if not LOW_VRAM:
        return {"prompt": prompt, "negative_prompt": negative}
    (embeds, mask), (negative_embeds, negative_mask) = EMBEDS[prompt], EMBEDS[negative]
    return {
        "prompt_embeds": embeds, "prompt_embeds_mask": mask,
        "negative_prompt_embeds": negative_embeds, "negative_prompt_embeds_mask": negative_mask,
    }


def _block_to_gpu(module, args):
    module.to("cuda")


def _block_to_cpu(module, args, output):
    module.to("cpu")


def stream_blocks(model, blocks):
    """Run `model` on the GPU while only part of `blocks` fits there.

    Everything outside `blocks` moves to the GPU once. Blocks then stay on the
    GPU in order until the VRAM budget is spent; each remaining block is copied
    in for its own forward pass and back to system RAM right after it.
    Module.to() is used because Quanto int8 weights are wrapper tensors whose
    real data sits in inner tensors, and only Module.to()'s tensor swap moves
    them; diffusers 0.38 group offloading assigns param.data, which leaves the
    int8 data on the CPU.
    """
    # ponytail: synchronous copies with no prefetch, so every pass moves each
    # streamed block in and out (~11-15 GiB each way for the transformer on
    # 8-12 GB cards). Upgrade: pinned CPU copies prefetched on a side stream,
    # or diffusers group offload with use_stream once it handles Quanto tensors.
    budget = (VRAM_GB - 3.5) * 2**30  # ~3.5 GiB stays free for activations, VAE tiles and the CUDA context
    for child in model.children():
        if child is not blocks:
            child.to("cuda")
    for block in blocks:
        if torch.cuda.memory_allocated() < budget:
            block.to("cuda")
        else:
            block.register_forward_pre_hook(_block_to_gpu)
            block.register_forward_hook(_block_to_cpu)


def load_components(texts):
    from diffusers import QwenImagePipeline, QwenImageTransformer2DModel
    from optimum.quanto import freeze, qint8, quantize
    from transformers import Qwen2_5_VLForConditionalGeneration

    def load_text_encoder():
        text_encoder = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            MODEL_ROOT, subfolder="text_encoder", torch_dtype=torch.bfloat16,
            low_cpu_mem_usage=True, device_map={"": "cpu"}
        )
        # Keep the small vision tower (transformers names it model.visual.*) in
        # BF16 so any image-conditioned use of this encoder runs it unquantized;
        # prompt encoding here is text-only and never calls it.
        quantize(text_encoder, weights=qint8, exclude="model.visual*")
        freeze(text_encoder)
        return text_encoder

    emit("progress", 14, "Loading the panorama engine")
    if LOW_VRAM:
        # Encode every prompt once, then free the text encoder, so system RAM
        # never holds it next to the ~20 GB int8 transformer. Prompt encoding
        # never uses the vision tower, so it stays on the CPU.
        text_encoder = load_text_encoder()
        text_encoder.lm_head.to("cuda")
        stream_blocks(text_encoder.model.language_model, text_encoder.model.language_model.layers)
        encoder = QwenImagePipeline.from_pretrained(
            MODEL_ROOT, transformer=None, vae=None, text_encoder=text_encoder, torch_dtype=torch.bfloat16,
        )
        with torch.no_grad():
            # max_sequence_length matches the pipelines' own __call__ default.
            EMBEDS.update({text: encoder.encode_prompt(text, device="cuda", max_sequence_length=512) for text in texts})
        del encoder, text_encoder
        gc.collect()
        torch.cuda.empty_cache()
    transformer = QwenImageTransformer2DModel.from_pretrained(
        MODEL_ROOT, subfolder="transformer", torch_dtype=torch.bfloat16, low_cpu_mem_usage=True
    )
    quantize(transformer, weights=qint8)
    freeze(transformer)
    text_encoder = None if LOW_VRAM else load_text_encoder()
    pipe = QwenImagePipeline.from_pretrained(
        MODEL_ROOT, transformer=transformer, text_encoder=text_encoder,
        torch_dtype=torch.bfloat16, use_safetensors=True, low_cpu_mem_usage=True,
    )
    pipe.load_lora_weights(
        LORA_ROOT, weight_name="qwen-360-diffusion-int8-bf16-v1.safetensors",
        adapter_name="panorama",
    )
    if LOW_VRAM:
        # The LoRA layers live inside the blocks, so they stream with them.
        pipe.vae.to("cuda")
        stream_blocks(transformer, transformer.transformer_blocks)
    else:
        pipe.enable_model_cpu_offload()
    pipe.enable_vae_tiling()
    return pipe, transformer, text_encoder


def main():
    request = json.loads(blob("request.json").download_as_text())
    emit("progress", 8, "Panorama engine is online")
    prompt_plan = direct_prompt(request["prompt"])
    prompt = prompt_plan.prompt
    pipe, transformer, text_encoder = load_components([prompt, NEGATIVE, SEAM_NEGATIVE])
    if cancelled():
        emit("cancelled", 100, "Generation cancelled after model loading")
        return

    steps = int(request.get("steps", 40))
    seed = int(request.get("seed", 0))
    candidate_count = min(4, max(2, int(request.get("candidate_count", 3))))
    candidates = []
    for index in range(candidate_count):
        candidate_seed = (seed + index * 104729) % (2**32)
        start = 34 + round(index * 30 / candidate_count)
        emit("progress", start, f"Generating panorama candidate {index + 1}/{candidate_count}")
        candidate = pipe(
            **text_inputs(prompt, NEGATIVE), width=2048, height=1024,
            num_inference_steps=steps, true_cfg_scale=4.0,
            generator=torch.Generator(device="cuda").manual_seed(candidate_seed),
        ).images[0]
        quality = score_panorama(candidate, candidate_seed)
        candidates.append((quality, candidate))
        upload(candidate, f"{JOB_ID}-candidate-{index + 1}.png")
    candidates.sort(key=lambda item: item[0].score, reverse=True)
    quality, image = candidates[0]
    native_name = f"{JOB_ID}-panorama-native.png"
    native_url = upload(image, native_name)
    emit("progress", 66, f"Selected seed {quality.seed} with spherical score {quality.score}/100")

    if cancelled():
        emit("cancelled", 100, "Generation cancelled")
        return
    emit("progress", 78, "Repairing the spherical wrap seam")
    from diffusers import QwenImageInpaintPipeline
    del pipe
    torch.cuda.empty_cache()
    inpaint = QwenImageInpaintPipeline.from_pretrained(
        MODEL_ROOT, transformer=transformer, text_encoder=text_encoder,
        torch_dtype=torch.bfloat16, use_safetensors=True, low_cpu_mem_usage=True,
    )
    # The shared transformer already owns the panorama adapter loaded by the
    # text-to-image pipeline. Reusing it preserves the selected LoRA weights;
    # loading the same adapter again raises an adapter-name collision.
    if LOW_VRAM:
        inpaint.vae.to("cuda")  # the shared transformer already streams its blocks
    else:
        inpaint.enable_model_cpu_offload()
    inpaint.enable_vae_tiling()
    shifted = shift_equirectangular(image)
    repaired = inpaint(
        **text_inputs(prompt, SEAM_NEGATIVE), image=shifted,
        mask_image=seam_mask(2048, 1024), strength=0.45,
        width=2048, height=1024, num_inference_steps=max(20, steps // 2),
        true_cfg_scale=4.0,
        generator=torch.Generator(device="cuda").manual_seed(quality.seed + 1),
    ).images[0]
    repaired = shift_equirectangular(repaired)
    repaired_quality = score_panorama(repaired, quality.seed)
    gate_passed = repaired_quality.seam >= 0.72 and repaired_quality.exposure >= 0.62 and repaired_quality.score >= 52
    preview_name = f"{JOB_ID}-panorama-preview.png"
    from service.quality import finish_panorama
    repaired = finish_panorama(repaired, prompt_plan.lighting)
    preview_url = upload(repaired, preview_name)
    final_url = preview_url
    final_width, final_height = repaired.size
    if gate_passed:
        emit("progress", 84, "Quality gate passed; restoring six spherical perspective views")
        try:
            from service.upscale import enhance_panorama_tangent
            del inpaint, transformer, text_encoder
            # diffusers' cache hook registry references the transformer back,
            # so only a collection frees GPU-resident blocks before upscaling.
            gc.collect()
            torch.cuda.empty_cache()
            refined = enhance_panorama_tangent(
                repaired,
                on_progress=lambda done, total, message: emit(
                    "progress", 84 + round(done / total * 13), message
                ),
                is_cancelled=cancelled,
            )
            final_name = f"{JOB_ID}-panorama-8k.png"
            final_url = upload(refined, final_name)
            final_width, final_height = refined.size
        except InterruptedError:
            # upscale.py raises this when the cancel marker appears; it is an
            # OSError, so it must be caught before the generic fallback below.
            emit("cancelled", 100, "Generation cancelled during 8K enhancement")
            return
        except Exception as enhancement_error:
            # A network failure fetching the optional restoration model must
            # never discard an already approved native panorama.
            gate_passed = False
            enhancement_note = f"8K enhancement unavailable: {enhancement_error}"
    else:
        enhancement_note = "8K withheld by spherical quality gate"
    emit(
        "complete", 100,
        "Aetheria panorama is ready" if gate_passed else "Best panorama is ready for review; 8K was withheld by the quality gate",
        image_url=final_url, preview_image_url=preview_url,
        native_image_url=native_url, width=final_width, height=final_height,
        seed=quality.seed, quality=repaired_quality.json(), quality_gate_passed=gate_passed,
        enhancement_note=locals().get("enhancement_note"),
        candidates=[item[0].json() for item in candidates],
        model="Aetheria Panorama Engine",
        prompt_plan=prompt_plan.json(), enhanced_prompt=prompt,
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit("error", 100, f"{type(exc).__name__}: {exc}", trace=traceback.format_exc()[-8000:])
        raise
    finally:
        # Every PNG here is already copied to storage; /mnt/work is a persistent volume locally.
        shutil.rmtree(WORK_ROOT, ignore_errors=True)

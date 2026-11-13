"""One-shot isolated Aetheria object worker: concept/image to PBR GLB, or scan to mesh."""
import gc, json, os, subprocess, sys, time, traceback
from pathlib import Path
if os.environ.get("LOCAL_STORAGE_ROOT"):
    import localgcs as storage  # local GPU box: same Blob API over a directory
else:
    from google.cloud import storage

JOB_ID=os.environ["JOB_ID"]; GCS_BUCKET=os.environ["GCS_BUCKET"]
WORK=Path(os.environ.get("OBJECT_WORK_ROOT","/mnt/object-work"))/JOB_ID; WORK.mkdir(parents=True,exist_ok=True)
BUCKET=storage.Client().bucket(GCS_BUCKET)
# Cards with less total VRAM than this (GiB) use the low-VRAM profile: 8-16 GB consumer cards.
# 24 GB+ cards keep today's path. Cards report slightly less than their label, so tune it here.
LOW_VRAM_GIB=float(os.environ.get("OBJECT_LOW_VRAM_GIB","20"))
# VRAM (GiB) the low-VRAM FLUX path keeps free for activations, the CUDA context and whatever else
# shares the card: a Windows desktop holds ~1.5-2.5 GB of an 8 GB laptop GPU. Raise it if the card
# still fills up; lower it to keep more NF4 blocks resident (faster).
VRAM_HEADROOM_GIB=float(os.environ.get("OBJECT_VRAM_HEADROOM_GIB","4.5"))

def low_vram():
    import torch
    return torch.cuda.get_device_properties(0).total_memory < LOW_VRAM_GIB*1024**3

def _to_gpu(module,args): module.to("cuda")
def _to_cpu(module,args,output): module.to("cpu")

def nf4_flux_transformer(repo):
    """FLUX transformer with NF4 block weights, quantized on the GPU one block at a time.
    Blocks stay on the GPU until total VRAM minus VRAM_HEADROOM_GIB is allocated; the rest live in
    system RAM and visit the GPU for their own forward pass. diffusers' bitsandbytes loader would
    instead quantize the whole 5.8 GiB model onto the GPU at once."""
    import bitsandbytes as bnb, torch
    from diffusers import FluxTransformer2DModel
    model=FluxTransformer2DModel.from_pretrained(repo,subfolder="transformer",torch_dtype=torch.bfloat16)  # memory-mapped bf16
    for child in model.children():
        if not isinstance(child,torch.nn.ModuleList): child.to("cuda")  # embedders and output head, ~0.1 GiB
    budget=torch.cuda.get_device_properties(0).total_memory-VRAM_HEADROOM_GIB*2**30
    for block in [*model.transformer_blocks,*model.single_transformer_blocks]:
        for parent in list(block.modules()):
            for name,linear in list(parent.named_children()):
                if type(linear) is torch.nn.Linear:
                    layer=bnb.nn.Linear4bit(linear.in_features,linear.out_features,linear.bias is not None,compute_dtype=torch.bfloat16,quant_type="nf4",device="meta")
                    layer.weight=bnb.nn.Params4bit(linear.weight.data,requires_grad=False,quant_type="nf4",module=layer)
                    layer.bias=linear.bias; setattr(parent,name,layer)
        block.to("cuda")  # Params4bit quantizes (double-quant NF4, block 64) on its way to the GPU
        if torch.cuda.memory_allocated()>budget:
            block.to("cpu"); block.register_forward_pre_hook(_to_gpu); block.register_forward_hook(_to_cpu)
    return model

class LazyModels(dict):
    """TRELLIS.2's stage models, each loaded on first use and dropped when another is asked for. Holding all
    of them is ~12 GB of RAM (three 2.5 GB flow models, two 0.9 GB decoders, DINOv3, RMBG): on a 12 GB WSL VM
    that swapped, and a 512 object took 30-75 min. The 512 path asks for them in stage order, so each loads once.
    `in` and get() answer for every model the pipeline has; values() and items() only for the loaded one."""
    def __init__(self, paths, load):
        super().__init__()
        self.paths, self.load = dict(paths), load
    def __contains__(self, key):
        return key in self.paths
    def get(self, key, default=None):
        return self[key] if key in self.paths else default
    def __getitem__(self, key):
        if not dict.__contains__(self, key):
            if key not in self.paths:
                raise KeyError(key)
            dict.clear(self)  # the previous stage's model goes before the next one loads
            release_cuda()
            dict.__setitem__(self, key, self.load(self.paths[key]).eval())
        return dict.__getitem__(self, key)

def release_cuda():
    """Release one pipeline before the next full-quality pipeline is loaded."""
    gc.collect()
    try:
        import torch
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()
    except Exception:
        pass

def emit(progress,message,kind="progress",**extra):
    BUCKET.blob(f"model-jobs/{JOB_ID}/status.json").upload_from_string(json.dumps({"type":kind,"progress":progress,"message":message,**extra}),content_type="application/json")
    # One timeline line per stage in worker.log. The CUDA peak matters on Windows/WSL2 hosts, where
    # an over-budget allocation silently spills into shared system RAM instead of failing.
    torch=sys.modules.get("torch"); peak=torch.cuda.max_memory_reserved()/2**30 if torch and torch.cuda.is_initialized() else 0
    print(f"[object {time.strftime('%H:%M:%S')}] {progress}% {message} (cuda peak {peak:.2f} GiB)",flush=True)
def cancelled(): return BUCKET.blob(f"model-jobs/{JOB_ID}/cancel").exists()
def download_inputs(names):
    folder=WORK/"inputs"; folder.mkdir(exist_ok=True)
    for name in names: BUCKET.blob(f"model-jobs/{JOB_ID}/inputs/{name}").download_to_filename(folder/name)
    return folder

def concept_from_text(prompt):
    import torch
    from diffusers import FluxPipeline
    emit(12,"Directing the object concept")
    # Public Apache-2.0 mirror avoids requiring a gated Hugging Face login on
    # short-lived workers while preserving the exact upstream FLUX weights.
    # The object worker runs FLUX and TRELLIS sequentially. Loading FLUX on the
    # GPU preserves the same four-step 1024px render while avoiding a slow CPU
    # offload path; it is explicitly released before TRELLIS is constructed.
    repo="frankjoshua/FLUX.1-schnell"
    model_args={"torch_dtype":torch.bfloat16}
    low=low_vram()
    if torch.cuda.get_device_properties(0).total_memory >= 32 * 1024**3:
        model_args["device_map"]="cuda"
    elif low:
        # ponytail: NF4 transformer blocks (5.8 GiB instead of 24 GB) streamed past a VRAM budget, and
        # bf16 T5 streamed layer by layer from the memory-mapped checkpoint (one forward pass), so
        # neither is ever whole on the GPU. Fine detail is slightly softer than bf16, and every job
        # still reads the 33 GB bf16 checkpoint to quantize it. Upgrade: cache the NF4 state dict
        # on disk, and pinned prefetch on a side stream instead of synchronous block copies.
        model_args["transformer"]=nf4_flux_transformer(repo)
    pipe=FluxPipeline.from_pretrained(repo, **model_args)
    if low:
        from accelerate import cpu_offload
        cpu_offload(pipe.text_encoder_2,execution_device="cuda")
        pipe.text_encoder.to("cuda"); pipe.vae.to("cuda"); pipe.vae.enable_tiling()
    elif "device_map" not in model_args:
        # One-model-at-a-time CPU offload makes the same unquantized FLUX
        # weights fit a 24 GB L4. This changes placement, not image quality.
        pipe.enable_model_cpu_offload()
    directed=f"Studio product photograph of one complete {prompt}, centered, isolated on a neutral light gray background, full object visible, no cropping, no floor clutter, realistic materials, sharp silhouette, consistent construction, soft diffuse lighting"
    image=pipe(directed,height=1024,width=1024,num_inference_steps=4,guidance_scale=0).images[0]
    # model_args may hold the quantized transformer; drop it too so its RAM is free before TRELLIS loads.
    path=WORK/"concept.png"; image.save(path); model_args.clear(); del pipe; release_cuda(); return path

def trellis_to_glb(image_path,quality):
    import torch, o_voxel
    from huggingface_hub import snapshot_download
    from PIL import Image
    os.environ.setdefault("ATTN_BACKEND","xformers")  # the bootstrap installs xformers and removes flash-attn
    from trellis2.pipelines import Trellis2ImageTo3DPipeline
    emit(35,"Constructing high-resolution geometry")
    torch.manual_seed(0)
    low=low_vram()
    # ponytail: low-VRAM cards use TRELLIS.2's native 512^3 path. The 1024 decode alone needs
    # 11-21 GB on detailed objects (TRELLIS.2 issue #188). Coarser fine detail and softer
    # textures than the 1024 cascade. Upgrade: tiled decoding (patches linked in #188).
    pipeline_type="1024_cascade"
    if low: pipeline_type="512"
    # TRELLIS' published pipeline points at two click-through gated helper
    # repos. Build a local manifest that uses public mirrors of the same model
    # architectures/weights so scale-to-zero workers do not require a personal
    # Hugging Face token.
    source=Path(snapshot_download("microsoft/TRELLIS.2-4B"))
    model_root=WORK/"trellis-model"; model_root.mkdir(exist_ok=True)
    for child in source.iterdir():
        if child.name == "pipeline.json": continue
        target=model_root/child.name
        if not target.exists(): target.symlink_to(child, target_is_directory=child.is_dir())
    manifest=json.loads((source/"pipeline.json").read_text())
    manifest["args"]["image_cond_model"]["args"]["model_name"]="camenduru/dinov3-vitl16-pretrain-lvd1689m"
    manifest["args"]["rembg_model"]["args"]["model_name"]="camenduru/RMBG-2.0"
    if low:
        # The 512 path never runs these two 1.3B flow models; skipping them saves ~5 GB of RAM.
        for name in ("shape_slat_flow_model_1024","tex_slat_flow_model_1024"): manifest["args"]["models"].pop(name)
    (model_root/"pipeline.json").write_text(json.dumps(manifest))
    if low:
        # Stage models load one at a time (LazyModels) instead of all at construction.
        # ponytail: models now build inside run(), after its seed, so a seed gives a different (still repeatable)
        # object than the eager path did.
        from trellis2 import models as trellis_models
        def load(spec):  # a checkpoint in this snapshot, else a hub id (the sparse-structure decoder), as base.py does
            local=model_root/spec
            return trellis_models.from_pretrained(str(local) if Path(f"{local}.json").exists() else spec)
        Trellis2ImageTo3DPipeline.model_names_to_load=()
        pipeline=Trellis2ImageTo3DPipeline.from_pretrained(str(model_root))
        pipeline.models=LazyModels(manifest["args"]["models"],load)
    else:
        pipeline=Trellis2ImageTo3DPipeline.from_pretrained(str(model_root))
    # Official low-VRAM mode moves only the active TRELLIS stage to CUDA. It
    # keeps the same 1024 cascade, weights, samplers and output quality.
    pipeline.low_vram=True
    pipeline.cuda()
    if os.environ["ATTN_BACKEND"]=="xformers" and torch.cuda.get_device_capability(0)!=(9,0):
        # xformers wheels bundle FlashAttention-3 built for sm80/sm90 only; on RTX 50 (sm120) it
        # fails with "invalid argument" (xformers issue #1323). Use PyTorch's FlashAttention-2,
        # built for sm80-sm120. A no-op on xformers 0.0.29, where FA3 needs sm90 anyway.
        from xformers.ops.fmha import _set_use_fa3
        _set_use_fa3(False)
    with Image.open(image_path) as source_image:
        mesh=pipeline.run(source_image.convert("RGB"), pipeline_type=pipeline_type)[0]
    if low: release_cuda()  # hand cached blocks back so CuMesh's own CUDA allocations fit
    mesh.simplify(16777216)
    settings={"preview":(250000,2048),"high":(1000000,4096),"ultra":(2000000,8192)}
    faces,texture=settings.get(quality,settings["high"])
    if low: texture=min(texture,4096)  # an 8192 bake needs ~6-8 GB of texel buffers by itself
    emit(74,"Baking physically based materials")
    glb=o_voxel.postprocess.to_glb(vertices=mesh.vertices,faces=mesh.faces,attr_volume=mesh.attrs,coords=mesh.coords,attr_layout=mesh.layout,voxel_size=mesh.voxel_size,aabb=[[-.5,-.5,-.5],[.5,.5,.5]],decimation_target=faces,texture_size=texture,remesh=True,remesh_band=1,remesh_project=0,verbose=True)
    output=WORK/f"{JOB_ID}-object.glb"; glb.export(str(output),extension_webp=True)
    del pipeline
    release_cuda()
    return output

def scan_to_glb(inputs,quality):
    images=WORK/"scan-images"; images.mkdir(exist_ok=True)
    sources=list(inputs.iterdir())
    if len(sources)==1 and sources[0].suffix.lower() in {".mp4",".mov",".m4v"}:
        emit(15,"Extracting stable scan frames")
        subprocess.run(["ffmpeg","-y","-i",str(sources[0]),"-vf","fps=2,scale='min(2400,iw)':-2",str(images/"frame-%05d.jpg")],check=True)
    else:
        for source in sources: (images/source.name).write_bytes(source.read_bytes())
    workspace=WORK/"reconstruction"; workspace.mkdir(exist_ok=True)
    emit(28,"Solving camera positions")
    subprocess.run(["colmap","automatic_reconstructor","--workspace_path",str(workspace),"--image_path",str(images),"--data_type","INDIVIDUAL","--quality","high","--use_gpu","1"],check=True)
    emit(76,"Fusing scan geometry and textures")
    candidates=list(workspace.rglob("meshed-poisson.ply"))+list(workspace.rglob("meshed-delaunay.ply"))+list(workspace.rglob("fused.ply"))
    if not candidates: raise RuntimeError("Scan could not produce a dense mesh; add more overlapping views")
    import trimesh
    mesh=trimesh.load(candidates[0],process=False); output=WORK/f"{JOB_ID}-scan.glb"; mesh.export(output); return output

def main():
    request=json.loads(BUCKET.blob(f"model-jobs/{JOB_ID}/request.json").download_as_text()); mode=request["mode"]; quality=request.get("quality","high")
    inputs=download_inputs(request.get("inputs",[]))
    if cancelled(): emit(100,"Object creation cancelled","cancelled"); return
    if mode=="text": source=concept_from_text(request["prompt"]); output=trellis_to_glb(source,quality)
    elif mode=="image": output=trellis_to_glb(next(inputs.iterdir()),quality)
    elif mode=="scan": output=scan_to_glb(inputs,quality)
    else: raise ValueError(f"Unsupported object mode: {mode}")
    name=output.name; BUCKET.blob(f"model-delivery/{JOB_ID}/{name}").upload_from_filename(output)
    emit(100,"Aetheria object is ready","complete",delivery_url=f"/api/models/delivery/{JOB_ID}/{name}",mode=mode,bytes=output.stat().st_size)
if __name__=="__main__":
    try: main()
    except Exception as exc:
        emit(100,f"Object creation failed: {exc}","error",trace=traceback.format_exc()[-12000:]); raise

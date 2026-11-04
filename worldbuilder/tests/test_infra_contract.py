from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(name):
    return (ROOT / name).read_text(encoding="utf-8")

def test_gpu_worker_has_hard_timeout_self_delete_and_qwen_ready_gate():
    startup = read("scripts/hy-pano-worker-startup.sh")
    assert "timeout --signal=TERM --kill-after=60s 3600" in startup
    assert "assert torch.cuda.is_available()" in startup
    assert 'gcloud compute instances delete "$INSTANCE_NAME"' in startup
    assert "QWEN-360-MODEL-READY" in startup

def test_worker_uses_calibrated_qwen_int8_and_cpu_offload():
    worker = read("service/hy_pano_worker.py")
    assert "QwenImageTransformer2DModel" in worker
    assert "weights=qint8" in worker
    assert "enable_model_cpu_offload" in worker
    assert "qwen-360-diffusion-int8-bf16-v1.safetensors" in worker

def test_quality_pipeline_is_multi_seed_gated_and_tangent_refined():
    worker = read("service/hy_pano_worker.py")
    assert 'candidate_count", 3' in worker
    assert "score_panorama" in worker
    assert "quality_gate_passed" in worker
    assert "enhance_panorama_tangent" in worker
    assert "panorama-8k.png" in worker
    dockerfile = read("Dockerfile.worker")
    assert "RealESRGAN_x4plus.pth" in dockerfile and "--retry 8" in dockerfile

def test_worldgen_worker_is_single_gpu_ephemeral_and_ui_wired():
    worker = read("service/worldgen_worker.py")
    startup = read("scripts/worldgen-startup.sh")
    provision = read("scripts/provision-worldgen-a100.ps1")
    controller = read("service/hy_pano_app.py")
    ui = read("static/app.js")
    assert "convert_rgbd_to_gs" in worker and 'f"{JOB_ID}-world.ply"' in worker
    assert "WorldGen-DA2-RGBD-official" in worker
    assert "pred_pano_depth" in worker and "build_sharp_model" not in worker
    assert "CUDA_VISIBLE_DEVICES" in startup
    assert "timeout --signal=TERM --kill-after=60s 3600" in startup
    assert 'gcloud compute instances delete "$INSTANCE_NAME"' in startup
    assert "a2-ultragpu-1g" in provision and "provisioning-model=SPOT" in provision
    assert '"worldgen-a100-v1"' in controller
    assert "/api/worlds/generate" in ui and "aetheria:splat-ready" in ui
    assert "quality_gate_passed !== false" in ui
    assert "Regenerate before 3D build" in ui

def test_object_studio_uses_one_time_browser_delivery():
    worker = read("service/object_worker.py")
    controller = read("service/hy_pano_app.py")
    ui = read("static/model.js")
    assert "model-delivery/{JOB_ID}" in worker
    assert "/api/models/delivery/{job_id}/{filename}" in controller
    assert "expire_model_delivery" in controller
    assert "URL.createObjectURL" in ui and "OrbitControls" in ui
    assert "model-assets" not in worker + controller + ui

def test_object_worker_reduces_cost_without_reducing_quality():
    worker = read("service/object_worker.py")
    provision = read("scripts/provision-object-a100.ps1")
    controller = read("service/hy_pano_app.py")
    assert "g2-standard-12" in provision and "provisioning-model=SPOT" in provision
    assert "aetheria-object-l4-v1" in provision and "aetheria-object-l4-v1" in controller
    assert 'body.get("mode") == "text"' in controller and "MODEL_TEXT_WORKER_TEMPLATE" in controller
    assert "pipeline.low_vram=True" in worker
    assert 'pipeline_type="1024_cascade"' in worker
    assert 'height=1024,width=1024,num_inference_steps=4' in worker
    assert '"high":(1000000,4096)' in worker and '"ultra":(2000000,8192)' in worker
    assert "del pipe; release_cuda()" in worker
    assert "enable_model_cpu_offload" in worker

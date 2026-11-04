from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import time
from pathlib import Path
from typing import Any

import numpy as np

from src.typed_token_dynamics import build_typed_token_dynamics
from src.variable_scene_reasoning_contract import canonical


GATE6_EVIDENCE = "1ad8442fa4dc966b8b95e3df20a15b31039e8842aa99b4edae39656116292aa6"
GATE6_RECEIPT = "dd5af50bbe7ed5768ea7307796d65b5d95261a67256553cc9c1950df58b5b2cb"
POLICY_SHA256 = "9329d32ec0483a096ae3f02b101631fba40522c538fa8a55126c3d1718458239"


class CrossEmbodimentTargetAdaptationError(ValueError):
    pass


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossEmbodimentTargetAdaptationError(f"invalid JSON input: {path}") from error
    if not isinstance(value, dict):
        raise CrossEmbodimentTargetAdaptationError("JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify(value: dict[str, Any], key: str, expected: str, schema: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossEmbodimentTargetAdaptationError(f"{schema} differs")


def _normalized_input(values: np.ndarray) -> np.ndarray:
    scales = np.ones(28, dtype=np.float64)
    scales[3:6] = math.pi
    return (values.astype(np.float64) / scales).astype(np.float32)


def _train(torch: Any, model: Any, values: np.ndarray, descriptor: np.ndarray, targets: np.ndarray,
           target_scales: np.ndarray, optimizer_policy: dict[str, Any], seed: int) -> dict[str, Any]:
    torch.manual_seed(seed)
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    optimizer = torch.optim.AdamW(model.parameters(), lr=float(optimizer_policy["learning_rate"]), weight_decay=float(optimizer_policy["weight_decay"]))
    x = torch.from_numpy(np.ascontiguousarray(values, dtype=np.float32))
    d = torch.from_numpy(np.ascontiguousarray(descriptor, dtype=np.int16))
    y = torch.from_numpy(np.ascontiguousarray(targets[:, :7] / target_scales, dtype=np.float32))
    steps = 0
    final_loss = float("nan")
    model.train()
    for _ in range(int(optimizer_policy["epochs"])):
        permutation = torch.randperm(x.shape[0], generator=generator)
        total = 0.0
        rows = 0
        for start in range(0, x.shape[0], int(optimizer_policy["batch_size"])):
            indices = permutation[start:start + int(optimizer_policy["batch_size"])]
            prediction = model(x[indices], d)[:, :7]
            loss = torch.mean((prediction - y[indices]) ** 2)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), float(optimizer_policy["gradient_norm_clip"]))
            if not bool(torch.isfinite(loss)) or not bool(torch.isfinite(gradient_norm)):
                raise CrossEmbodimentTargetAdaptationError("non-finite target training value")
            optimizer.step()
            total += float(loss.detach()) * int(indices.numel())
            rows += int(indices.numel())
            steps += 1
        final_loss = total / rows
    model.eval()
    return {"epochs_completed": int(optimizer_policy["epochs"]), "optimizer_steps": steps, "final_normalized_train_mse": final_loss, "seed": seed}


def _save(save_file: Any, load_file: Any, safe_open: Any, model: Any, path: Path, model_id: str, initialization: str, seed: int) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {key: value.detach().cpu().contiguous() for key, value in sorted(model.state_dict().items())}
    temporary = path.with_suffix(path.suffix + ".tmp")
    metadata = {"schema": "worldmodel.round661.target-trained-typed-token-dynamics.v1", "gate6_receipt": GATE6_RECEIPT, "model_id": model_id, "initialization": initialization, "seed": str(seed)}
    save_file(state, str(temporary), metadata=metadata)
    if path.exists() and path.read_bytes() != temporary.read_bytes():
        old, new = load_file(str(path), device="cpu"), load_file(str(temporary), device="cpu")
        with safe_open(str(path), framework="pt", device="cpu") as handle:
            old_meta = handle.metadata()
        with safe_open(str(temporary), framework="pt", device="cpu") as handle:
            new_meta = handle.metadata()
        if old.keys() != new.keys() or any(not bool((old[key] == new[key]).all()) for key in old) or old_meta != new_meta:
            temporary.unlink()
            raise CrossEmbodimentTargetAdaptationError("existing target checkpoint differs")
        temporary.unlink()
    elif path.exists():
        temporary.unlink()
    else:
        temporary.replace(path)
    return {"file": path.name, "sha256": _sha(path), "bytes": path.stat().st_size, "model_id": model_id, "initialization": initialization, "seed": seed}


def adapt_cross_embodiment_target(
    gate6_certificate_path: Path, gate6_evidence_path: Path, policy_path: Path,
    bundle_root: Path, source_checkpoint_root: Path, checkpoint_root: Path,
) -> dict[str, Any]:
    try:
        import torch
        from safetensors import safe_open
        from safetensors.torch import load_file, save_file
    except ImportError as error:
        raise CrossEmbodimentTargetAdaptationError("PyTorch and SafeTensors are required") from error
    gate6 = _json(gate6_certificate_path)
    evidence = _json(gate6_evidence_path)
    policy = _json(policy_path)
    _verify(gate6, "source_training_zero_shot_receipt_id", GATE6_RECEIPT, "worldmodel.round661.cross-embodiment-source-training-zero-shot-certificate.v1")
    _verify(evidence, "evidence_identity", GATE6_EVIDENCE, "worldmodel.round661.cross-embodiment-source-training-zero-shot-evidence.v1")
    if _sha(policy_path) != POLICY_SHA256 or not gate6.get("conditional_adaptation_required") or gate6["zero_shot_calibration"]["accepted"]:
        raise CrossEmbodimentTargetAdaptationError("conditional adaptation is not authorized by frozen Gate 6 evidence")
    forbidden = [bundle_root / name for name in ("droid-calibration-target-residual.npy", "droid-heldout-task-test-target-residual.npy", "droid-stress-target-residual.npy")]
    if any(path.exists() for path in forbidden):
        raise CrossEmbodimentTargetAdaptationError("forbidden DROID target artifact exists")
    names = ["droid-target-train-input-values.npy", "droid-target-train-target-residual.npy", "droid-target-train-metadata.npy", "droid-input-descriptor.npy", "droid-heldout-task-test-input-values.npy", "droid-heldout-task-test-metadata.npy", "droid-stress-input-values.npy", "droid-stress-metadata.npy"]
    hashes = {name: _sha(bundle_root / name) for name in names}
    values = np.load(bundle_root / names[0], allow_pickle=False)
    targets = np.load(bundle_root / names[1], allow_pickle=False)
    metadata = np.load(bundle_root / names[2], allow_pickle=False)
    descriptor = np.load(bundle_root / names[3], allow_pickle=False)
    if values.shape != (9831, 28) or targets.shape != (9831, 14) or metadata.shape != (9831, 3) or descriptor.shape != (28, 8):
        raise CrossEmbodimentTargetAdaptationError("target-train tensor shape differs")
    if not all(np.isfinite(array).all() for array in (values, targets)):
        raise CrossEmbodimentTargetAdaptationError("target-train tensor is non-finite")
    normalized = _normalized_input(values)
    scales = np.asarray(policy["normalization"]["droid_target_scales"], dtype=np.float64)
    source_path = source_checkpoint_root / "round661-source-conditioned.safetensors"
    if _sha(source_path) != gate6["checkpoints"]["conditioned"]["sha256"]:
        raise CrossEmbodimentTargetAdaptationError("frozen source checkpoint differs")
    training = policy["conditional_target_training"]
    optimizer_policy = training["optimizer"]
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    started = time.monotonic()
    adapted = build_typed_token_dynamics(state_only=False).cpu()
    adapted.load_state_dict(load_file(str(source_path), device="cpu"), strict=True)
    scratch_seed = int(training["models"]["target_from_scratch_specialist"]["initialization_seed"])
    torch.manual_seed(scratch_seed)
    scratch = build_typed_token_dynamics(state_only=False).cpu()
    state_seed = int(training["models"]["target_state_only_specialist"]["initialization_seed"])
    torch.manual_seed(state_seed)
    state_only = build_typed_token_dynamics(state_only=True).cpu()
    adapted_run = _train(torch, adapted, normalized, descriptor, targets, scales, optimizer_policy, 66101)
    scratch_run = _train(torch, scratch, normalized, descriptor, targets, scales, optimizer_policy, scratch_seed)
    state_run = _train(torch, state_only, normalized, descriptor, targets, scales, optimizer_policy, state_seed)
    if any(row["optimizer_steps"] != 468 for row in (adapted_run, scratch_run, state_run)):
        raise CrossEmbodimentTargetAdaptationError("target optimizer step count differs")
    checkpoints = {
        "adapted_shared": _save(save_file, load_file, safe_open, adapted, checkpoint_root / "round661-adapted-shared.safetensors", "adapted_shared", "frozen_source_action_conditioned", 66101),
        "target_from_scratch_specialist": _save(save_file, load_file, safe_open, scratch, checkpoint_root / "round661-target-from-scratch.safetensors", "target_from_scratch_specialist", "seeded_from_scratch", scratch_seed),
        "target_state_only_specialist": _save(save_file, load_file, safe_open, state_only, checkpoint_root / "round661-target-state-only.safetensors", "target_state_only_specialist", "seeded_from_scratch_action_masked", state_seed),
    }
    action = values[:, 14:21].astype(np.float64)
    target = targets[:, :7].astype(np.float64)
    denominator = np.sum(action * action, axis=0)
    gain = np.divide(np.sum(action * target, axis=0), denominator, out=np.zeros(7, dtype=np.float64), where=denominator > 0)
    gain = np.clip(gain, -2.0, 2.0)
    servo_prediction = action * gain
    servo_rmse = float(np.sqrt(np.mean(((servo_prediction - target) / scales) ** 2)))
    if {name: _sha(bundle_root / name) for name in names} != hashes or any(path.exists() for path in forbidden):
        raise CrossEmbodimentTargetAdaptationError("adaptation mutated frozen inputs or emitted forbidden targets")
    result: dict[str, Any] = {
        "schema": "worldmodel.round661.cross-embodiment-target-adaptation-certificate.v1",
        "status": "single_conditional_target_adaptation_complete",
        "gate6_evidence_identity": GATE6_EVIDENCE, "gate6_receipt_id": GATE6_RECEIPT, "policy_sha256": POLICY_SHA256,
        "trigger": "zero_shot_failed_adaptation_required", "retry_count": 0,
        "framework": {"name": "pytorch", "version": torch.__version__, "python": platform.python_version(), "device": "cpu"},
        "deterministic_algorithms": True, "torch_threads": 1,
        "target_training": {"only_role": "droid_target_train", "rows": 9831, "episode_count": 27, "models_trained": 3, "optimizer_steps_completed": 1404, "runs": {"adapted_shared": adapted_run, "target_from_scratch_specialist": scratch_run, "target_state_only_specialist": state_run}},
        "checkpoints": checkpoints,
        "target_train_servo": {"fit_role": "droid_target_train", "zero_intercept": True, "gain_clip": [-2.0, 2.0], "per_coordinate_gain": gain.tolist(), "target_train_normalized_rmse": servo_rmse},
        "target_tensor_sha256": hashes, "wall_clock_seconds_observed": time.monotonic() - started,
        "calibration_targets_reopened": False, "heldout_task_targets_opened": False, "stress_targets_opened": False,
        "heldout_metrics_computed": False, "retuning_performed": False, "training_executed": True, "inference_executed": False,
        "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False,
    }
    result["target_adaptation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["CrossEmbodimentTargetAdaptationError", "adapt_cross_embodiment_target"]

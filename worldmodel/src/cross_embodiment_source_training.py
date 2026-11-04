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


PREREGISTRATION_RECEIPT = "dbae39978a3915679e0f3991978697ece224d195241a97bc9db6485dd1ce9080"
PREREGISTRATION_EVIDENCE = "ec42729b964846f9c305c13c56a9be059314d075549cc3cd014c5a33fa44f289"
POLICY_SHA256 = "9329d32ec0483a096ae3f02b101631fba40522c538fa8a55126c3d1718458239"


class CrossEmbodimentSourceTrainingError(ValueError):
    pass


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise CrossEmbodimentSourceTrainingError(f"invalid JSON input: {path}") from error
    if not isinstance(value, dict):
        raise CrossEmbodimentSourceTrainingError("JSON root must be an object")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify_address(value: dict[str, Any], key: str, expected: str, schema: str) -> None:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    if value.get("schema") != schema or stored != expected or stored != hashlib.sha256(canonical(unsigned)).hexdigest():
        raise CrossEmbodimentSourceTrainingError(f"content-addressed {schema} differs")


def _wrapped(value: np.ndarray) -> np.ndarray:
    return np.arctan2(np.sin(value), np.cos(value))


def _normalize_droid_input(values: np.ndarray) -> np.ndarray:
    scales = np.ones(28, dtype=np.float64)
    scales[3:6] = math.pi
    return (values.astype(np.float64) / scales).astype(np.float32)


def _metric(actual: np.ndarray, predicted: np.ndarray, scales: np.ndarray) -> dict[str, float]:
    error = predicted.astype(np.float64) - actual.astype(np.float64)
    error[:, 3:6] = _wrapped(error[:, 3:6])
    normalized = error / scales
    return {
        "normalized_rmse": float(np.sqrt(np.mean(normalized ** 2))),
        "normalized_mae": float(np.mean(np.abs(normalized))),
        "translation_rmse_metres": float(np.sqrt(np.mean(error[:, :3] ** 2))),
        "orientation_rmse_wrapped_radians": float(np.sqrt(np.mean(error[:, 3:6] ** 2))),
        "gripper_rmse_normalized": float(np.sqrt(np.mean(error[:, 6] ** 2))),
    }


def _train(torch: Any, values: np.ndarray, descriptor: np.ndarray, targets: np.ndarray,
           target_std: np.ndarray, state_only: bool, optimizer_policy: dict[str, Any], seed: int) -> tuple[Any, dict[str, Any]]:
    torch.manual_seed(seed)
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed)
    model = build_typed_token_dynamics(state_only=state_only).cpu()
    optimizer = torch.optim.AdamW(model.parameters(), lr=float(optimizer_policy["learning_rate"]), weight_decay=float(optimizer_policy["weight_decay"]))
    x = torch.from_numpy(np.ascontiguousarray(values, dtype=np.float32))
    d = torch.from_numpy(np.ascontiguousarray(descriptor, dtype=np.int16))
    y = torch.from_numpy(np.ascontiguousarray(targets / target_std, dtype=np.float32))
    steps = 0
    final_loss = float("nan")
    model.train()
    for _ in range(int(optimizer_policy["epochs"])):
        permutation = torch.randperm(x.shape[0], generator=generator)
        total = 0.0
        rows = 0
        for start in range(0, x.shape[0], int(optimizer_policy["batch_size"])):
            indices = permutation[start:start + int(optimizer_policy["batch_size"])]
            prediction = model(x[indices], d)
            loss = torch.mean((prediction - y[indices]) ** 2)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), float(optimizer_policy["gradient_norm_clip"]))
            if not bool(torch.isfinite(loss)) or not bool(torch.isfinite(gradient_norm)):
                raise CrossEmbodimentSourceTrainingError("non-finite source training value")
            optimizer.step()
            total += float(loss.detach()) * int(indices.numel())
            rows += int(indices.numel())
            steps += 1
        final_loss = total / rows
    model.eval()
    return model, {"epochs_completed": int(optimizer_policy["epochs"]), "optimizer_steps": steps, "final_normalized_train_mse": final_loss}


def _save_model(save_file: Any, model: Any, path: Path, state_only: bool) -> dict[str, Any]:
    from safetensors import safe_open
    from safetensors.torch import load_file
    path.parent.mkdir(parents=True, exist_ok=True)
    state = {key: value.detach().cpu().contiguous() for key, value in sorted(model.state_dict().items())}
    temporary = path.with_suffix(path.suffix + ".tmp")
    save_file(state, str(temporary), metadata={
        "schema": "worldmodel.round661.frozen-source-typed-token-dynamics.v1",
        "preregistration_receipt": PREREGISTRATION_RECEIPT,
        "seed": "66101",
        "state_only": str(bool(state_only)).lower(),
    })
    if path.exists() and path.read_bytes() != temporary.read_bytes():
        existing = load_file(str(path), device="cpu")
        candidate = load_file(str(temporary), device="cpu")
        with safe_open(str(path), framework="pt", device="cpu") as handle:
            existing_metadata = handle.metadata()
        with safe_open(str(temporary), framework="pt", device="cpu") as handle:
            candidate_metadata = handle.metadata()
        tensors_equal = existing.keys() == candidate.keys() and all(
            bool((existing[key] == candidate[key]).all()) for key in existing
        )
        if not tensors_equal or existing_metadata != candidate_metadata:
            temporary.unlink()
            raise CrossEmbodimentSourceTrainingError("existing checkpoint tensors or metadata differ from deterministic source training")
        temporary.unlink()
        return {"file": path.name, "sha256": _sha(path), "bytes": path.stat().st_size}
    if path.exists():
        temporary.unlink()
    else:
        temporary.replace(path)
    return {"file": path.name, "sha256": _sha(path), "bytes": path.stat().st_size}


def _predict(torch: Any, model: Any, values: np.ndarray, descriptor: np.ndarray, target_scales: np.ndarray) -> np.ndarray:
    with torch.inference_mode():
        output = model(torch.from_numpy(np.ascontiguousarray(_normalize_droid_input(values))), torch.from_numpy(descriptor)).cpu().numpy()
    return output[:, :7].astype(np.float64) * target_scales


def _targets_from_pinned_source(cache_root: Path, episodes: list[int], metadata: np.ndarray, inputs: np.ndarray) -> tuple[np.ndarray, np.ndarray, str]:
    try:
        import pyarrow.parquet as pq
    except ImportError as error:
        raise CrossEmbodimentSourceTrainingError("PyArrow is required to open calibration targets") from error
    data_path = cache_root / "data/chunk-000/file-000.parquet"
    episode_path = cache_root / "meta/episodes/chunk-000/file-000.parquet"
    table = pq.read_table(data_path, columns=["observation.state", "action", "task_index"])
    states = table["observation.state"].to_pylist()
    actions = table["action"].to_pylist()
    tasks = np.asarray(table["task_index"].to_pylist(), dtype=np.int32)
    episode_rows = pq.read_table(episode_path, columns=["episode_index", "dataset_from_index", "dataset_to_index"]).to_pylist()
    expected_inputs: list[list[float]] = []
    targets: list[list[float]] = []
    task_ids: list[int] = []
    expected_metadata: list[list[int]] = []
    target_records: list[dict[str, Any]] = []
    for episode in episodes:
        row = episode_rows[episode]
        start, stop = int(row["dataset_from_index"]), int(row["dataset_to_index"])
        for index in range(start, stop - 1):
            state = np.asarray(states[index], dtype=np.float64)
            nxt = np.asarray(states[index + 1], dtype=np.float64)
            residual = nxt - state
            residual[3:6] = _wrapped(residual[3:6])
            expected_inputs.append(list(state) + [0.0] * 7 + list(actions[index]) + [0.0] * 7)
            targets.append(list(residual) + [0.0] * 7)
            target_records.append({"episode_index": episode, "frame_index": index - start, "next_state": states[index + 1]})
            task_ids.append(int(tasks[index]))
            expected_metadata.append([2, episode, index - start])
    if not np.array_equal(np.asarray(expected_metadata, dtype=np.int32), metadata):
        raise CrossEmbodimentSourceTrainingError("calibration metadata differs from pinned source")
    if not np.array_equal(np.asarray(expected_inputs, dtype=np.float32), inputs):
        raise CrossEmbodimentSourceTrainingError("calibration inputs differ from pinned source")
    return np.asarray(targets, dtype=np.float32), np.asarray(task_ids, dtype=np.int32), hashlib.sha256(canonical(target_records)).hexdigest()


def _group_metrics(actual: np.ndarray, predictions: dict[str, np.ndarray], metadata: np.ndarray,
                   tasks: np.ndarray, scales: np.ndarray) -> tuple[dict[str, Any], dict[str, Any]]:
    episodes: dict[str, Any] = {}
    task_rows: dict[str, list[int]] = {}
    for episode in sorted(set(int(x) for x in metadata[:, 1])):
        indices = np.flatnonzero(metadata[:, 1] == episode)
        episodes[str(episode)] = {name: _metric(actual[indices, :7], pred[indices], scales) for name, pred in predictions.items()}
        task_rows.setdefault(str(int(tasks[indices[0]])), []).extend(indices.tolist())
    task_metrics = {task: {name: _metric(actual[rows, :7], pred[rows], scales) for name, pred in predictions.items()} for task, rows in task_rows.items()}
    return episodes, task_metrics


def train_source_and_calibrate_cross_embodiment(
    preregistration_path: Path, preregistration_evidence_path: Path, policy_path: Path,
    bundle_root: Path, role_certificate_path: Path, droid_cache_root: Path, checkpoint_root: Path,
) -> dict[str, Any]:
    try:
        import torch
        from safetensors.torch import save_file
    except ImportError as error:
        raise CrossEmbodimentSourceTrainingError("PyTorch and SafeTensors are required") from error
    preregistration = _json(preregistration_path)
    evidence = _json(preregistration_evidence_path)
    policy = _json(policy_path)
    roles = _json(role_certificate_path)
    _verify_address(preregistration, "cross_embodiment_preregistration_receipt_id", PREREGISTRATION_RECEIPT, "worldmodel.round661.cross-embodiment-evaluation-preregistration-certificate.v1")
    _verify_address(evidence, "evidence_identity", PREREGISTRATION_EVIDENCE, "worldmodel.round661.cross-embodiment-evaluation-preregistration-evidence.v1")
    if _sha(policy_path) != POLICY_SHA256 or preregistration.get("policy_sha256") != POLICY_SHA256:
        raise CrossEmbodimentSourceTrainingError("frozen Gate 5 policy differs")
    if evidence.get("cross_embodiment_preregistration_receipt_id") != PREREGISTRATION_RECEIPT:
        raise CrossEmbodimentSourceTrainingError("preregistration evidence lineage differs")
    forbidden = [bundle_root / name for name in ("droid-calibration-target-residual.npy", "droid-heldout-task-test-target-residual.npy", "droid-stress-target-residual.npy")]
    if any(path.exists() for path in forbidden):
        raise CrossEmbodimentSourceTrainingError("forbidden DROID target artifact exists")
    required = [
        "aloha-source-train-input-values.npy", "aloha-source-train-target-residual.npy", "aloha-input-descriptor.npy",
        "droid-calibration-input-values.npy", "droid-calibration-metadata.npy", "droid-input-descriptor.npy",
        "droid-heldout-task-test-input-values.npy", "droid-heldout-task-test-metadata.npy", "droid-stress-input-values.npy", "droid-stress-metadata.npy",
    ]
    hashes_before = {name: _sha(bundle_root / name) for name in required}
    source_x = np.load(bundle_root / required[0], allow_pickle=False)
    source_y = np.load(bundle_root / required[1], allow_pickle=False)
    source_d = np.load(bundle_root / required[2], allow_pickle=False)
    calibration_x = np.load(bundle_root / required[3], allow_pickle=False)
    calibration_m = np.load(bundle_root / required[4], allow_pickle=False)
    droid_d = np.load(bundle_root / required[5], allow_pickle=False)
    if source_x.shape != (13965, 28) or source_y.shape != (13965, 14) or calibration_x.shape != (2826, 28):
        raise CrossEmbodimentSourceTrainingError("frozen tensor shape differs")
    if not all(np.isfinite(x).all() for x in (source_x, source_y, calibration_x)):
        raise CrossEmbodimentSourceTrainingError("non-finite tensor")
    floor = float(policy["normalization"]["standard_deviation_floor"])
    input_mean = source_x.mean(axis=0, dtype=np.float64)
    input_std = np.maximum(source_x.std(axis=0, dtype=np.float64), floor)
    target_std = np.maximum(source_y.std(axis=0, dtype=np.float64), floor)
    normalized_source = ((source_x.astype(np.float64) - input_mean) / input_std).astype(np.float32)
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    started = time.monotonic()
    source_policy = policy["source_training"]
    conditioned, conditioned_run = _train(torch, normalized_source, source_d, source_y, target_std, False, source_policy["optimizer"], int(source_policy["shared_initialization_seed"]))
    state_only, state_only_run = _train(torch, normalized_source, source_d, source_y, target_std, True, source_policy["optimizer"], int(source_policy["shared_initialization_seed"]))
    if conditioned_run["optimizer_steps"] != 550 or state_only_run["optimizer_steps"] != 550:
        raise CrossEmbodimentSourceTrainingError("source optimizer step count differs")
    conditioned_checkpoint = _save_model(save_file, conditioned, checkpoint_root / "round661-source-conditioned.safetensors", False)
    state_only_checkpoint = _save_model(save_file, state_only, checkpoint_root / "round661-source-state-only.safetensors", True)
    calibration_targets, task_ids, target_commitment = _targets_from_pinned_source(droid_cache_root, roles["roles"]["calibration"]["episode_indices"], calibration_m, calibration_x)
    if target_commitment != roles["roles"]["calibration"]["target_commitment_sha256"]:
        raise CrossEmbodimentSourceTrainingError("opened calibration targets differ from the precommitted role")
    scales = np.asarray(policy["normalization"]["droid_target_scales"], dtype=np.float64)
    conditioned_prediction = _predict(torch, conditioned, calibration_x, droid_d, scales)
    state_only_prediction = _predict(torch, state_only, calibration_x, droid_d, scales)
    permuted = calibration_x.copy()
    shift = int(policy["zero_shot_calibration"]["action_permutation"]["shift"])
    for episode in sorted(set(int(x) for x in calibration_m[:, 1])):
        indices = np.flatnonzero(calibration_m[:, 1] == episode)
        permuted[indices, 14:21] = np.roll(calibration_x[indices, 14:21], shift=shift, axis=0)
    permuted_prediction = _predict(torch, conditioned, permuted, droid_d, scales)
    predictions = {"conditioned": conditioned_prediction, "state_only": state_only_prediction, "persistence": np.zeros_like(conditioned_prediction), "action_permuted": permuted_prediction}
    aggregate = {name: _metric(calibration_targets[:, :7], prediction, scales) for name, prediction in predictions.items()}
    per_episode, per_task = _group_metrics(calibration_targets, predictions, calibration_m, task_ids, scales)
    episode_scores = []
    for episode in sorted(set(int(x) for x in calibration_m[:, 1])):
        indices = np.flatnonzero(calibration_m[:, 1] == episode)
        error = conditioned_prediction[indices] - calibration_targets[indices, :7]
        error[:, 3:6] = _wrapped(error[:, 3:6])
        episode_scores.append({"episode_index": episode, "score": float(np.max(np.abs(error) / scales))})
    rank = int(policy["zero_shot_calibration"]["whole_episode_conformal"]["order_statistic_rank"])
    conformal_radius = sorted(row["score"] for row in episode_scores)[rank - 1]
    acceptance_policy = policy["zero_shot_acceptance"]
    c = aggregate["conditioned"]["normalized_rmse"]
    p = aggregate["persistence"]["normalized_rmse"]
    s = aggregate["state_only"]["normalized_rmse"]
    a = aggregate["action_permuted"]["normalized_rmse"]
    criteria = {
        "all_metrics_finite": all(math.isfinite(float(v)) for metrics in aggregate.values() for v in metrics.values()),
        "beats_persistence": c <= float(acceptance_policy["conditioned_maximum_normalized_rmse_fraction_of_persistence"]) * p,
        "beats_state_only": c <= float(acceptance_policy["conditioned_maximum_normalized_rmse_fraction_of_state_only"]) * s,
        "action_permutation_increases_error": a >= (1.0 + float(acceptance_policy["action_permutation_minimum_rmse_increase_fraction"])) * c,
    }
    accepted = all(criteria.values())
    if {name: _sha(bundle_root / name) for name in required} != hashes_before or any(path.exists() for path in forbidden):
        raise CrossEmbodimentSourceTrainingError("Gate 6 mutated frozen tensors or emitted a forbidden target")
    result: dict[str, Any] = {
        "schema": "worldmodel.round661.cross-embodiment-source-training-zero-shot-certificate.v1",
        "status": "zero_shot_accepted" if accepted else "zero_shot_failed_adaptation_required",
        "preregistration_receipt_id": PREREGISTRATION_RECEIPT,
        "preregistration_evidence_identity": PREREGISTRATION_EVIDENCE,
        "policy_sha256": POLICY_SHA256,
        "framework": {"name": "pytorch", "version": torch.__version__, "python": platform.python_version(), "device": "cpu"},
        "deterministic_algorithms": True, "torch_threads": 1,
        "normalization": {"aloha_input_mean": input_mean.tolist(), "aloha_input_std": input_std.tolist(), "aloha_target_std": target_std.tolist(), "droid_fixed_target_scales": scales.tolist(), "droid_statistics_fitted": False},
        "source_training": {"only_role": "aloha_source_train", "rows": 13965, "conditioned": conditioned_run, "state_only": state_only_run, "models_trained": 2, "optimizer_steps_completed": 1100},
        "checkpoints": {"conditioned": conditioned_checkpoint, "state_only": state_only_checkpoint},
        "zero_shot_calibration": {"role": "droid_calibration", "target_open_count": 1, "target_commitment_sha256": target_commitment, "episode_count": 8, "transition_count": 2826, "aggregate_metrics": aggregate, "per_episode_metrics": per_episode, "per_task_metrics": per_task, "episode_conformal_scores": episode_scores, "conformal_rank": rank, "conformal_normalized_radius": conformal_radius, "formal_claim": policy["zero_shot_calibration"]["whole_episode_conformal"]["formal_claim"], "acceptance_criteria": criteria, "accepted": accepted},
        "conditional_adaptation_required": not accepted,
        "source_tensor_sha256": hashes_before,
        "wall_clock_seconds_observed": time.monotonic() - started,
        "calibration_target_artifact_emitted": False, "heldout_task_targets_opened": False, "stress_targets_opened": False,
        "heldout_metrics_computed": False, "retuning_performed": False, "training_executed": True, "inference_executed": True,
        "visual_processing_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False,
    }
    result["source_training_zero_shot_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["CrossEmbodimentSourceTrainingError", "train_source_and_calibrate_cross_embodiment"]

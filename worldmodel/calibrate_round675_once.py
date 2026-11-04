from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch

from src.round675_evaluator import (
    TASK_ORDER,
    edge_index_tensor,
    ensemble_step,
    episode_rollout_metrics,
    load_model,
    load_normalization,
    load_role_episode,
    one_step_probabilistic_metrics,
    sha256_file,
)
from src.round675_physics_objective import normalized_delta_target


ROOT = Path(__file__).resolve().parent
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
MODEL_POLICY_PATH = ROOT / "specs" / "round675_fresh_model_architecture.json"
AUTH_PATH = ROOT / "build-round675-evaluation" / "calibration-authorization.json"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "calibration-consumption-receipt.json"
OUTPUT_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"


class CalibrationError(RuntimeError):
    pass


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def array_commitment(array: np.ndarray) -> str:
    digest = hashlib.sha256()
    contiguous = np.ascontiguousarray(array)
    digest.update(contiguous.dtype.str.encode() + b"\x00")
    digest.update(np.asarray(contiguous.shape, dtype=np.int64).tobytes())
    digest.update(contiguous.tobytes())
    return digest.hexdigest()


def consume_authorization(authorization: dict) -> dict:
    if RECEIPT_PATH.exists() or OUTPUT_PATH.exists():
        raise CalibrationError("one-use calibration was already consumed or produced output")
    if authorization.get("authorized") is not True or authorization.get("consumed") is not False:
        raise CalibrationError("calibration authorization is not open")
    receipt = {
        "schema_version": 1,
        "round": 675,
        "gate": "calibration_consumption_receipt",
        "authorization_id": authorization["authorization_id"],
        "consumed": True,
        "consumed_before_hdf5_group_open": True,
        "retry_authorized": False,
        "calibration_result_present_at_consumption": False,
        "protected_open_count": 0,
    }
    receipt["receipt_id"] = canonical(receipt)
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def episode_standardized_scores(models, episode: dict, task_index: int, stride: int, normalization, device) -> np.ndarray:
    states = torch.from_numpy(episode["state"]).to(device)
    actions = torch.from_numpy(episode["action"]).to(device)
    edge_index = edge_index_tensor(device)
    mask = normalization["node_feature_mask"].bool()
    values = []
    with torch.inference_mode():
        for step in range(0, len(actions), stride):
            state = states[step : step + 1]
            target_state = states[step + 1 : step + 2]
            task = torch.tensor([task_index], dtype=torch.int32, device=device)
            _, mean, variance = ensemble_step(models, state, actions[step : step + 1], task, edge_index, normalization)
            target = normalized_delta_target(state, target_state, normalization)
            values.append(((target - mean).abs() / variance.sqrt())[:, mask].detach().cpu().numpy())
    return np.concatenate(values).astype(np.float64, copy=False)


def conformal_upper(values: list[float], level: float) -> tuple[float, int]:
    rank = min(len(values), math.ceil((len(values) + 1) * level))
    return float(sorted(values)[rank - 1]), rank


def main() -> None:
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    model_policy = json.loads(MODEL_POLICY_PATH.read_text(encoding="utf-8"))
    if authorization["protocol_sha256"] != sha256_file(PROTOCOL_PATH):
        raise CalibrationError("authorized protocol differs")
    if authorization["custody_id"] != custody["custody_id"]:
        raise CalibrationError("authorized custody differs")
    if authorization["runner_sha256"] != sha256_file(Path(__file__)):
        raise CalibrationError("authorized runner differs")
    receipt = consume_authorization(authorization)
    torch.manual_seed(675910)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(675910)
    torch.use_deterministic_algorithms(True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    normalization = load_normalization(ROOT, custody, device)
    primary = [load_model(ROOT, custody, run_id, model_policy["configuration"], device) for run_id in protocol["primary_ensemble"]]
    level = float(protocol["calibration"]["episode_block_conformal_level"])
    stride = int(protocol["rollout"]["one_step_probabilistic_stride"])
    episode_commitments = []
    rollout_scores: dict[str, dict[str, list[float]]] = {task: {str(h): [] for h in protocol["rollout"]["horizons"]} for task in TASK_ORDER}
    standardized_scores: dict[str, list[np.ndarray]] = {task: [] for task in TASK_ORDER}
    diagnostic_rows = []
    for task_index, task in enumerate(TASK_ORDER):
        for episode_id in custody["role_episode_ids"][task]["development_calibration"]:
            episode = load_role_episode(ROOT, custody, task, "development_calibration", episode_id)
            commitments = {name: array_commitment(value) for name, value in episode.items()}
            episode_commitments.append({"task": task, "episode_id": episode_id, "arrays": commitments})
            with torch.inference_mode():
                rollout = episode_rollout_metrics(primary, episode, task_index, tuple(protocol["rollout"]["horizons"]), protocol["rollout"]["start_stride"], normalization, device)
                probabilistic = one_step_probabilistic_metrics(primary, episode, task_index, stride, normalization, device)
            for horizon in protocol["rollout"]["horizons"]:
                selected = [row["normalized_rmse"] for row in rollout if row["horizon"] == horizon]
                rollout_scores[task][str(horizon)].append(float(np.mean(selected)))
            standardized_scores[task].append(episode_standardized_scores(primary, episode, task_index, stride, normalization, device))
            diagnostic_rows.append({
                "task": task,
                "episode_id": episode_id,
                "rollout_window_count": len(rollout),
                "probabilistic_step_count": len(probabilistic),
                "probabilistic_nll_mean": float(np.mean([row["nll"] for row in probabilistic])),
                "raw_interval_coverage_mean": float(np.mean([row["coverage_90"] for row in probabilistic])),
            })
    thresholds = {}
    ranks = {}
    for task in TASK_ORDER:
        thresholds[task], ranks[task] = {}, {}
        for horizon, values in rollout_scores[task].items():
            thresholds[task][horizon], ranks[task][horizon] = conformal_upper(values, level)
    temperatures = {}
    temperature_unclipped = {}
    normal_quantile = 1.6448536269514722
    for task in TASK_ORDER:
        values = np.concatenate(standardized_scores[task])
        quantile = float(np.quantile(values, level, method="higher"))
        raw = (quantile / normal_quantile) ** 2
        temperature_unclipped[task] = raw
        temperatures[task] = float(np.clip(raw, protocol["calibration"]["variance_temperature_min"], protocol["calibration"]["variance_temperature_max"]))
    all_finite = all(math.isfinite(value) for task in thresholds.values() for value in task.values()) and all(math.isfinite(value) for value in temperatures.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "one_use_development_calibration",
        "passed": all_finite and len(episode_commitments) == 15,
        "authorization_id": authorization["authorization_id"],
        "receipt_id": receipt["receipt_id"],
        "custody_id": custody["custody_id"],
        "protocol_sha256": sha256_file(PROTOCOL_PATH),
        "runner_sha256": sha256_file(Path(__file__)),
        "device": str(device),
        "episode_count": len(episode_commitments),
        "episode_commitments": episode_commitments,
        "rollout_episode_scores": rollout_scores,
        "rollout_conformal_thresholds": thresholds,
        "rollout_conformal_ranks": ranks,
        "variance_temperature": temperatures,
        "variance_temperature_unclipped": temperature_unclipped,
        "variance_quantile_method": "higher over all stride-4 valid-component absolute standardized residuals within each task",
        "diagnostic_rows": diagnostic_rows,
        "all_outputs_finite": all_finite,
        "models_or_checkpoints_selected": False,
        "calibration_open_count": len(episode_commitments),
        "protected_open_count": 0,
        "retry_authorized": False,
        "claim_boundary": "Calibration thresholds only; no protected result, capability verdict, hardware competence, safety validation, deployment approval, or physical execution authority.",
    }
    result["calibration_id"] = canonical(result)
    OUTPUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "episode_count", "variance_temperature", "calibration_id"]}, indent=2))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.panda_push_analytic_prior import analytic_predict
from src.panda_push_hybrid_training import _rollout, _write_npz, load_checkpoint
from src.panda_push_typed_transitions import _target_commitment
from src.variable_scene_reasoning_contract import canonical


GATE3_ID = "8262d43e2e8c52ba750909459467ed3dc834646fd9a8f66f57909b69785959a6"
PREREG_SHA256 = "425f882fa7b6bbb80137a6d8fafee78f32d008d7f2216995664bbb20c00ab296"
PRIOR_SHA256 = "2c3dba21923528ea12fbed19c7966221b73129dc02889773d4a29deee4424dc0"


class FreshPandaTrainingCalibrationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise FreshPandaTrainingCalibrationError("training JSON differs") from error
    if not isinstance(value, dict):
        raise FreshPandaTrainingCalibrationError("training JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _self_valid(value: dict[str, Any]) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def _episode_ids_sha256(ids: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(ids, dtype="<i8").tobytes()).hexdigest()


def _train_one_counted(
    seed: int,
    x: np.ndarray,
    y: np.ndarray,
    contact: np.ndarray,
    steps: int,
    batch_size: int,
    learning_rate: float,
    weight_decay: float,
) -> tuple[dict[str, np.ndarray], dict[str, float | int]]:
    try:
        import torch
    except ImportError as error:
        raise FreshPandaTrainingCalibrationError("PyTorch unavailable") from error

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(seed)
    model = torch.nn.Sequential(
        torch.nn.Linear(x.shape[1], 64),
        torch.nn.ReLU(),
        torch.nn.Linear(64, 64),
        torch.nn.ReLU(),
        torch.nn.Linear(64, 10),
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate, weight_decay=weight_decay)
    xt = torch.tensor(x, dtype=torch.float32)
    yt = torch.tensor(y, dtype=torch.float32)
    ct = torch.tensor(contact, dtype=torch.float32)
    generator = torch.Generator(device="cpu")
    generator.manual_seed(seed + 1000003)
    first_loss: float | None = None
    optimizer_steps_completed = 0
    for _ in range(steps):
        index = torch.randint(0, len(x), (batch_size,), generator=generator)
        output = model(xt[index])
        continuous = torch.mean((output[:, :9] - yt[index]) ** 2)
        binary = torch.nn.functional.binary_cross_entropy_with_logits(output[:, 9], ct[index])
        loss = continuous + 0.25 * binary
        if first_loss is None:
            first_loss = float(loss.detach())
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        optimizer_steps_completed += 1
    if optimizer_steps_completed != steps:
        raise FreshPandaTrainingCalibrationError("runtime optimizer-step count differs")
    with torch.no_grad():
        output = model(xt)
        continuous_value = float(torch.mean((output[:, :9] - yt) ** 2))
        binary_value = float(torch.nn.functional.binary_cross_entropy_with_logits(output[:, 9], ct))
        total_value = continuous_value + 0.25 * binary_value
    linear_layers = [layer for layer in model if isinstance(layer, torch.nn.Linear)]
    arrays: dict[str, np.ndarray] = {}
    for index, layer in enumerate(linear_layers):
        arrays[f"w{index}"] = layer.weight.detach().numpy().astype(np.float32)
        arrays[f"b{index}"] = layer.bias.detach().numpy().astype(np.float32)
    return arrays, {
        "first_minibatch_total_loss": first_loss,
        "final_full_continuous_mse": continuous_value,
        "final_full_contact_bce": binary_value,
        "final_full_total_loss": total_value,
        "optimizer_steps_completed": optimizer_steps_completed,
    }


def train_and_calibrate_fresh_panda(
    gate4_path: Path,
    gate3_path: Path,
    campaign_roles_path: Path,
    prereg_path: Path,
    prior_path: Path,
    train_path: Path,
    retained_dataset_path: Path,
    old_roles_path: Path,
    output_dir: Path,
    output_path: Path,
) -> dict[str, Any]:
    gate4 = _load(gate4_path)
    gate3 = _load(gate3_path)
    campaign = _load(campaign_roles_path)
    prereg = _load(prereg_path)
    prior = _load(prior_path)
    old_roles = _load(old_roles_path)
    if not (
        gate3.get("schema") == "worldmodel.round666.fresh-panda-campaign-role-assembly-evidence.v1"
        and gate3.get("status") == "pass"
        and gate3.get("evidence_identity") == GATE3_ID
        and _self_valid(gate3)
    ):
        raise FreshPandaTrainingCalibrationError("Gate 3 evidence differs")
    if not (
        gate4.get("schema") == "worldmodel.round666.training-calibration-execution-preregistration-evidence.v1"
        and gate4.get("status") == "pass"
        and gate4.get("gate3_evidence_identity") == GATE3_ID
        and gate4.get("corrected_training_source_sha256") == _sha(Path(__file__))
        and not gate4.get("training_executed")
        and not gate4.get("calibration_targets_opened")
        and not gate4.get("heldout_targets_opened")
        and not gate4.get("stress_targets_opened")
        and _self_valid(gate4)
    ):
        raise FreshPandaTrainingCalibrationError("Gate 4 execution authorization differs")
    if _sha(prereg_path) != PREREG_SHA256 or _sha(prior_path) != PRIOR_SHA256:
        raise FreshPandaTrainingCalibrationError("frozen model protocol differs")
    if not (
        campaign["fresh_campaign_role_receipt_id"] == gate3["fresh_campaign_role_receipt_id"]
        and not campaign["calibration_targets_opened"]
        and not campaign["heldout_targets_opened"]
        and not campaign["stress_targets_opened"]
        and not campaign["training_executed"]
        and _sha(train_path) == campaign["retained_artifacts"]["train_transitions"]["sha256"]
    ):
        raise FreshPandaTrainingCalibrationError("fresh campaign lineage differs")
    settings = prereg["training"]
    if not (
        settings["steps_per_model"] == 1000
        and settings["total_optimizer_steps"] == 3000
        and settings["retry_count"] == 0
        and not settings["validation_selection"]
        and not settings["early_stopping"]
    ):
        raise FreshPandaTrainingCalibrationError("training budget differs")

    with np.load(train_path, allow_pickle=False) as train:
        state = np.asarray(train["state"], np.float64)
        action = np.asarray(train["action"], np.float64)
        target = np.asarray(train["next_continuous_state"], np.float64)
        contact = np.asarray(train["next_contact"], np.float64)
    gain = np.asarray(prior["parameters"]["diagonal_action_gain"])
    retention = np.asarray(prior["parameters"]["diagonal_velocity_retention"])
    base, _ = analytic_predict(state, action, gain, retention, prior["time_step_seconds"])
    normalization = prior["normalization"]
    full = np.concatenate((state, action), axis=1)
    x = (full - np.asarray(normalization["input_mean"])) / np.asarray(normalization["input_std"])
    residual = (
        target[:, :9] - base[:, :9] - np.asarray(normalization["residual_mean"][:9])
    ) / np.asarray(normalization["residual_std"][:9])
    direct_mean = target[:, :9].mean(axis=0)
    direct_std = np.maximum(target[:, :9].std(axis=0), 1e-8)
    direct = (target[:, :9] - direct_mean) / direct_std

    checkpoints: dict[str, Any] = {}
    losses: dict[str, Any] = {}
    for kind, y, input_value in (
        ("hybrid_residual", residual, x),
        ("learned_only", direct, x),
        ("state_only", direct, x[:, :13]),
    ):
        arrays, metrics = _train_one_counted(
            prereg["models"][kind]["seed"],
            input_value,
            y,
            contact,
            settings["steps_per_model"],
            settings["batch_size"],
            settings["learning_rate"],
            settings["weight_decay"],
        )
        checkpoints[kind] = _write_npz(
            output_dir / f"{kind}.npz", arrays, ["w0", "b0", "w1", "b1", "w2", "b2"]
        )
        losses[kind] = metrics
    actual_steps = sum(int(value["optimizer_steps_completed"]) for value in losses.values())
    if actual_steps != settings["total_optimizer_steps"]:
        raise FreshPandaTrainingCalibrationError("total runtime optimizer-step count differs")

    design = np.concatenate((x, np.ones((len(x), 1))), axis=1)
    ridge = prereg["linear_residual_baseline"]["ridge"]
    coefficient = np.linalg.solve(
        design.T @ design + ridge * np.eye(design.shape[1]),
        design.T @ (target[:, :9] - base[:, :9]),
    )
    linear = _write_npz(
        output_dir / "linear_residual.npz",
        {"coefficient": coefficient.astype(np.float64)},
        ["coefficient"],
    )
    # Calibration targets are opened only after every final checkpoint and baseline artifact exists.
    checkpoint_hashes_finalized_before_calibration = all(
        _sha(output_dir / row["path"]) == row["sha256"] for row in checkpoints.values()
    ) and _sha(output_dir / linear["path"]) == linear["sha256"]
    if not checkpoint_hashes_finalized_before_calibration:
        raise FreshPandaTrainingCalibrationError("final checkpoint identity differs")

    old_role_ids = {
        name: np.asarray(row["episode_ids"], np.int64)
        for name, row in old_roles["role_certificates"].items()
    }
    calibration_ids = old_role_ids["heldout"]
    if _episode_ids_sha256(calibration_ids) != campaign["role_id_sha256"]["calibration"]:
        raise FreshPandaTrainingCalibrationError("fresh calibration role identity differs")
    horizons = prereg["rollout"]["horizons"]
    with np.load(retained_dataset_path, allow_pickle=False) as source:
        all_states = np.asarray(source["state"], np.float64)
        all_actions = np.asarray(source["action"], np.float64)
    if _target_commitment(all_states, calibration_ids, horizons) != campaign["target_commitments"]["calibration"]:
        raise FreshPandaTrainingCalibrationError("fresh calibration target commitment differs")

    training_info = {
        "direct_target_mean": direct_mean.tolist(),
        "direct_target_std": direct_std.tolist(),
    }
    hybrid_checkpoint = load_checkpoint(output_dir / checkpoints["hybrid_residual"]["path"])
    train_ids = old_role_ids["train"]
    evaluation_std: dict[str, list[float]] = {}
    for horizon in horizons:
        evaluation_std[str(horizon)] = np.maximum(
            all_states[train_ids, horizon : horizon + 55, :9].reshape(-1, 9).std(axis=0), 1e-6
        ).tolist()
    episode_scores: list[float] = []
    for episode in calibration_ids:
        initial = all_states[episode, :55].copy()
        sequences = np.stack([all_actions[episode, index : index + 10] for index in range(55)])
        predictions = _rollout(
            "hybrid_residual", hybrid_checkpoint, initial, sequences, prior, training_info, horizons
        )
        scores: list[float] = []
        for horizon in horizons:
            truth = all_states[episode, horizon : horizon + 55, :9]
            normalized = (predictions[horizon][:, :9] - truth) / np.asarray(evaluation_std[str(horizon)])
            scores.extend(np.sqrt(np.mean(normalized * normalized, axis=1)).tolist())
        episode_scores.append(max(scores))
    rank = min(len(episode_scores), math.ceil((len(episode_scores) + 1) * prereg["calibration"]["coverage"]))
    radius = float(np.sort(episode_scores)[rank - 1])
    calibration = {
        "episode_count": len(calibration_ids),
        "score_count": len(episode_scores),
        "score_sha256": hashlib.sha256(np.asarray(episode_scores, dtype="<f8").tobytes()).hexdigest(),
        "finite_sample_rank": rank,
        "radius": radius,
        "empirical_episode_coverage": float(np.mean(np.asarray(episode_scores) <= radius)),
        "target_commitment": campaign["target_commitments"]["calibration"],
    }
    result = {
        "schema": "worldmodel.round666.fresh-panda-training-calibration.v1",
        "status": "verified_training_complete_fresh_calibration_opened_once",
        "gate3_evidence_identity": GATE3_ID,
        "gate4_evidence_identity": gate4["evidence_identity"],
        "fresh_campaign_role_receipt_id": campaign["fresh_campaign_role_receipt_id"],
        "hybrid_preregistration_receipt_id": prereg["hybrid_preregistration_receipt_id"],
        "analytic_prior_receipt_id": prior["analytic_prior_receipt_id"],
        "checkpoints": checkpoints,
        "linear_residual_artifact": linear,
        "checkpoint_hashes_finalized_before_calibration": checkpoint_hashes_finalized_before_calibration,
        "training_losses": losses,
        "training": training_info,
        "evaluation_std_by_horizon": evaluation_std,
        "calibration": calibration,
        "models_trained": 3,
        "optimizer_steps_completed_runtime": actual_steps,
        "retry_count": 0,
        "checkpoint_selection_performed": False,
        "calibration_targets_opened": True,
        "heldout_targets_opened": False,
        "stress_targets_opened": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["training_calibration_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(canonical(result))
    return result


__all__ = [
    "FreshPandaTrainingCalibrationError",
    "train_and_calibrate_fresh_panda",
]

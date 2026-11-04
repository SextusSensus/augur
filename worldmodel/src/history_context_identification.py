"""Train-only identification of hidden physical context from structured histories."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

from .context_mechanism_model import _phase_features
from .mechanism_substrate import SubstrateClient, SubstrateParameters
from .variable_scene_reasoning_contract import canonical


REGIMES = (("low", 0.18), ("nominal", 0.55), ("high", 0.92))
HISTORY_LENGTHS = (0, 4, 8, 16)


def _write_npz(path: Path, arrays: dict[str, np.ndarray]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for key in ("initial_state", "history", "friction", "regime", "episode_seed", "fold"):
            stream = io.BytesIO()
            np.lib.format.write_array(stream, np.asarray(arrays[key]), allow_pickle=False)
            info = zipfile.ZipInfo(key + ".npy", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, stream.getvalue(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def _probe_velocity(step: int, episode_seed: int) -> list[float]:
    rng = np.random.default_rng(669_000_000 + episode_seed)
    lateral = float(rng.uniform(-0.06, 0.06))
    if step < 5:
        return [0.72, lateral]
    if step < 8:
        return [-0.28, -0.5 * lateral]
    if step < 13:
        return [0.62, -lateral]
    return [0.0, 0.0]


def collect(*, bridge: Path, episodes_per_regime: int, seed_start: int) -> dict[str, np.ndarray]:
    if episodes_per_regime < 20:
        raise ValueError("at least twenty episodes per regime are required")
    initial, histories, friction, regime, seeds, folds = [], [], [], [], [], []
    client = SubstrateClient(bridge)
    try:
        for regime_index, (regime_name, coefficient) in enumerate(REGIMES):
            for local in range(episodes_per_regime):
                seed = seed_start + regime_index * episodes_per_regime + local
                rng = np.random.default_rng(seed)
                object_y = float(rng.uniform(-0.008, 0.008))
                robot_y = object_y + float(rng.uniform(-0.002, 0.002))
                client.request({
                    "op": "init", "robot_position_m": [-0.16, robot_y],
                    "object_position_m": [0.0, object_y],
                    **SubstrateParameters(f"round669-{regime_name}", lateral_friction=coefficient).payload(),
                    "max_speed_m_s": 1.5, "workspace_half_extent_m": 2.0,
                })
                initial.append([-0.16, robot_y, 0.0, object_y, 0.0, 0.0, 0.0])
                phases = [client.request({"op": "step", "velocity_m_s": _probe_velocity(step, seed), "duration_s": 0.0625}) for step in range(16)]
                histories.append(np.stack([_phase_features(phase) for phase in phases]))
                friction.append(coefficient); regime.append(regime_index); seeds.append(seed); folds.append(local % 5)
    finally:
        client.close()
    return {
        "initial_state": np.asarray(initial, dtype=np.float64),
        "history": np.asarray(histories, dtype=np.float64),
        "friction": np.asarray(friction, dtype=np.float64),
        "regime": np.asarray(regime, dtype=np.int64),
        "episode_seed": np.asarray(seeds, dtype=np.int64),
        "fold": np.asarray(folds, dtype=np.int64),
    }


def _features(arrays: dict[str, np.ndarray], length: int) -> np.ndarray:
    if length == 0:
        return arrays["initial_state"].copy()
    return arrays["history"][:, :length].reshape(len(arrays["history"]), -1)


def _ridge_predict(train_x: np.ndarray, train_y: np.ndarray, test_x: np.ndarray) -> np.ndarray:
    mean, scale = train_x.mean(0), train_x.std(0)
    scale[scale < 1e-10] = 1.0
    x = np.column_stack((np.ones(len(train_x)), (train_x - mean) / scale))
    z = np.column_stack((np.ones(len(test_x)), (test_x - mean) / scale))
    penalty = np.eye(x.shape[1]) * 1e-3; penalty[0, 0] = 0.0
    return z @ np.linalg.solve(x.T @ x + penalty, x.T @ train_y)


def evaluate(arrays: dict[str, np.ndarray]) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    labels = arrays["regime"]
    onehot = np.eye(3)[labels]
    for length in HISTORY_LENGTHS:
        features = _features(arrays, length)
        predicted_class = np.empty(len(labels), dtype=np.int64)
        predicted_mu = np.empty(len(labels), dtype=np.float64)
        for fold in range(5):
            test = arrays["fold"] == fold; train = ~test
            predicted_class[test] = np.argmax(_ridge_predict(features[train], onehot[train], features[test]), axis=1)
            predicted_mu[test] = _ridge_predict(features[train], arrays["friction"][train, None], features[test])[:, 0]
        confusion = np.zeros((3, 3), dtype=np.int64)
        for truth, prediction in zip(labels, predicted_class): confusion[truth, prediction] += 1
        metrics[str(length)] = {
            "episode_grouped_cv_accuracy": float(np.mean(predicted_class == labels)),
            "balanced_accuracy": float(np.mean(np.diag(confusion) / np.maximum(confusion.sum(1), 1))),
            "friction_mae": float(np.mean(np.abs(predicted_mu - arrays["friction"]))),
            "confusion_matrix": confusion.tolist(),
            "prediction_sha256": hashlib.sha256(np.column_stack((predicted_class, predicted_mu)).tobytes()).hexdigest(),
        }
    return metrics


def execute(*, bridge: Path, dataset_path: Path, result_path: Path, episodes_per_regime: int = 40, seed_start: int = 669100) -> dict[str, Any]:
    arrays = collect(bridge=bridge, episodes_per_regime=episodes_per_regime, seed_start=seed_start)
    _write_npz(dataset_path, arrays)
    metrics = evaluate(arrays)
    base, full = metrics["0"], metrics["16"]
    criteria = {
        "history_accuracy_at_least_80_percent": full["balanced_accuracy"] >= .80,
        "history_accuracy_gain_at_least_30_points": full["balanced_accuracy"] - base["balanced_accuracy"] >= .30,
        "history_friction_mae_at_most_0_15": full["friction_mae"] <= .15,
        "history_improves_regression_over_state_only": full["friction_mae"] < base["friction_mae"],
        "long_history_not_worse_than_four_steps": full["balanced_accuracy"] >= metrics["4"]["balanced_accuracy"],
    }
    result = {
        "schema": "worldmodel.round669.train-only-context-identification.v1",
        "round": 669, "gate": 2,
        "status": "qualified" if all(criteria.values()) else "not_qualified",
        "episode_count": int(len(arrays["regime"])),
        "episodes_per_regime": episodes_per_regime,
        "history_lengths": list(HISTORY_LENGTHS),
        "friction_regimes": {name: value for name, value in REGIMES},
        "cross_validation": "five-fold episode-grouped by within-regime episode index",
        "metrics": metrics, "qualification_criteria": criteria,
        "dataset": {"path": dataset_path.name, "bytes": dataset_path.stat().st_size, "sha256": hashlib.sha256(dataset_path.read_bytes()).hexdigest()},
        "structured_nonvisual_only": True,
        "protected_roles_assigned": False, "protected_outcomes_materialized": False,
        "training_performed": True, "learned_claim_authorized": False,
        "hardware_dispatch_performed": False, "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["context_identification_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    result_path.write_bytes(canonical(result))
    return result

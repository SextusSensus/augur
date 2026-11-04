from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable

import numpy as np

from src.panda_push_analytic_prior import analytic_predict
from src.panda_push_hybrid_training import load_checkpoint, model_step
from src.panda_push_typed_transitions import _target_commitment
from src.variable_scene_reasoning_contract import canonical


GATE5_ID = "b555ba2496321e2f4d10bed98220d33bff88cf9ab563b21a5fba80e45372e0bd"


class FreshPandaBlindEvaluationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise FreshPandaBlindEvaluationError("evaluation JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _self_valid(value: dict[str, Any]) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def _windows(states: np.ndarray, actions: np.ndarray, episode_ids: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict[int, np.ndarray]]:
    initial = np.concatenate([states[episode, :55] for episode in episode_ids], axis=0)
    sequences = np.concatenate(
        [np.stack([actions[episode, index : index + 10] for index in range(55)]) for episode in episode_ids],
        axis=0,
    )
    truth = {
        horizon: np.concatenate([states[episode, horizon : horizon + 55] for episode in episode_ids], axis=0)
        for horizon in (1, 5, 10)
    }
    return initial, sequences, truth


def _balanced_accuracy(truth: np.ndarray, prediction: np.ndarray) -> float:
    positive = truth == 1
    negative = ~positive
    tpr = float(np.mean(prediction[positive] == 1)) if np.any(positive) else 1.0
    tnr = float(np.mean(prediction[negative] == 0)) if np.any(negative) else 1.0
    return 0.5 * (tpr + tnr)


def evaluate_fresh_panda_blind(
    gate6_path: Path,
    gate5_path: Path,
    campaign_path: Path,
    training_path: Path,
    prereg_path: Path,
    prior_path: Path,
    models_dir: Path,
    fresh_dataset_path: Path,
    retained_dataset_path: Path,
    old_roles_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    gate6 = _load(gate6_path)
    gate5 = _load(gate5_path)
    campaign = _load(campaign_path)
    training = _load(training_path)
    prereg = _load(prereg_path)
    prior = _load(prior_path)
    old_roles = _load(old_roles_path)
    if not (
        gate6.get("schema") == "worldmodel.round666.blind-evaluation-preregistration-evidence.v1"
        and gate6.get("status") == "pass"
        and gate6.get("gate5_evidence_identity") == GATE5_ID
        and gate6.get("evaluation_source_sha256") == _sha(Path(__file__))
        and _self_valid(gate6)
    ):
        raise FreshPandaBlindEvaluationError("Gate 6 evaluation authorization differs")
    if not (gate5.get("evidence_identity") == GATE5_ID and _self_valid(gate5)):
        raise FreshPandaBlindEvaluationError("Gate 5 evidence differs")
    if not (
        training["training_calibration_receipt_id"] == gate5["training_calibration_receipt_id"]
        and training["calibration_targets_opened"]
        and not training["heldout_targets_opened"]
        and not training["stress_targets_opened"]
        and _sha(fresh_dataset_path) == campaign["fresh_heldout_dataset_sha256"]
        and _sha(retained_dataset_path) == campaign["retained_dataset_sha256"]
    ):
        raise FreshPandaBlindEvaluationError("sealed evaluation lineage differs")
    checkpoints = {
        name: load_checkpoint(models_dir / row["path"])
        for name, row in training["checkpoints"].items()
    }
    for name, row in training["checkpoints"].items():
        if _sha(models_dir / row["path"]) != row["sha256"]:
            raise FreshPandaBlindEvaluationError(f"{name} checkpoint differs")
    with np.load(models_dir / training["linear_residual_artifact"]["path"], allow_pickle=False) as source:
        linear_coefficient = np.asarray(source["coefficient"], np.float64)
    old_ids = {name: np.asarray(row["episode_ids"], np.int64) for name, row in old_roles["role_certificates"].items()}
    with np.load(fresh_dataset_path, allow_pickle=False) as fresh:
        fresh_states = np.asarray(fresh["state"], np.float64)
        fresh_actions = np.asarray(fresh["action"], np.float64)
    with np.load(retained_dataset_path, allow_pickle=False) as retained:
        retained_states = np.asarray(retained["state"], np.float64)
        retained_actions = np.asarray(retained["action"], np.float64)
    if _target_commitment(fresh_states, np.arange(48), [1, 5, 10]) != campaign["target_commitments"]["heldout"]:
        raise FreshPandaBlindEvaluationError("heldout target commitment differs")
    if _target_commitment(retained_states, old_ids["stress"], [1, 5, 10]) != campaign["target_commitments"]["stress"]:
        raise FreshPandaBlindEvaluationError("stress target commitment differs")

    gain = np.asarray(prior["parameters"]["diagonal_action_gain"])
    retention = np.asarray(prior["parameters"]["diagonal_velocity_retention"])
    input_mean = np.asarray(prior["normalization"]["input_mean"])
    input_std = np.asarray(prior["normalization"]["input_std"])
    evaluation_std = {int(key): np.asarray(value) for key, value in training["evaluation_std_by_horizon"].items()}

    def neural_step(kind: str) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
        return lambda state, action: model_step(kind, checkpoints[kind], state, action, prior, training["training"])[0]

    def analytic_step(state: np.ndarray, action: np.ndarray) -> np.ndarray:
        continuous, contact = analytic_predict(state, action, gain, retention, prior["time_step_seconds"])
        return np.concatenate((continuous, contact[..., None]), axis=-1)

    def linear_step(state: np.ndarray, action: np.ndarray) -> np.ndarray:
        continuous, contact = analytic_predict(state, action, gain, retention, prior["time_step_seconds"])
        normalized = (np.concatenate((state, action), axis=-1) - input_mean) / input_std
        design = np.concatenate((normalized, np.ones((len(state), 1))), axis=1)
        continuous[:, :9] += design @ linear_coefficient
        return np.concatenate((continuous, contact[..., None]), axis=-1)

    step_functions: dict[str, Callable[[np.ndarray, np.ndarray], np.ndarray]] = {
        "hybrid_residual": neural_step("hybrid_residual"),
        "learned_only": neural_step("learned_only"),
        "state_only": neural_step("state_only"),
        "analytic_prior": analytic_step,
        "train_only_linear_residual": linear_step,
        "persistence": lambda state, action: state.copy(),
    }

    def evaluate_role(states: np.ndarray, actions: np.ndarray, ids: np.ndarray) -> dict[str, Any]:
        initial, sequences, truth = _windows(states, actions, ids)
        predictions: dict[str, dict[int, np.ndarray]] = {}
        for name, step_function in step_functions.items():
            current = initial.copy()
            predictions[name] = {}
            for step in range(10):
                current = step_function(current, sequences[:, step])
                if step + 1 in (1, 5, 10):
                    predictions[name][step + 1] = current.copy()
        permuted_sequences = sequences.reshape(len(ids), 55, 10, 3)
        permuted_sequences = np.roll(permuted_sequences, -1, axis=0).reshape(-1, 10, 3)
        current = initial.copy()
        predictions["action_permutation"] = {}
        for step in range(10):
            current = step_functions["hybrid_residual"](current, permuted_sequences[:, step])
            if step + 1 in (1, 5, 10):
                predictions["action_permutation"][step + 1] = current.copy()
        metrics: dict[str, Any] = {}
        for name, by_horizon in predictions.items():
            metrics[name] = {}
            for horizon, prediction in by_horizon.items():
                normalized = (prediction[:, :9] - truth[horizon][:, :9]) / evaluation_std[horizon]
                contact_truth = truth[horizon][:, 12].astype(np.uint8)
                contact_prediction = prediction[:, 12].astype(np.uint8)
                metrics[name][str(horizon)] = {
                    "normalized_rmse": float(np.sqrt(np.mean(normalized * normalized))),
                    "contact_accuracy": float(np.mean(contact_prediction == contact_truth)),
                    "contact_balanced_accuracy": _balanced_accuracy(contact_truth, contact_prediction),
                }
        hybrid_episode_scores = []
        hybrid = predictions["hybrid_residual"]
        for episode_index in range(len(ids)):
            selection = slice(episode_index * 55, (episode_index + 1) * 55)
            values = []
            for horizon in (1, 5, 10):
                normalized = (hybrid[horizon][selection, :9] - truth[horizon][selection, :9]) / evaluation_std[horizon]
                values.extend(np.sqrt(np.mean(normalized * normalized, axis=1)).tolist())
            hybrid_episode_scores.append(max(values))
        return {
            "episode_count": len(ids),
            "window_count": len(initial),
            "metrics": metrics,
            "uncertainty": {
                "radius": training["calibration"]["radius"],
                "empirical_episode_coverage": float(np.mean(np.asarray(hybrid_episode_scores) <= training["calibration"]["radius"])),
                "episode_score_sha256": hashlib.sha256(np.asarray(hybrid_episode_scores, dtype="<f8").tobytes()).hexdigest(),
            },
        }

    heldout = evaluate_role(fresh_states, fresh_actions, np.arange(48, dtype=np.int64))
    stress = evaluate_role(retained_states, retained_actions, old_ids["stress"])
    hm = heldout["metrics"]
    sm = stress["metrics"]
    acceptance = prereg["acceptance"]
    ratio = lambda numerator, denominator: float(numerator / denominator)
    criteria = {
        "hybrid_vs_analytic_one_step": ratio(hm["hybrid_residual"]["1"]["normalized_rmse"], hm["analytic_prior"]["1"]["normalized_rmse"]) <= acceptance["hybrid_vs_analytic_one_step_rmse_ratio_max"],
        "hybrid_vs_analytic_horizon5": ratio(hm["hybrid_residual"]["5"]["normalized_rmse"], hm["analytic_prior"]["5"]["normalized_rmse"]) <= acceptance["hybrid_vs_analytic_horizon5_rmse_ratio_max"],
        "hybrid_vs_analytic_horizon10": ratio(hm["hybrid_residual"]["10"]["normalized_rmse"], hm["analytic_prior"]["10"]["normalized_rmse"]) <= acceptance["hybrid_vs_analytic_horizon10_rmse_ratio_max"],
        "hybrid_vs_learned_only_one_step": ratio(hm["hybrid_residual"]["1"]["normalized_rmse"], hm["learned_only"]["1"]["normalized_rmse"]) <= acceptance["hybrid_vs_learned_only_one_step_rmse_ratio_max"],
        "hybrid_vs_state_only_one_step": ratio(hm["hybrid_residual"]["1"]["normalized_rmse"], hm["state_only"]["1"]["normalized_rmse"]) <= acceptance["hybrid_vs_state_only_one_step_rmse_ratio_max"],
        "action_permutation_sensitivity": ratio(hm["action_permutation"]["1"]["normalized_rmse"], hm["hybrid_residual"]["1"]["normalized_rmse"]) >= acceptance["permuted_vs_true_hybrid_one_step_rmse_ratio_min"],
        "heldout_contact_balanced_accuracy": hm["hybrid_residual"]["1"]["contact_balanced_accuracy"] >= acceptance["hybrid_contact_balanced_accuracy_minimum"],
        "stress_hybrid_vs_analytic_one_step": ratio(sm["hybrid_residual"]["1"]["normalized_rmse"], sm["analytic_prior"]["1"]["normalized_rmse"]) <= acceptance["hybrid_stress_vs_analytic_one_step_rmse_ratio_max"],
        "heldout_uncertainty_coverage": heldout["uncertainty"]["empirical_episode_coverage"] >= acceptance["uncertainty_empirical_episode_coverage_minimum"],
    }
    accepted = all(criteria.values())
    result = {
        "schema": "worldmodel.round666.fresh-panda-blind-evaluation.v1",
        "status": "accepted" if accepted else "negative_result_no_learned_claim",
        "gate6_evidence_identity": gate6["evidence_identity"],
        "training_calibration_receipt_id": training["training_calibration_receipt_id"],
        "roles": {"heldout": heldout, "stress": stress},
        "acceptance_criteria": criteria,
        "accepted": accepted,
        "negative_transfer_reported": True,
        "retry_count": 0,
        "heldout_targets_opened": True,
        "stress_targets_opened": True,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["blind_evaluation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    output_path.write_bytes(canonical(result))
    return result


__all__ = ["FreshPandaBlindEvaluationError", "evaluate_fresh_panda_blind"]

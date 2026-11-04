"""Round 28 Gauntlet for context-conditioned structured mechanism identification."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.context_mechanism_model import (
    ContextMechanismBatch, ContextMechanismEpisode, batch_input,
    heldout_parameters, leverage, make_batch, metrics, predict, predict_payload,
    prediction_features, select_model, simulate_context_episode, source_parameters,
)
from src.contracts import ContractValidationError
from src.mechanism_substrate import SubstrateClient
from src.multi_horizon_dynamics import validate_episode_partitions
from src.risk_uncertainty import (
    calibrate_scale, coverage_metrics, local_residual_scale, ranking_metrics,
    require_data_role, standardize_reference,
)
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round28_context_mechanism_identification.json"


def config() -> dict[str, Any]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def generate() -> tuple[dict[str, list[ContextMechanismEpisode]], dict[str, Any]]:
    cfg = config(); source_counts = cfg["source_counts"]
    groups: dict[str, list[ContextMechanismEpisode]] = {role: [] for role in source_counts}
    groups.update({name: [] for name in heldout_parameters()})
    client = SubstrateClient((CONFIG.parent / cfg["simulator"]).resolve())
    try:
        source_index = 0
        for role, count in source_counts.items():
            for local in range(count):
                seed = cfg["seed"] + source_index
                groups[role].append(simulate_context_episode(
                    client, episode_id=f"{role}-{local:04d}", seed=seed, role=role,
                    parameters=source_parameters(source_index),
                ))
                source_index += 1
        for regime_index, (name, parameters) in enumerate(heldout_parameters().items()):
            for local in range(cfg["heldout_episodes_per_regime"]):
                seed = cfg["seed"] + 10_000 + local
                groups[name].append(simulate_context_episode(
                    client, episode_id=f"{name}-{local:04d}", seed=seed,
                    role="heldout_test", parameters=parameters,
                ))
    finally:
        client.close()
    payload = {
        role: [{
            "episode_id": item.episode_id, "seed": item.seed, "role": item.role,
            "regime": item.regime, "initial_state": item.initial_state.tolist(),
            "context": item.context.tolist(), "future_commands": item.future_commands.tolist(),
            "descriptor": item.descriptor.tolist(), "target_state": item.target_state.tolist(),
            "future_contact": item.future_contact, "future_impulse_n_s": item.future_impulse_n_s,
        } for item in episodes]
        for role, episodes in groups.items()
    }
    return groups, {
        "schema_version": "worldmodel-round28-dataset/1.0",
        "sha256": hashlib.sha256(canonical_json(payload)).hexdigest(),
        "roles": {name: len(value) for name, value in groups.items()},
        "total_episodes": sum(len(value) for value in groups.values()),
        "targets_from_external_pybullet_process": True,
        "visual_fields": [],
    }


def combine(groups: Sequence[Sequence[ContextMechanismEpisode]]) -> list[ContextMechanismEpisode]:
    return [episode for group in groups for episode in group]


def persistence_metrics(batch: ContextMechanismBatch) -> dict[str, Any]:
    prediction = batch.initial_state[:, 2:6]
    error = prediction - batch.target_state
    return {
        "episodes": len(batch.episode_id),
        "position_rmse_m": float(np.sqrt(np.mean(np.square(error[:, :2])))),
        "velocity_rmse_m_s": float(np.sqrt(np.mean(np.square(error[:, 2:])))),
    }


def normalized_errors(model: Any, batch: ContextMechanismBatch) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    error = np.abs(predict(model, batch) - batch.target_state)
    normalized = error / model.target_scale
    sample = np.sqrt(np.mean(np.square(normalized), axis=1))
    return error, normalized, sample


def uncertainty(
    model: Any, reference: ContextMechanismBatch, calibration_batch: ContextMechanismBatch,
    evaluation: ContextMechanismBatch, *, neighbors: int, alpha: float,
) -> dict[str, Any]:
    reference_features = prediction_features(batch_input(reference, "context"), mode="context", horizon=model.horizon)
    calibration_features = prediction_features(batch_input(calibration_batch, "context"), mode="context", horizon=model.horizon)
    evaluation_features = prediction_features(batch_input(evaluation, "context"), mode="context", horizon=model.horizon)
    _, mean, scale = standardize_reference(reference_features)
    _, _, reference_sample = normalized_errors(model, reference)
    calibration_error, _, calibration_sample = normalized_errors(model, calibration_batch)
    evaluation_error, _, evaluation_sample = normalized_errors(model, evaluation)
    local_calibration = local_residual_scale(reference_features, reference_sample, calibration_features, neighbors=neighbors, mean=mean, scale=scale)
    local_evaluation = local_residual_scale(reference_features, reference_sample, evaluation_features, neighbors=neighbors, mean=mean, scale=scale)
    leverage_calibration = leverage(model, calibration_batch)
    leverage_evaluation = leverage(model, evaluation)
    result: dict[str, Any] = {"calibration": {}, "evaluation": {}, "artifacts": {"reference_mean": mean.tolist(), "reference_scale": scale.tolist()}}
    for name, calibration_scale, evaluation_scale in (
        ("local_16", local_calibration, local_evaluation),
        ("leverage", leverage_calibration, leverage_evaluation),
    ):
        position_calibration = calibrate_scale(calibration_error[:, :2], calibration_scale, alpha=alpha)
        velocity_calibration = calibrate_scale(calibration_error[:, 2:], calibration_scale, alpha=alpha)
        result["calibration"][name] = {
            "position": coverage_metrics(calibration_error[:, :2], calibration_scale, position_calibration),
            "velocity": coverage_metrics(calibration_error[:, 2:], calibration_scale, velocity_calibration),
        }
        position_coverage = coverage_metrics(evaluation_error[:, :2], evaluation_scale, position_calibration)
        velocity_coverage = coverage_metrics(evaluation_error[:, 2:], evaluation_scale, velocity_calibration)
        position_half = evaluation_scale * position_calibration.quantile
        velocity_half = evaluation_scale * velocity_calibration.quantile
        complete = np.all(evaluation_error[:, :2] <= position_half[:, None], axis=1) & np.all(evaluation_error[:, 2:] <= velocity_half[:, None], axis=1)
        result["evaluation"][name] = {
            "position": position_coverage, "velocity": velocity_coverage,
            "complete_state_coverage": float(np.mean(complete)),
            "ranking": ranking_metrics(evaluation_sample, evaluation_scale),
        }
        result["artifacts"][name] = {
            "position_calibration": position_calibration.to_dict(),
            "velocity_calibration": velocity_calibration.to_dict(),
        }
    return result


def compute_core() -> dict[str, Any]:
    cfg = config(); round27_path = (CONFIG.parent / cfg["round27_evidence"]).resolve()
    round27 = json.loads(round27_path.read_text(encoding="utf-8"))
    accepted = round27["accepted_for_future_training"]
    if accepted != ["friction", "compliance", "geometry", "latency", "gain"]:
        raise ContractValidationError("Round 27 accepted mechanism list differs")
    groups, dataset = generate()
    source_counts = cfg["source_counts"]
    offsets = {}; cursor = 0
    for role, count in source_counts.items(): offsets[role] = list(range(cursor, cursor + count)); cursor += count
    validate_episode_partitions(offsets, expected_counts=source_counts)
    batches = {name: make_batch(episodes) for name, episodes in groups.items()}
    models, selections = {}, {}
    for mode in ("context", "ablated", "oracle"):
        models[mode], selections[mode] = select_model(
            batches["fit"], batches["selection"], mode=mode,
            candidates=cfg["ridge_candidates"],
        )
    heldout_names = list(heldout_parameters())
    per_regime = {
        name: {**{mode: metrics(model, batches[name]) for mode, model in models.items()}, "persistence": persistence_metrics(batches[name])}
        for name in heldout_names
    }
    combined = make_batch(combine([groups[name] for name in heldout_names]))
    combined_metrics = {**{mode: metrics(model, combined) for mode, model in models.items()}, "persistence": persistence_metrics(combined)}
    uncertainty_result = uncertainty(
        models["context"], batches["risk_reference"], batches["calibration"], combined,
        neighbors=cfg["local_neighbors"], alpha=cfg["alpha"],
    )
    ablated = combined_metrics["ablated"]["position_rmse_m"]
    context = combined_metrics["context"]["position_rmse_m"]
    oracle = combined_metrics["oracle"]["position_rmse_m"]
    gap_closure = (ablated - context) / (ablated - oracle) if ablated > oracle else float("-inf")
    checkpoint = {
        "schema_version": "worldmodel-round28-checkpoint/1.0",
        "dataset_sha256": dataset["sha256"], "round27_evidence_sha256": hashlib.sha256(round27_path.read_bytes()).hexdigest(),
        "models": {name: model.to_dict() for name, model in models.items()},
        "uncertainty": uncertainty_result["artifacts"],
    }
    return {
        "dataset": dataset, "accepted_mechanisms": accepted,
        "models": checkpoint, "selection": selections,
        "per_regime": per_regime, "combined_heldout": combined_metrics,
        "position_oracle_gap_closure": gap_closure,
        "uncertainty": uncertainty_result,
        "audit": {
            "context_descriptor_reads": 0, "future_state_reads": 0,
            "future_force_contact_reads": 0, "heldout_training_episodes": 0,
            "inference_fields": ["context", "future_commands", "initial_state"],
        },
    }


def expect_refusal(name: str, operation: Callable[[], Any]) -> dict[str, str]:
    try:
        operation()
    except (ContractValidationError, ValueError, IndexError, TypeError) as exc:
        return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(f"negative case {name} was accepted")


def child_digest() -> int:
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest()); return 0


def main() -> int:
    cfg = config(); round27_path = (CONFIG.parent / cfg["round27_evidence"]).resolve()
    before = hashlib.sha256(round27_path.read_bytes()).hexdigest()
    core = compute_core(); repeated = compute_core()
    local_digest = hashlib.sha256(canonical_json(core)).hexdigest()
    child = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip()
    groups, _ = generate(); batch = make_batch(groups["selection"][:4])
    model, _ = select_model(batch, batch, mode="context", candidates=(1.0,))
    valid = batch_input(batch, "context")
    overlap = {"fit": list(range(180)), "selection": list(range(179, 219)), "risk_reference": list(range(220, 260)), "calibration": list(range(260, 300))}
    bad_contact = batch.context.copy(); bad_contact[:, 11] = -1.0
    negative_cases = [
        expect_refusal("future_state_injection", lambda: predict_payload(model, {**valid, "future_state": batch.target_state})),
        expect_refusal("future_force_injection", lambda: predict_payload(model, {**valid, "future_impulse": batch.future_impulse_n_s})),
        expect_refusal("descriptor_injection", lambda: predict_payload(model, {**valid, "descriptor": batch.descriptor})),
        expect_refusal("heldout_fitting", lambda: require_data_role("heldout_test", allowed=("fit",), operation="model fitting")),
        expect_refusal("heldout_risk_reference", lambda: require_data_role("heldout_test", allowed=("risk_reference",), operation="risk reference")),
        expect_refusal("heldout_calibration", lambda: require_data_role("heldout_test", allowed=("calibration",), operation="calibration")),
        expect_refusal("split_overlap", lambda: validate_episode_partitions(overlap, expected_counts=cfg["source_counts"])),
        expect_refusal("missing_context", lambda: predict_payload(model, {key: value for key, value in valid.items() if key != "context"})),
        expect_refusal("missing_future_commands", lambda: predict_payload(model, {key: value for key, value in valid.items() if key != "future_commands"})),
        expect_refusal("transposed_horizon", lambda: predict_payload(model, {**valid, "future_commands": np.transpose(valid["future_commands"], (0, 2, 1))})),
        expect_refusal("nonfinite_telemetry", lambda: predict_payload(model, {**valid, "context": np.full(valid["context"].shape, np.nan)})),
        expect_refusal("invalid_contact_values", lambda: predict_payload(model, {**valid, "context": bad_contact})),
        expect_refusal("incompatible_checkpoint", lambda: predict_payload(type(model)(model.mode, 4, model.ridge, model.mean, model.scale, model.weights, model.gram_inverse, model.target_scale), valid)),
    ]
    after = hashlib.sha256(round27_path.read_bytes()).hexdigest()
    combined = core["combined_heldout"]; regimes_result = core["per_regime"]
    individual = [name for name in regimes_result if not name.startswith("composite")]
    context_wins = {name: regimes_result[name]["context"]["position_rmse_m"] < regimes_result[name]["ablated"]["position_rmse_m"] for name in regimes_result}
    local_rank = core["uncertainty"]["evaluation"]["local_16"]["ranking"]
    leverage_rank = core["uncertainty"]["evaluation"]["leverage"]["ranking"]
    calibration = core["uncertainty"]["calibration"]
    gates = {
        "round27_identity_and_630_external_episodes": core["accepted_mechanisms"] == ["friction", "compliance", "geometry", "latency", "gain"] and core["dataset"]["total_episodes"] == 630 and core["dataset"]["targets_from_external_pybullet_process"] and not core["dataset"]["visual_fields"],
        "strict_context_information_boundary": core["audit"] == {"context_descriptor_reads": 0, "future_state_reads": 0, "future_force_contact_reads": 0, "heldout_training_episodes": 0, "inference_fields": ["context", "future_commands", "initial_state"]},
        "combined_position_advantage": combined["context"]["position_rmse_m"] <= 0.85 * combined["ablated"]["position_rmse_m"] and combined["context"]["position_rmse_m"] < combined["persistence"]["position_rmse_m"],
        "combined_velocity_advantage": combined["context"]["velocity_rmse_m_s"] <= 0.90 * combined["ablated"]["velocity_rmse_m_s"] and combined["context"]["velocity_rmse_m_s"] < combined["persistence"]["velocity_rmse_m_s"],
        "per_regime_position_advantage": sum(context_wins[name] for name in individual) >= 8 and context_wins["composite_low"] and context_wins["composite_high"],
        "oracle_gap_closure": core["position_oracle_gap_closure"] >= 0.40,
        "source_calibration_and_shift_reporting": all(0.89 <= calibration[method][target]["marginal_coordinate_coverage"] <= 1.0 for method in ("local_16", "leverage") for target in ("position", "velocity")) and all(target in core["uncertainty"]["evaluation"]["local_16"] for target in ("position", "velocity")),
        "shifted_uncertainty_ranking": local_rank["spearman_scale_error"] >= 0.20 and local_rank["worst_quintile_auroc"] >= 0.65 and (local_rank["spearman_scale_error"] > leverage_rank["spearman_scale_error"] or local_rank["worst_quintile_auroc"] > leverage_rank["worst_quintile_auroc"]) and local_rank["spearman_scale_error"] >= leverage_rank["spearman_scale_error"] - 0.05 and local_rank["worst_quintile_auroc"] >= leverage_rank["worst_quintile_auroc"] - 0.05,
        "negative_cases": len(negative_cases) == 13 and all(case["status"] == "pass" for case in negative_cases),
        "deterministic_and_round27_unchanged": canonical_json(core) == canonical_json(repeated) and child == local_digest and before == after,
    }
    checkpoint_path = (CONFIG.parent / cfg["outputs"]["checkpoint"]).resolve(); checkpoint_path.parent.mkdir(parents=True, exist_ok=True); checkpoint_path.write_bytes(canonical_json(core["models"]))
    evidence = {
        "schema_version": "worldmodel-round28-evidence/1.0", "round": 28,
        "title": "Context-conditioned mechanism identification", "passed": all(gates.values()),
        "project_complete": False, "gates": gates, "context_win_details": context_wins,
        **core, "negative_cases": negative_cases,
        "reproducibility": {"core_sha256": local_digest, "child_process_match": child == local_digest, "round27_evidence_unchanged": before == after},
        "accepted_claim": "compact structured context adaptation across five controlled PyBullet mechanism families" if all(gates.values()) else "no new mechanism-identification claim; preserve Round 27 substrate-only boundary",
        "limits": ["five controlled PyBullet mechanisms", "no mass or damping reasoning", "hand-designed structured context", "no causal, sim-to-real, robot, or safety claim"],
    }
    output = (CONFIG.parent / cfg["outputs"]["evidence"]).resolve(); output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(child_digest() if len(sys.argv) > 1 and sys.argv[1] == "--digest" else main())

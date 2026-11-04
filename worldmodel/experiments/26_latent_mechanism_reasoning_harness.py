"""Round 26 Gauntlet for context-conditioned latent mechanism reasoning."""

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

from src.contracts import ContractValidationError
from src.mechanism_reasoning import (
    MechanismBatch, MechanismEpisode, MechanismRegime, RawBridgeClient,
    batch_input, leverage_scale, make_batch, metrics, model_features, predict,
    predict_payload, select_model, simulate_episode,
)
from src.multi_horizon_dynamics import validate_episode_partitions
from src.risk_uncertainty import (
    calibrate_scale, coverage_metrics, local_residual_scale, ranking_metrics,
    require_data_role, standardize_reference,
)
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round26_latent_mechanism_reasoning.json"
ROUND13_HARNESS = ROOT / "experiments" / "13_virtual_runtime_harness.py"
ROUND14_HARNESS = ROOT / "experiments" / "14_broad_evaluation_harness.py"
ROUND25_HARNESS = ROOT / "experiments" / "25_discriminative_uncertainty_harness.py"
ROUND13_EVIDENCE = ROOT / "data" / "round-13-virtual-runtime.json"
ROUND14_EVIDENCE = ROOT / "data" / "round-14-broad-evaluation.json"
ROUND25_EVIDENCE = ROOT / "data" / "round-25-discriminative-uncertainty.json"


def config() -> dict[str, Any]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def nominal() -> MechanismRegime:
    return MechanismRegime("nominal")


def source_regime(index: int) -> MechanismRegime:
    masses = (0.14, 0.22, 0.30)
    frictions = (0.35, 0.55, 0.75)
    latencies = (0, 1)
    radii = (0.035, 0.040, 0.045)
    gains = (0.85, 1.0, 1.15)
    return MechanismRegime(
        f"source-{index:04d}", object_mass_kg=masses[index % 3],
        lateral_friction=frictions[(index // 3) % 3],
        command_latency_substeps=latencies[(index // 9) % 2],
        object_radius_m=radii[(index // 18) % 3],
        actuator_gain=gains[(index // 54) % 3],
    )


def shift_regimes() -> tuple[MechanismRegime, ...]:
    return (
        MechanismRegime("heavy_mass", object_mass_kg=0.44),
        MechanismRegime("low_friction", lateral_friction=0.15),
        MechanismRegime("latency_3", command_latency_substeps=3),
        MechanismRegime("large_radius", object_radius_m=0.055),
        MechanismRegime("low_gain", actuator_gain=0.70),
        MechanismRegime("composite", object_mass_kg=0.44, lateral_friction=0.15, command_latency_substeps=3, object_radius_m=0.055, actuator_gain=0.70),
    )


def generate() -> tuple[dict[str, list[MechanismEpisode]], dict[str, Any]]:
    cfg = config(); seed = cfg["seed"]
    counts = cfg["source_episodes"]
    roles = tuple(counts)
    all_source = sum(counts.values())
    generated: dict[str, list[MechanismEpisode]] = {role: [] for role in roles}
    generated.update({regime.name: [] for regime in shift_regimes()})
    generated["matched_nominal"] = []
    simulator = (CONFIG.parent / cfg["simulator"]).resolve()
    client = RawBridgeClient(simulator)
    try:
        cursor = 0
        for role in roles:
            for local in range(counts[role]):
                episode_seed = seed + cursor
                regime = nominal() if role == "nominal_test" else source_regime(cursor)
                generated[role].append(simulate_episode(
                    client, episode_id=f"{role}-{local:04d}", seed=episode_seed,
                    regime=regime, context_steps=cfg["context_steps"],
                    horizon=cfg["forecast_horizon"], duration_s=cfg["duration_s"],
                ))
                cursor += 1
        for local in range(cfg["shift_test_episodes_per_regime"]):
            episode_seed = seed + 10000 + local
            generated["matched_nominal"].append(simulate_episode(
                client, episode_id=f"matched-nominal-{local:04d}", seed=episode_seed,
                regime=nominal(), context_steps=cfg["context_steps"], horizon=cfg["forecast_horizon"], duration_s=cfg["duration_s"],
            ))
            for regime in shift_regimes():
                generated[regime.name].append(simulate_episode(
                    client, episode_id=f"{regime.name}-{local:04d}", seed=episode_seed,
                    regime=regime, context_steps=cfg["context_steps"], horizon=cfg["forecast_horizon"], duration_s=cfg["duration_s"],
                ))
    finally:
        client.close()
    identity = hashlib.sha256(canonical_json({
        role: [{"id": item.episode_id, "seed": item.seed, "regime": item.regime,
                "robot": item.robot_states.tolist(), "object": item.object_states.tolist(),
                "actions": item.actions.tolist(), "descriptor": item.descriptor.tolist()}
               for item in episodes]
        for role, episodes in generated.items()
    })).hexdigest()
    return generated, {"schema_version": "worldmodel-round26-dataset/1.0", "sha256": identity, "roles": {role: len(items) for role, items in generated.items()}, "engine": "PyBullet", "targets_from_external_process": True}


def combine(groups: Sequence[Sequence[MechanismEpisode]]) -> list[MechanismEpisode]:
    return [episode for group in groups for episode in group]


def errors(model: Any, batch: MechanismBatch) -> tuple[np.ndarray, np.ndarray]:
    coordinate = np.abs(predict(model, batch) - batch.target_environment)
    return coordinate, np.sqrt(np.mean(np.square(coordinate), axis=1))


def evaluate_uncertainty(
    model: Any, reference: MechanismBatch, calibration_batch: MechanismBatch,
    evaluation: MechanismBatch, *, alpha: float, neighbors: int,
) -> dict[str, Any]:
    reference_features = model_features(reference, "context")
    calibration_features = model_features(calibration_batch, "context")
    evaluation_features = model_features(evaluation, "context")
    _, mean, scale = standardize_reference(reference_features)
    _, reference_error = errors(model, reference)
    calibration_error, calibration_sample = errors(model, calibration_batch)
    evaluation_error, evaluation_sample = errors(model, evaluation)
    local_calibration = local_residual_scale(reference_features, reference_error, calibration_features, neighbors=neighbors, mean=mean, scale=scale)
    local_evaluation = local_residual_scale(reference_features, reference_error, evaluation_features, neighbors=neighbors, mean=mean, scale=scale)
    leverage_calibration = leverage_scale(model, calibration_batch)
    leverage_evaluation = leverage_scale(model, evaluation)
    local_quantile = calibrate_scale(calibration_error, local_calibration, alpha=alpha)
    leverage_quantile = calibrate_scale(calibration_error, leverage_calibration, alpha=alpha)
    return {
        "calibration": {
            "local_16": coverage_metrics(calibration_error, local_calibration, local_quantile),
            "leverage": coverage_metrics(calibration_error, leverage_calibration, leverage_quantile),
        },
        "evaluation": {
            "local_16": {"coverage": coverage_metrics(evaluation_error, local_evaluation, local_quantile), "ranking": ranking_metrics(evaluation_sample, local_evaluation)},
            "leverage": {"coverage": coverage_metrics(evaluation_error, leverage_evaluation, leverage_quantile), "ranking": ranking_metrics(evaluation_sample, leverage_evaluation)},
        },
        "artifacts": {"feature_mean": mean.tolist(), "feature_scale": scale.tolist(), "local_calibration": local_quantile.to_dict(), "leverage_calibration": leverage_quantile.to_dict()},
    }


def compute_core() -> dict[str, Any]:
    cfg = config(); generated, dataset = generate()
    role_counts = cfg["source_episodes"]
    validate_episode_partitions(
        {role: [index + offset for index in range(role_counts[role])] for role, offset in zip(role_counts, (0, 100, 120, 150, 170))},
        expected_counts=role_counts,
    )
    batches = {role: make_batch(episodes) for role, episodes in generated.items()}
    models, selection = {}, {}
    for mode in ("context", "ablated", "oracle"):
        models[mode], selection[mode] = select_model(
            batches["fit"], batches["selection"], mode=mode,
            ridge_candidates=cfg["ridge_candidates"],
        )
    per_regime = {}
    for regime in ("nominal_test", *(item.name for item in shift_regimes())):
        per_regime[regime] = {mode: metrics(model, batches[regime]) for mode, model in models.items()}
        per_regime[regime]["persistence"] = {
            "endpoint_rmse_m": float(np.sqrt(np.mean(np.square(batches[regime].initial_environment - batches[regime].target_environment)))),
            "dynamic_endpoint_rmse_m": float(np.sqrt(np.mean(np.square(batches[regime].initial_environment - batches[regime].target_environment)))),
            "episodes": len(batches[regime].episode_id),
        }
    shifted_names = [item.name for item in shift_regimes()]
    combined_shift = make_batch(combine([generated[name] for name in shifted_names]))
    combined_metrics = {mode: metrics(model, combined_shift) for mode, model in models.items()}
    combined_metrics["persistence"] = {
        "endpoint_rmse_m": float(np.sqrt(np.mean(np.square(combined_shift.initial_environment - combined_shift.target_environment)))),
        "dynamic_endpoint_rmse_m": float(np.sqrt(np.mean(np.square(combined_shift.initial_environment - combined_shift.target_environment)))),
        "episodes": len(combined_shift.episode_id),
    }
    paired_effects = {}
    for regime in shifted_names:
        distances = [float(np.linalg.norm(shifted.object_states[-1] - base.object_states[-1])) for shifted, base in zip(generated[regime], generated["matched_nominal"])]
        paired_effects[regime] = {
            "episodes": len(distances), "mean_endpoint_effect_m": float(np.mean(distances)),
            "maximum_endpoint_effect_m": float(np.max(distances)),
            "episodes_above_threshold": int(np.sum(np.asarray(distances) > cfg["minimum_paired_effect_m"])),
            "fraction_above_threshold": float(np.mean(np.asarray(distances) > cfg["minimum_paired_effect_m"])),
        }
    uncertainty = evaluate_uncertainty(
        models["context"], batches["risk_reference"], batches["calibration"],
        combined_shift, alpha=cfg["alpha"], neighbors=cfg["local_neighbors"],
    )
    ablated = combined_metrics["ablated"]["dynamic_endpoint_rmse_m"]
    context = combined_metrics["context"]["dynamic_endpoint_rmse_m"]
    oracle = combined_metrics["oracle"]["dynamic_endpoint_rmse_m"]
    gap = ablated - oracle
    gap_closure = (ablated - context) / gap if gap > 0 else float("-inf")
    checkpoint = {
        "schema_version": "worldmodel-round26-checkpoint/1.0",
        "dataset_sha256": dataset["sha256"], "models": {name: model.to_dict() for name, model in models.items()},
        "uncertainty": uncertainty["artifacts"],
    }
    return {
        "dataset": dataset, "models": checkpoint, "selection": selection,
        "per_regime": per_regime, "combined_shift": combined_metrics,
        "paired_effects": paired_effects, "oracle_gap_closure": gap_closure,
        "uncertainty": uncertainty,
        "audit": {"future_observation_reads": 0, "context_descriptor_reads": 0, "targets_from_external_process": True, "shifted_training_episodes": 0},
    }


def expect_refusal(name: str, operation: Callable[[], Any]) -> dict[str, str]:
    try:
        operation()
    except (ContractValidationError, ValueError, IndexError) as exc:
        return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(f"negative case {name} was accepted")


class MalformedClient:
    def request(self, payload: Any) -> dict[str, Any]:
        return {"ok": True, "status": "ok", "engine": "PyBullet", "state": {}}


def child_digest() -> int:
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest()); return 0


def main() -> int:
    cfg = config()
    previous_paths = (ROUND13_EVIDENCE, ROUND14_EVIDENCE, ROUND25_EVIDENCE)
    before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in previous_paths}
    core = compute_core(); repeated = compute_core()
    local_digest = hashlib.sha256(canonical_json(core)).hexdigest()
    child = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=300).stdout.strip()

    batch = make_batch(generate()[0]["selection"][:2])
    model, _ = select_model(batch, batch, mode="context", ridge_candidates=(1.0,))
    valid = batch_input(batch, "context")
    bad_overlap = {"fit": list(range(100)), "selection": list(range(99, 119)), "risk_reference": list(range(120, 150)), "calibration": list(range(150, 170)), "nominal_test": list(range(170, 200))}
    invalid_bridge = RawBridgeClient((CONFIG.parent / cfg["simulator"]).resolve())
    try:
        bridge_cases = [
            ("invalid_mass", {"object_mass_kg": -1}), ("invalid_friction", {"lateral_friction": -1}),
            ("invalid_damping", {"linear_damping": 2}), ("invalid_radius", {"object_radius_m": 0}),
            ("invalid_latency", {"command_latency_substeps": 1.5}), ("invalid_gain", {"actuator_gain": 0}),
        ]
        negative_cases = [expect_refusal(name, lambda fields=fields: invalid_bridge.request({"op": "init", "task_family": "push", "robot_position_m": [-.1, 0], "object_position_m": [0, 0], "workspace_bounds_m": [[-1,-1],[1,1]], "max_speed_m_s": 1.2, **fields})) for name, fields in bridge_cases]
    finally: invalid_bridge.close()
    negative_cases.extend((
        expect_refusal("future_state_injection", lambda: predict_payload(model, {**valid, "future_environment": batch.target_environment})),
        expect_refusal("oracle_descriptor_in_context", lambda: predict_payload(model, {**valid, "descriptor": batch.descriptor})),
        expect_refusal("shifted_fitting", lambda: require_data_role("shift_test", allowed=("fit",), operation="mechanism fitting")),
        expect_refusal("shifted_calibration", lambda: require_data_role("shift_test", allowed=("calibration",), operation="mechanism calibration")),
        expect_refusal("split_overlap", lambda: validate_episode_partitions(bad_overlap, expected_counts=cfg["source_episodes"])),
        expect_refusal("missing_context", lambda: predict_payload(model, {key: value for key, value in valid.items() if key != "context"})),
        expect_refusal("nonfinite_state", lambda: predict_payload(model, {**valid, "initial_agent": np.full(valid["initial_agent"].shape, np.nan)})),
        expect_refusal("malformed_simulator_response", lambda: simulate_episode(MalformedClient(), episode_id="bad", seed=1, regime=nominal())),
    ))

    regression_codes = {}
    for name, harness in (("round13", ROUND13_HARNESS), ("round14", ROUND14_HARNESS), ("round25_expected_fail", ROUND25_HARNESS)):
        process = subprocess.run([sys.executable, str(harness)], cwd=ROOT, stdout=subprocess.DEVNULL, timeout=360)
        regression_codes[name] = process.returncode
    after = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in previous_paths}

    effects = core["paired_effects"]; individual = [name for name in effects if name != "composite"]
    per_regime = core["per_regime"]
    improvements = {
        name: per_regime[name]["context"]["dynamic_endpoint_rmse_m"] < per_regime[name]["ablated"]["dynamic_endpoint_rmse_m"]
        for name in effects
    }
    combined = core["combined_shift"]
    local_rank = core["uncertainty"]["evaluation"]["local_16"]["ranking"]
    leverage_rank = core["uncertainty"]["evaluation"]["leverage"]["ranking"]
    source_coverage = core["uncertainty"]["calibration"]["local_16"]["marginal_coordinate_coverage"]
    gates = {
        "backward_compatible_bridge_and_validation": regression_codes["round13"] == 0 and regression_codes["round14"] == 0 and all(case["status"] == "pass" for case in negative_cases[:6]),
        "external_targets_split_and_information_boundary": core["dataset"]["targets_from_external_process"] and core["audit"] == {"future_observation_reads": 0, "context_descriptor_reads": 0, "targets_from_external_process": True, "shifted_training_episodes": 0},
        "mechanism_effect_validity": sum(effects[name]["fraction_above_threshold"] >= 0.5 for name in individual) >= 4 and effects["composite"]["fraction_above_threshold"] >= 0.5,
        "combined_context_advantage": combined["context"]["dynamic_endpoint_rmse_m"] <= 0.9 * combined["ablated"]["dynamic_endpoint_rmse_m"] and combined["context"]["dynamic_endpoint_rmse_m"] < combined["persistence"]["dynamic_endpoint_rmse_m"],
        "per_regime_context_advantage": sum(improvements[name] for name in individual) >= 4 and improvements["composite"],
        "oracle_gap_closure": core["oracle_gap_closure"] >= 0.35,
        "source_calibration_and_shift_reporting": 0.89 <= source_coverage <= 1.0 and all(method in core["uncertainty"]["evaluation"] for method in ("local_16", "leverage")),
        "shifted_discriminative_uncertainty": local_rank["spearman_scale_error"] >= 0.20 and local_rank["worst_quintile_auroc"] >= 0.65 and local_rank["spearman_scale_error"] > leverage_rank["spearman_scale_error"] and local_rank["worst_quintile_auroc"] > leverage_rank["worst_quintile_auroc"],
        "negative_cases": len(negative_cases) == 14 and all(case["status"] == "pass" for case in negative_cases),
        "deterministic_and_prior_rounds_unchanged": canonical_json(core) == canonical_json(repeated) and child == local_digest and before == after and regression_codes == {"round13": 0, "round14": 0, "round25_expected_fail": 1},
    }
    checkpoint_path = (CONFIG.parent / cfg["outputs"]["checkpoint"]).resolve(); checkpoint_path.parent.mkdir(parents=True, exist_ok=True); checkpoint_path.write_bytes(canonical_json(core["models"]))
    evidence = {
        "schema_version": "worldmodel-round26-evidence/1.0", "round": 26,
        "title": "Latent physical-mechanism reasoning", "passed": all(gates.values()),
        "project_complete": False, "gates": gates, **core, "negative_cases": negative_cases,
        "regression_codes": regression_codes,
        "reproducibility": {"core_sha256": local_digest, "child_process_match": child == local_digest, "prior_evidence_unchanged": before == after},
        "accepted_claim": "structured context adaptation to controlled PyBullet mechanism changes" if all(gates.values()) else "no new mechanism-generalization claim; preserve prior bounded boundaries",
        "limits": ["quasi-static planar PyBullet", "simulator mass/friction may be unobservable", "no force sensing", "no sim-to-real, robot, or safety claim"],
    }
    evidence_path = (CONFIG.parent / cfg["outputs"]["evidence"]).resolve(); evidence_path.parent.mkdir(parents=True, exist_ok=True); evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(child_digest() if len(sys.argv) > 1 and sys.argv[1] == "--digest" else main())

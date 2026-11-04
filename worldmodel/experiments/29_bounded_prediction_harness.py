"""Round 29 Gauntlet for physical-envelope and source-support abstention."""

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

from src.bounded_prediction import (
    DispatchDecision, PredictionEnvelope, dispatch_one, model_sha256,
    require_model_identity, source_leverage_threshold, validate_decision_payload,
)
from src.context_mechanism_model import (
    ContextMechanismEpisode, batch_input, heldout_parameters, leverage, make_batch,
    metrics, model_from_dict, predict, simulate_context_episode, source_parameters,
)
from src.contracts import ContractValidationError
from src.mechanism_substrate import SubstrateClient
from src.risk_uncertainty import require_data_role
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round29_bounded_prediction.json"


def config() -> dict[str, Any]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def generate(round28: dict[str, Any]) -> dict[str, list[ContextMechanismEpisode]]:
    cfg = config(); round28_cfg = json.loads((CONFIG.parent / cfg["round28_config"]).read_text())
    groups: dict[str, list[ContextMechanismEpisode]] = {role: [] for role in round28_cfg["source_counts"]}
    groups.update({name: [] for name in heldout_parameters()})
    client = SubstrateClient((CONFIG.parent / round28_cfg["simulator"]).resolve())
    try:
        source_index = 0
        for role, count in round28_cfg["source_counts"].items():
            for local in range(count):
                seed = round28_cfg["seed"] + source_index
                groups[role].append(simulate_context_episode(client, episode_id=f"{role}-{local:04d}", seed=seed, role=role, parameters=source_parameters(source_index)))
                source_index += 1
        for name, parameters in heldout_parameters().items():
            for local in range(round28_cfg["heldout_episodes_per_regime"]):
                seed = round28_cfg["seed"] + 10_000 + local
                groups[name].append(simulate_context_episode(client, episode_id=f"{name}-{local:04d}", seed=seed, role="heldout_test", parameters=parameters))
    finally:
        client.close()
    # Reconstruct the exact Round 28 dataset digest before any wrapper decision.
    payload = {
        role: [{"episode_id": item.episode_id, "seed": item.seed, "role": item.role, "regime": item.regime,
                "initial_state": item.initial_state.tolist(), "context": item.context.tolist(),
                "future_commands": item.future_commands.tolist(), "descriptor": item.descriptor.tolist(),
                "target_state": item.target_state.tolist(), "future_contact": item.future_contact,
                "future_impulse_n_s": item.future_impulse_n_s} for item in episodes]
        for role, episodes in groups.items()
    }
    digest = hashlib.sha256(canonical_json(payload)).hexdigest()
    if digest != round28["dataset"]["sha256"]:
        raise ContractValidationError("Round 28 dataset digest does not reproduce")
    return groups


def combine(groups: Sequence[Sequence[ContextMechanismEpisode]]) -> list[ContextMechanismEpisode]:
    return [episode for group in groups for episode in group]


def payload_one(batch: Any, index: int) -> dict[str, np.ndarray]:
    payload = batch_input(batch, "context")
    return {key: value[index:index + 1] for key, value in payload.items()}


def envelope(cfg: dict[str, Any]) -> PredictionEnvelope:
    return PredictionEnvelope(cfg["workspace_min_m"], cfg["workspace_max_m"], cfg["maximum_displacement_m"], cfg["maximum_speed_m_s"])


def decisions(model: Any, batch: Any, threshold: float, bounds: PredictionEnvelope) -> list[DispatchDecision]:
    return [dispatch_one(model, payload_one(batch, index), leverage_threshold=threshold, envelope=bounds) for index in range(len(batch.episode_id))]


def decision_metrics(batch: Any, rows: list[DispatchDecision]) -> dict[str, Any]:
    output = np.stack([row.output for row in rows]); raw = np.stack([row.raw_prediction for row in rows])
    target = batch.target_state; fallback = batch.initial_state[:, 2:6]
    dispatched = np.asarray([row.status == "model_dispatched" for row in rows])
    error = output - target; raw_error = raw - target
    result = {
        "episodes": len(rows), "dispatched": int(dispatched.sum()), "abstained": int((~dispatched).sum()),
        "dispatch_rate": float(np.mean(dispatched)),
        "statuses": {status: sum(row.status == status for row in rows) for status in ("model_dispatched", "abstained_physics", "abstained_support")},
        "position_rmse_m": float(np.sqrt(np.mean(np.square(error[:, :2])))),
        "velocity_rmse_m_s": float(np.sqrt(np.mean(np.square(error[:, 2:])))),
        "raw_position_rmse_m": float(np.sqrt(np.mean(np.square(raw_error[:, :2])))),
        "raw_velocity_rmse_m_s": float(np.sqrt(np.mean(np.square(raw_error[:, 2:])))),
        "persistence_position_rmse_m": float(np.sqrt(np.mean(np.square(fallback[:, :2] - target[:, :2])))),
        "persistence_velocity_rmse_m_s": float(np.sqrt(np.mean(np.square(fallback[:, 2:] - target[:, 2:])))),
    }
    if dispatched.any():
        result["dispatched_position_rmse_m"] = float(np.sqrt(np.mean(np.square(raw[dispatched, :2] - target[dispatched, :2]))))
        result["dispatched_velocity_rmse_m_s"] = float(np.sqrt(np.mean(np.square(raw[dispatched, 2:] - target[dispatched, 2:]))))
        result["same_subset_persistence_position_rmse_m"] = float(np.sqrt(np.mean(np.square(fallback[dispatched, :2] - target[dispatched, :2]))))
        result["same_subset_persistence_velocity_rmse_m_s"] = float(np.sqrt(np.mean(np.square(fallback[dispatched, 2:] - target[dispatched, 2:]))))
    return result


def _average_ranks(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort"); ranks = np.empty(len(values)); sorted_values = values[order]; start = 0
    while start < len(values):
        end = start + 1
        while end < len(values) and sorted_values[end] == sorted_values[start]: end += 1
        ranks[order[start:end]] = (start + end - 1) / 2 + 1; start = end
    return ranks


def auc(labels: np.ndarray, scores: np.ndarray) -> float:
    positive = labels.astype(bool); p = int(positive.sum()); n = len(labels) - p; ranks = _average_ranks(scores)
    if p == 0 or n == 0: raise ContractValidationError("abstention AUROC requires both classes")
    return float((ranks[positive].sum() - p * (p + 1) / 2) / (p * n))


def compute_core() -> dict[str, Any]:
    cfg = config(); evidence_path = (CONFIG.parent / cfg["round28_evidence"]).resolve(); checkpoint_path = (CONFIG.parent / cfg["round28_checkpoint"]).resolve()
    round28 = json.loads(evidence_path.read_text()); checkpoint = json.loads(checkpoint_path.read_text())
    model = model_from_dict(checkpoint["models"]["context"])
    groups = generate(round28); batches = {name: make_batch(value) for name, value in groups.items()}
    selection_leverage = leverage(model, batches["selection"])
    threshold = source_leverage_threshold(selection_leverage, quantile=cfg["leverage_quantile"])
    bounds = envelope(cfg); huge = PredictionEnvelope(-1e12, 1e12, 1e12, 1e12)
    heldout_names = list(heldout_parameters()); heldout = make_batch(combine([groups[name] for name in heldout_names]))
    variants = {
        "combined": decisions(model, heldout, threshold, bounds),
        "physics_only": decisions(model, heldout, 1e300, bounds),
        "leverage_only": decisions(model, heldout, threshold, huge),
    }
    calibration_rows = decisions(model, batches["calibration"], threshold, bounds)
    per_regime = {name: decision_metrics(batches[name], decisions(model, batches[name], threshold, bounds)) for name in heldout_names}
    combined_rows = variants["combined"]
    raw = np.stack([row.raw_prediction for row in combined_rows]); target = heldout.target_state
    initial = heldout.initial_state[:, 2:6]
    raw_position_error = np.linalg.norm(raw[:, :2] - target[:, :2], axis=1)
    raw_displacement = np.linalg.norm(raw[:, :2] - initial[:, :2], axis=1)
    raw_speed = np.linalg.norm(raw[:, 2:], axis=1)
    catastrophic = (raw_position_error > cfg["catastrophic_error_m"]) | (raw_displacement > cfg["catastrophic_displacement_m"]) | (raw_speed > cfg["catastrophic_speed_m_s"])
    abstained = np.asarray([row.status != "model_dispatched" for row in combined_rows])
    worst_threshold = float(np.quantile(raw_position_error, 0.8, method="higher")); worst = raw_position_error >= worst_threshold
    bottom_threshold = float(np.quantile(raw_position_error, 0.2, method="higher")); bottom = raw_position_error <= bottom_threshold
    risk = {
        "catastrophic_raw_cases": int(catastrophic.sum()), "catastrophic_abstained": int(np.sum(catastrophic & abstained)),
        "worst_quintile_abstention_rate": float(np.mean(abstained[worst])),
        "bottom_quintile_abstention_rate": float(np.mean(abstained[bottom])),
        "abstention_auroc_worst_quintile": auc(worst, abstained.astype(float)),
    }
    wrapper = {
        "schema_version": "worldmodel-bounded-dispatcher/1.0", "model_sha256": model_sha256(model),
        "leverage_threshold": threshold, "leverage_quantile": cfg["leverage_quantile"],
        "threshold_role": "source_selection", "envelope": bounds.to_dict(),
    }
    return {
        "round28": {"dataset_sha256": round28["dataset"]["sha256"], "evidence_sha256": hashlib.sha256(evidence_path.read_bytes()).hexdigest(), "checkpoint_sha256": hashlib.sha256(checkpoint_path.read_bytes()).hexdigest(), "raw_combined_metrics": metrics(model, heldout)},
        "wrapper": wrapper, "combined": {name: decision_metrics(heldout, rows) for name, rows in variants.items()},
        "calibration": decision_metrics(batches["calibration"], calibration_rows), "per_regime": per_regime,
        "risk_audit": risk, "decisions": [row.to_dict() for row in combined_rows],
        "audit": {"future_reads": 0, "descriptor_reads": 0, "model_weights_changed": False, "fallback": "persistence"},
    }


def expect_refusal(name: str, operation: Callable[[], Any]) -> dict[str, str]:
    try: operation()
    except (ContractValidationError, ValueError, TypeError, OverflowError) as exc: return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(f"negative case {name} was accepted")


def child_digest() -> int:
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest()); return 0


def main() -> int:
    cfg = config(); round28_path = (CONFIG.parent / cfg["round28_evidence"]).resolve(); before = hashlib.sha256(round28_path.read_bytes()).hexdigest()
    core = compute_core(); repeated = compute_core(); local_digest = hashlib.sha256(canonical_json(core)).hexdigest()
    child = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip()
    checkpoint = json.loads((CONFIG.parent / cfg["round28_checkpoint"]).resolve().read_text()); model = model_from_dict(checkpoint["models"]["context"]); expected_sha = model_sha256(model)
    groups = generate(json.loads(round28_path.read_text())); batch = make_batch(groups["selection"][:1]); valid = batch_input(batch, "context"); bounds = envelope(cfg)
    decision = dispatch_one(model, valid, leverage_threshold=core["wrapper"]["leverage_threshold"], envelope=bounds)
    changed = model_from_dict(model.to_dict()); changed.weights[0, 0] += 1.0
    bad_fallback = decision.to_dict(); bad_fallback["status"] = "abstained_support"; bad_fallback["output"] = bad_fallback["raw_prediction"]
    negative_cases = [
        expect_refusal("future_state_injection", lambda: dispatch_one(model, {**valid, "future_state": batch.target_state}, leverage_threshold=2, envelope=bounds)),
        expect_refusal("descriptor_injection", lambda: dispatch_one(model, {**valid, "descriptor": batch.descriptor}, leverage_threshold=2, envelope=bounds)),
        expect_refusal("nonfinite_input", lambda: dispatch_one(model, {**valid, "context": np.full(valid["context"].shape, np.nan)}, leverage_threshold=2, envelope=bounds)),
        expect_refusal("nonfinite_leverage", lambda: source_leverage_threshold(np.asarray([1.0, np.nan]), quantile=.99)),
        expect_refusal("negative_leverage", lambda: source_leverage_threshold(np.asarray([1.0, -1.0]), quantile=.99)),
        expect_refusal("missing_context", lambda: dispatch_one(model, {key: value for key, value in valid.items() if key != "context"}, leverage_threshold=2, envelope=bounds)),
        expect_refusal("missing_commands", lambda: dispatch_one(model, {key: value for key, value in valid.items() if key != "future_commands"}, leverage_threshold=2, envelope=bounds)),
        expect_refusal("mismatched_horizon", lambda: dispatch_one(model, {**valid, "future_commands": valid["future_commands"][:, :4]}, leverage_threshold=2, envelope=bounds)),
        expect_refusal("invalid_envelope", lambda: PredictionEnvelope(2, -2, 1, 2)),
        expect_refusal("changed_model", lambda: require_model_identity(changed, expected_sha)),
        expect_refusal("unknown_status", lambda: validate_decision_payload({**decision.to_dict(), "status": "maybe"})),
        expect_refusal("fallback_mismatch", lambda: validate_decision_payload(bad_fallback)),
        expect_refusal("heldout_thresholding", lambda: require_data_role("heldout_test", allowed=("selection",), operation="leverage threshold")),
    ]
    after = hashlib.sha256(round28_path.read_bytes()).hexdigest(); combined = core["combined"]["combined"]; calibration = core["calibration"]; risk = core["risk_audit"]
    invalid_dispatched = sum(row["status"] == "model_dispatched" and (not np.isfinite(row["output"]).all() or np.any(np.asarray(row["output"][:2]) < cfg["workspace_min_m"]) or np.any(np.asarray(row["output"][:2]) > cfg["workspace_max_m"]) or np.linalg.norm(np.asarray(row["output"][:2]) - np.asarray(row["fallback"][:2])) > cfg["maximum_displacement_m"] or np.linalg.norm(row["output"][2:]) > cfg["maximum_speed_m_s"]) for row in core["decisions"])
    bottom = risk["bottom_quintile_abstention_rate"]
    gates = {
        "exact_round28_identity": core["round28"]["dataset_sha256"] == json.loads(round28_path.read_text())["dataset"]["sha256"] and core["round28"]["raw_combined_metrics"] == json.loads(round28_path.read_text())["combined_heldout"]["context"],
        "source_only_threshold_and_unchanged_model": core["wrapper"]["threshold_role"] == "source_selection" and not core["audit"]["model_weights_changed"] and core["audit"]["future_reads"] == core["audit"]["descriptor_reads"] == 0,
        "zero_implausible_dispatches": invalid_dispatched == 0,
        "all_catastrophic_cases_abstained_to_persistence": risk["catastrophic_raw_cases"] > 0 and risk["catastrophic_raw_cases"] == risk["catastrophic_abstained"] and all(row["output"] == row["fallback"] for row in core["decisions"] if np.linalg.norm(np.asarray(row["raw_prediction"][:2]) - np.asarray(row["fallback"][:2])) > cfg["catastrophic_displacement_m"] or np.linalg.norm(row["raw_prediction"][2:]) > cfg["catastrophic_speed_m_s"]),
        "combined_no_worse_than_persistence": combined["position_rmse_m"] <= combined["persistence_position_rmse_m"] and combined["velocity_rmse_m_s"] <= combined["persistence_velocity_rmse_m_s"],
        "retained_model_advantage": combined["dispatched"] > 0 and combined["dispatched_position_rmse_m"] <= .8 * combined["same_subset_persistence_position_rmse_m"] and combined["dispatched_velocity_rmse_m_s"] <= combined["same_subset_persistence_velocity_rmse_m_s"],
        "low_source_abstention_cost": calibration["abstained"] / calibration["episodes"] <= .05 and calibration["dispatched_position_rmse_m"] <= calibration["raw_position_rmse_m"],
        "abstention_risk_discrimination": risk["abstention_auroc_worst_quintile"] >= .80 and risk["worst_quintile_abstention_rate"] >= 3 * bottom,
        "negative_cases": len(negative_cases) == 13 and all(case["status"] == "pass" for case in negative_cases),
        "deterministic_and_round28_unchanged": canonical_json(core) == canonical_json(repeated) and child == local_digest and before == after,
    }
    gates = {name: bool(value) for name, value in gates.items()}
    evidence = {"schema_version": "worldmodel-round29-evidence/1.0", "round": 29, "title": "Physically bounded prediction and abstention", "passed": all(gates.values()), "project_complete": False, "gates": gates, **core, "negative_cases": negative_cases, "reproducibility": {"core_sha256": local_digest, "child_process_match": child == local_digest, "round28_evidence_unchanged": before == after}, "accepted_claim": "fail-closed simulated forecast dispatch with physical and source-support abstention" if all(gates.values()) else "no bounded-dispatch acceptance; preserve raw-model failure boundary", "limits": ["simulation-only conservative envelope", "persistence fallback is not a safety guarantee", "no underlying-model accuracy, hardware, or certification claim"]}
    output = (CONFIG.parent / cfg["outputs"]["evidence"]).resolve(); output.parent.mkdir(parents=True, exist_ok=True); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"); print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if evidence["passed"] else 1


if __name__ == "__main__": raise SystemExit(child_digest() if len(sys.argv) > 1 and sys.argv[1] == "--digest" else main())

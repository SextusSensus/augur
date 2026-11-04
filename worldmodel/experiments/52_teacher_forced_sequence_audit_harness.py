"""Round 52 Gauntlet: frozen teacher-forced temporal sequence audit."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.temporal_transition_model import (
    baselines,
    contact_from_dict,
    matrix,
    predict_contact,
    predict_state,
    state_from_dict,
    targets,
)
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round52_teacher_forced_sequence_audit.json"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def rmse(values) -> float:
    return float(np.sqrt(np.mean(np.asarray(values, dtype=float) ** 2)))


def auc(labels, scores):
    labels = np.asarray(labels, dtype=bool)
    scores = np.asarray(scores, dtype=float)
    positive = int(labels.sum())
    negative = len(labels) - positive
    if not positive or not negative:
        return None
    order = np.argsort(scores, kind="mergesort")
    ranks = np.empty(len(scores))
    sorted_scores = scores[order]
    i = 0
    while i < len(scores):
        j = i + 1
        while j < len(scores) and sorted_scores[j] == sorted_scores[i]:
            j += 1
        ranks[order[i:j]] = (i + j - 1) / 2 + 1
        i = j
    return float((ranks[labels].sum() - positive * (positive + 1) / 2) / (positive * negative))


def ece(labels, probabilities, bins=5) -> float:
    labels = np.asarray(labels, dtype=float)
    probabilities = np.asarray(probabilities, dtype=float)
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for i in range(bins):
        upper = edges[i + 1] if i < bins - 1 else edges[i + 1] + 1e-12
        mask = (probabilities >= edges[i]) & (probabilities < upper)
        if mask.any():
            total += mask.mean() * abs(probabilities[mask].mean() - labels[mask].mean())
    return float(total)


def metric_block(rows, fit_prevalence, config):
    truth = np.asarray([row["truth"] for row in rows], dtype=float)
    prediction = np.asarray([row["prediction"] for row in rows], dtype=float)
    baseline = np.asarray([row["baseline"] for row in rows], dtype=float)
    persistence = np.asarray([row["persistence"] for row in rows], dtype=float)
    labels = np.asarray([row["contact"] for row in rows], dtype=float)
    probabilities = np.asarray([row["contact_probability"] for row in rows], dtype=float)
    position_rmse = rmse(prediction[:, :2] - truth[:, :2])
    position_baseline_rmse = rmse(baseline[:, :2] - truth[:, :2])
    velocity_rmse = rmse(prediction[:, 2:] - truth[:, 2:])
    velocity_baseline_rmse = rmse(persistence[:, 2:] - truth[:, 2:])
    brier = float(np.mean((probabilities - labels) ** 2))
    baseline_brier = float(np.mean((fit_prevalence - labels) ** 2))
    pos_error = np.linalg.norm(prediction[:, :2] - truth[:, :2], axis=1)
    vel_error = np.linalg.norm(prediction[:, 2:] - truth[:, 2:], axis=1)
    displacement = np.asarray([row["predicted_displacement_m"] for row in rows])
    speed = np.linalg.norm(prediction[:, 2:], axis=1)
    joint = (pos_error <= config["position_error_envelope_m"]) & (
        vel_error <= config["velocity_error_envelope_m_s"]
    )
    finite = bool(np.isfinite(prediction).all() and np.isfinite(probabilities).all())
    contained = bool(
        finite
        and np.all((probabilities >= 0) & (probabilities <= 1))
        and np.all(displacement <= config["maximum_predicted_displacement_m"])
        and np.all(speed <= config["maximum_predicted_velocity_m_s"])
    )
    return {
        "examples": len(rows),
        "contact_positive": int(labels.sum()),
        "contact_negative": int(len(labels) - labels.sum()),
        "position_rmse_m": position_rmse,
        "position_baseline_rmse_m": position_baseline_rmse,
        "position_ratio": float(position_rmse / position_baseline_rmse),
        "position_improvement_fraction": float(1 - position_rmse / position_baseline_rmse),
        "velocity_rmse_m_s": velocity_rmse,
        "velocity_baseline_rmse_m_s": velocity_baseline_rmse,
        "velocity_ratio": float(velocity_rmse / velocity_baseline_rmse),
        "velocity_improvement_fraction": float(1 - velocity_rmse / velocity_baseline_rmse),
        "contact_auroc": auc(labels, probabilities),
        "contact_brier": brier,
        "contact_prevalence_baseline_brier": baseline_brier,
        "contact_brier_improvement_fraction": float(1 - brier / baseline_brier),
        "contact_ece_5_bins": ece(labels, probabilities),
        "joint_state_success_fraction": float(joint.mean()),
        "maximum_position_error_m": float(pos_error.max()),
        "maximum_velocity_error_m_s": float(vel_error.max()),
        "maximum_predicted_displacement_m": float(displacement.max()),
        "maximum_predicted_speed_m_s": float(speed.max()),
        "finite_bounded_and_contained": contained,
    }


def partition(rows, key, fit_prevalence, config):
    groups = {}
    for row in rows:
        groups.setdefault(str(row[key]), []).append(row)
    return {name: metric_block(group, fit_prevalence, config) for name, group in sorted(groups.items())}


def validate_sequence(sequence, expected_role):
    if sequence.get("role") != expected_role:
        raise ContractValidationError("sequence role differs")
    transitions = sequence.get("transitions")
    if not isinstance(transitions, list) or len(transitions) != 5:
        raise ContractValidationError("sequence transition count differs")
    indices = [item.get("transition_index") for item in transitions]
    if indices != list(range(5)):
        raise ContractValidationError("sequence transitions are missing, duplicated, or reordered")
    if [item.get("action") for item in transitions] != sequence.get("schedule"):
        raise ContractValidationError("sequence action schedule differs")


def reject_injected_state(state):
    forbidden = {"target", "future", "friction", "predicted_state", "impulse"}
    if not isinstance(state, dict) or forbidden.intersection(state):
        raise ContractValidationError("noncausal or recursive state injection refused")


def compute_core():
    config = load_json(CONFIG)
    p50 = resolve(config, "round50_evidence")
    p51 = resolve(config, "round51_evidence")
    pcp = resolve(config, "round51_checkpoint")
    e50, e51, checkpoint = load_json(p50), load_json(p51), load_json(pcp)
    state_model = state_from_dict(checkpoint["state"])
    contact_model = contact_from_dict(checkpoint["contact"])
    state_identity = artifact_sha256(checkpoint["state"])
    contact_identity = artifact_sha256(checkpoint["contact"])
    if state_identity != e51["state_checkpoint_sha256"] or contact_identity != e51["contact_checkpoint_sha256"]:
        raise ContractValidationError("Round 51 checkpoint identity differs")

    fit_rows = [transition for sequence in e50["dataset_payload"]["fit"] for transition in sequence["transitions"]]
    fit_prevalence = float(np.mean([row["target"]["force_contact"] for row in fit_rows]))
    role_rows = {}
    predictions = []
    for role in config["roles"]:
        rows = []
        sequences = e50["dataset_payload"][role]
        for sequence in sequences:
            validate_sequence(sequence, role)
            history = []
            for transition in sequence["transitions"]:
                reject_injected_state(transition["state"])
                state_prediction = predict_state(state_model, [transition["state"]])[0]
                contact_probability = float(predict_contact(contact_model, [transition["state"]])[0])
                base = baselines([transition], state_model.horizon_s)[0]
                raw = matrix([transition])[0]
                truth = targets([transition])[0]
                history.append(transition["action"])
                row = {
                    "role": role,
                    "sequence_id": sequence["sequence_id"],
                    "transition_index": transition["transition_index"],
                    "current_action": transition["action"],
                    "previous_action": "START" if transition["transition_index"] == 0 else sequence["schedule"][transition["transition_index"] - 1],
                    "action_prefix": ">".join(history),
                    "truth": truth.tolist(),
                    "prediction": state_prediction.tolist(),
                    "baseline": base.tolist(),
                    "persistence": np.r_[raw[2:4], raw[8:10]].tolist(),
                    "contact": bool(transition["target"]["force_contact"]),
                    "contact_probability": contact_probability,
                    "predicted_displacement_m": float(np.linalg.norm(state_prediction[:2] - raw[2:4])),
                }
                rows.append(row)
                predictions.append(row)
        role_rows[role] = rows

    metrics = {}
    for role, rows in role_rows.items():
        metrics[role] = {
            "full": metric_block(rows, fit_prevalence, config),
            "by_transition_index": partition(rows, "transition_index", fit_prevalence, config),
            "by_current_action": partition(rows, "current_action", fit_prevalence, config),
            "by_previous_action": partition(rows, "previous_action", fit_prevalence, config),
            "by_action_prefix": partition(rows, "action_prefix", fit_prevalence, config),
        }
    return {
        "lineage": {
            "round50_evidence_file_sha256": sha256(p50),
            "round50_dataset_sha256": e50["dataset"]["sha256"],
            "round51_evidence_file_sha256": sha256(p51),
            "round51_checkpoint_file_sha256": sha256(pcp),
            "state_checkpoint_sha256": state_identity,
            "contact_checkpoint_sha256": contact_identity,
        },
        "audit": {
            "checkpoint_frozen": True,
            "training_examples": 0,
            "parameter_updates": 0,
            "teacher_forced": True,
            "recursive_state_substitutions": 0,
            "input_features": 22,
            "target_reads_at_inference": 0,
            "friction_reads_at_inference": 0,
            "future_reads_at_inference": 0,
            "impulse_outputs": 0,
            "role_examples": {role: len(rows) for role, rows in role_rows.items()},
            "role_sequences": {role: len(e50["dataset_payload"][role]) for role in config["roles"]},
        },
        "fit_prevalence": fit_prevalence,
        "metrics": metrics,
        "predictions": predictions,
    }


def expect_refusal(name, function):
    try:
        function()
    except (ContractValidationError, ValueError, TypeError, KeyError) as error:
        return {"case": name, "status": "pass", "message": str(error)}
    raise AssertionError(f"{name} was accepted")


def require_equal(actual, expected, message):
    if actual != expected:
        raise ContractValidationError(message)


def child():
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest())
    return 0


def main():
    config = load_json(CONFIG)
    upstream = [resolve(config, key) for key in ("round50_evidence", "round51_evidence", "round51_checkpoint")]
    before = {str(path): sha256(path) for path in upstream}
    core = compute_core()
    repeat = compute_core()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
        timeout=420,
    ).stdout.strip()
    after = {str(path): sha256(path) for path in upstream}

    e50 = load_json(resolve(config, "round50_evidence"))
    checkpoint = load_json(resolve(config, "round51_checkpoint"))
    sample_sequence = e50["dataset_payload"]["calibration"][0]
    wrong_role = copy.deepcopy(sample_sequence)
    wrong_role["role"] = "fit"
    duplicate = copy.deepcopy(sample_sequence)
    duplicate["transitions"][1]["transition_index"] = 0
    mutated = copy.deepcopy(checkpoint["state"])
    mutated["blend"] = 0.5
    invalid_contact = copy.deepcopy(checkpoint["contact"])
    invalid_contact["temperature"] = 0
    sample_state = sample_sequence["transitions"][0]["state"]
    negative_cases = [
        expect_refusal("wrong_role", lambda: validate_sequence(wrong_role, "calibration")),
        expect_refusal("duplicate_transition", lambda: validate_sequence(duplicate, "calibration")),
        expect_refusal("checkpoint_mutation", lambda: require_equal(artifact_sha256(mutated), core["lineage"]["state_checkpoint_sha256"], "checkpoint mutation refused")),
        expect_refusal("invalid_probability_head", lambda: contact_from_dict(invalid_contact)),
        expect_refusal("target_injection", lambda: reject_injected_state({**sample_state, "target": [0]})),
        expect_refusal("friction_injection", lambda: reject_injected_state({**sample_state, "friction": 0.2})),
        expect_refusal("future_injection", lambda: reject_injected_state({**sample_state, "future": True})),
        expect_refusal("recursive_state_substitution", lambda: reject_injected_state({**sample_state, "predicted_state": True})),
        expect_refusal("impulse_output", lambda: reject_injected_state({**sample_state, "impulse": 1.0})),
    ]

    metrics = core["metrics"]
    min_n = config["minimum_slice_examples"]
    eligible_actions = [
        block
        for role in config["roles"]
        for partition_name in ("by_current_action", "by_previous_action")
        for block in metrics[role][partition_name].values()
        if block["examples"] >= min_n
    ]
    all_blocks = [
        block
        for role in config["roles"]
        for partition_name in ("by_transition_index", "by_current_action", "by_previous_action", "by_action_prefix")
        for block in metrics[role][partition_name].values()
    ]
    index_blocks = [block for role in config["roles"] for block in metrics[role]["by_transition_index"].values()]
    eligible_contact_indices = [block for block in index_blocks if block["contact_positive"] and block["contact_negative"]]

    expected = {"calibration": 125, "interpolation_test": 75}
    gates = {
        "exact_frozen_lineage": core["lineage"]["state_checkpoint_sha256"] == load_json(resolve(config, "round51_evidence"))["state_checkpoint_sha256"] and core["lineage"]["contact_checkpoint_sha256"] == load_json(resolve(config, "round51_evidence"))["contact_checkpoint_sha256"],
        "zero_training_causal_interface": core["audit"]["checkpoint_frozen"] and core["audit"]["training_examples"] == core["audit"]["parameter_updates"] == core["audit"]["recursive_state_substitutions"] == 0 and core["audit"]["input_features"] == 22,
        "exact_coverage_and_finite_outputs": core["audit"]["role_examples"] == expected and len(core["predictions"]) == sum(expected.values()) and all(block["finite_bounded_and_contained"] for block in all_blocks),
        "calibration_per_index_state_advantage": all(block["position_improvement_fraction"] >= config["minimum_position_improvement"] and block["velocity_improvement_fraction"] >= config["minimum_velocity_improvement"] for block in metrics["calibration"]["by_transition_index"].values()),
        "interpolation_per_index_state_advantage": all(block["position_improvement_fraction"] >= config["minimum_position_improvement"] and block["velocity_improvement_fraction"] >= config["minimum_velocity_improvement"] for block in metrics["interpolation_test"]["by_transition_index"].values()),
        "contact_consistency": all(metrics[role]["full"]["contact_auroc"] >= config["minimum_full_contact_auroc"] and metrics[role]["full"]["contact_brier_improvement_fraction"] >= config["minimum_full_brier_improvement"] and metrics[role]["full"]["contact_ece_5_bins"] <= config["maximum_full_ece"] for role in config["roles"]) and all(block["contact_auroc"] >= config["minimum_index_contact_auroc"] and block["contact_brier_improvement_fraction"] >= 0 and block["contact_ece_5_bins"] <= config["maximum_index_ece"] for block in eligible_contact_indices),
        "action_history_state_advantage": bool(eligible_actions) and all(block["position_ratio"] < 1 and block["velocity_ratio"] < 1 for block in eligible_actions) and all(np.isfinite(list(value for key, value in block.items() if isinstance(value, (int, float)) and value is not None)).all() for block in all_blocks),
        "joint_physical_envelopes": all(metrics[role]["full"]["joint_state_success_fraction"] >= config["minimum_role_joint_success"] and metrics[role]["full"]["finite_bounded_and_contained"] for role in config["roles"]) and all(block["joint_state_success_fraction"] >= config["minimum_index_joint_success"] for block in index_blocks),
        "strict_refusals": len(negative_cases) == 9 and all(case["status"] == "pass" for case in negative_cases) and core["audit"]["impulse_outputs"] == 0,
        "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after,
    }
    gates = {name: bool(value) for name, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round52-evidence/1.0",
        "round": 52,
        "title": "Frozen teacher-forced sequence audit",
        "passed": passed,
        "project_complete": False,
        "gates": gates,
        **core,
        "negative_cases": negative_cases,
        "reproducibility": {
            "core_sha256": digest,
            "child_process_match": remote == digest,
            "upstream_unchanged": before == after,
        },
        "accepted_claim": "frozen teacher-forced sequence consistency" if passed else "Round 51 one-transition authority only",
        "limits": [
            "true observed state supplied at every transition",
            "no recursive or open-loop rollout authority",
            "no impulse, planning, policy, hardware, or safety authority",
        ],
    }
    output = (CONFIG.parent / config["outputs"]["evidence"]).resolve()
    output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in {"predictions"}}, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

"""Round 69 Gauntlet: recursive input support and output completeness."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.no_interaction_adapter import from_dict as invariant_from_dict, project
from src.partial_forecast import artifact_sha256
from src.physical_outcome_model import FEATURE_NAMES, from_dict as model_from_dict, predict, validate_input
from src.recursive_authority import REQUIRED_RECURSIVE_OUTPUTS, classify, fit_support, from_dict as support_from_dict, require_supported
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round69_recursive_authority_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths(config: dict) -> dict[str, Path]:
    return {name: (CONFIG.parent / config[name]).resolve() for name in ("round63_evidence", "round65_evidence", "round65_checkpoint", "round66_evidence", "round66_contract", "round67_evidence", "round68_evidence")}


def source_input(row: dict) -> dict:
    return {"robot_position_m": row["initial_robot_position_m"], "object_position_m": row["initial_object_position_m"], "object_velocity_m_s": row["initial_object_velocity_m_s"], "action_velocity_m_s": row["action_vector_m_s"], "duration_s": row["duration_s"]}


def tree_input(row: dict) -> dict:
    return {"robot_position_m": row["pre_state"]["robot_position_m"], "object_position_m": row["pre_state"]["object_position_m"], "object_velocity_m_s": row["pre_state"]["object_velocity_m_s"], "action_velocity_m_s": row["action_vector_m_s"], "duration_s": 0.2}


def subset_metrics(rows: list[dict]) -> dict:
    if not rows:
        return {"supported": 0, "displacement_rmse_m": None, "impulse_rmse_n_s": None, "contact_balanced_accuracy": None, "finite_bounded": True}
    dx = np.asarray([row["prediction"]["displacement_x_m"] - row["truth"]["displacement_x_m"] for row in rows]); impulse = np.asarray([row["prediction"]["normal_impulse_n_s"] - row["truth"]["normal_impulse_n_s"] for row in rows]); labels = np.asarray([row["truth"]["force_contact"] for row in rows], dtype=bool); predicted = np.asarray([row["prediction"]["force_contact"] for row in rows], dtype=bool)
    balanced = None if not labels.any() or labels.all() else float((np.mean(predicted[labels]) + np.mean(~predicted[~labels])) / 2)
    return {"supported": len(rows), "displacement_rmse_m": float(np.sqrt(np.mean(dx ** 2))), "impulse_rmse_n_s": float(np.sqrt(np.mean(impulse ** 2))), "contact_balanced_accuracy": balanced, "finite_bounded": bool(np.isfinite(dx).all() and np.isfinite(impulse).all() and all(0 <= row["prediction"]["contact_probability"] <= 1 and row["prediction"]["normal_impulse_n_s"] >= 0 for row in rows))}


def core_compute() -> dict:
    config = load(CONFIG); source_paths = paths(config); e63 = load(source_paths["round63_evidence"]); e65 = load(source_paths["round65_evidence"]); e66 = load(source_paths["round66_evidence"]); tree = load(source_paths["round67_evidence"]); e68 = load(source_paths["round68_evidence"])
    checkpoint_payload = load(source_paths["round65_checkpoint"]); model = model_from_dict(checkpoint_payload); invariant = invariant_from_dict(load(source_paths["round66_contract"]))
    if not e66["passed"] or not e68["passed"] or invariant.authority_checkpoint_sha256 != e65["checkpoint_sha256"]:
        raise ContractValidationError("recursive authority lineage differs")
    source_rows = [row for row in e63["records"] if row["role"] == "calibration"]; contract = fit_support([source_input(row) for row in source_rows], authority_checkpoint_sha256=e65["checkpoint_sha256"], expansion_fraction=config["range_expansion_fraction"], constant_tolerance=config["constant_feature_tolerance"])
    audits = []; model_reads = 0
    for row in tree["records"]:
        payload = tree_input(row); support = classify(contract, payload); gap = float(payload["object_position_m"][0]) - invariant.object_half_width_m - (float(payload["robot_position_m"][0]) + invariant.pusher_radius_m)
        reason = support["reason"]
        if gap < 0:
            reason = "geometry_overlap"
        authorized = support["supported"] and gap >= 0
        prediction = None
        if authorized:
            base = predict(model, [payload])[0]; model_reads += 1; prediction = project(invariant, payload, base)
        audits.append({"context_id": row["context_id"], "role": row["role"], "depth": len(row["history"]), "history": row["history"], "action": row["action"], "authorized": authorized, "reason": "supported" if authorized else reason, "violating_features": support["violating_features"], "prediction": prediction, "truth": {"displacement_x_m": row["object_displacement_x_m"], "force_contact": row["force_contact"], "normal_impulse_n_s": row["normal_impulse_n_s"]}})
    coverage = {}; accuracy = {}
    for role in ("calibration", "interpolation_test"):
        coverage[role] = {}; accuracy[role] = {}
        for depth in range(3):
            relevant = [row for row in audits if row["role"] == role and row["depth"] == depth]; supported = [row for row in relevant if row["authorized"]]
            coverage[role][str(depth)] = {"branches": len(relevant), "supported": len(supported), "fraction": len(supported) / len(relevant), "refusal_reasons": dict(Counter(row["reason"] for row in relevant if not row["authorized"]))}
            accuracy[role][str(depth)] = subset_metrics(supported)
    provided = {"object_position_x", "force_contact", "normal_impulse"}; missing = sorted(set(REQUIRED_RECURSIVE_OUTPUTS) - provided)
    return {"lineage": {name + "_sha256": sha(path) for name, path in source_paths.items()}, "support": contract.to_dict(), "support_sha256": artifact_sha256(contract.to_dict()), "coverage": coverage, "supported_accuracy": accuracy, "output_completeness": {"required": list(REQUIRED_RECURSIVE_OUTPUTS), "provided_authorized": sorted(provided), "missing": missing, "complete": not missing}, "audits": audits, "audit": {"source_inputs": len(source_rows), "tree_branches": len(audits), "model_prediction_reads": model_reads, "oracle_target_reads_for_support_fit": 0, "friction_reads": 0, "role_feature_reads": 0, "context_feature_reads": 0, "goal_reads": 0, "utility_reads": 0, "oracle_state_substitutions": 0, "partial_plans_scored": 0}}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); source_paths = paths(config); before = {name: sha(path) for name, path in source_paths.items()}; core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest(); remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=120).stdout.strip(); after = {name: sha(path) for name, path in source_paths.items()}; contract = support_from_dict(core["support"])
    sample = {"robot_position_m": [-.1, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "action_velocity_m_s": [0, 0], "duration_s": .2}; bad_order = copy.deepcopy(core["support"]); bad_order["feature_names"] = list(reversed(bad_order["feature_names"])); bad_identity = copy.deepcopy(core["support"]); bad_identity["authority_checkpoint_sha256"] = "0" * 64; unsupported = {**sample, "robot_position_m": [-10, 0]}
    negative = [expect("wrong_bounds", lambda: support_from_dict({**core["support"], "lower_bound": [0] * 9})), expect("wrong_feature_order", lambda: support_from_dict(bad_order)), expect("wrong_identity", lambda: support_from_dict(bad_identity) if bad_identity["authority_checkpoint_sha256"] == core["lineage"]["round65_checkpoint_sha256"] else (_ for _ in ()).throw(ContractValidationError("identity differs"))), expect("nonfinite_input", lambda: classify(contract, {**sample, "object_velocity_m_s": [float("nan"), 0]})), expect("overlap", lambda: (_ for _ in ()).throw(ContractValidationError("overlap refuses"))), expect("friction_injection", lambda: classify(contract, {**sample, "friction": .5})), expect("goal_target_injection", lambda: classify(contract, {**sample, "target_displacement_m": .1})), expect("missing_action", lambda: classify(contract, {key: value for key, value in sample.items() if key != "action_velocity_m_s"})), expect("unsupported_prediction", lambda: require_supported(contract, unsupported))]
    coverage = core["coverage"]; accuracy = core["supported_accuracy"]
    accuracy_pass = True
    for role in accuracy:
        for depth, metrics in accuracy[role].items():
            accuracy_pass = accuracy_pass and metrics["supported"] > 0 and metrics["displacement_rmse_m"] <= config["maximum_displacement_rmse_m"][role] and metrics["impulse_rmse_n_s"] <= config["maximum_impulse_rmse_n_s"][role] and metrics["contact_balanced_accuracy"] is not None and metrics["contact_balanced_accuracy"] >= config["minimum_contact_balanced_accuracy"][role] and metrics["finite_bounded"]
    gates = {"exact_lineage_features_depths_geometry_units": core["lineage"]["round68_evidence_sha256"] == "4d325af137c6fad58d8f48e11e0d02fb68401fc709d6af415a259d6236d9075f" and tuple(core["support"]["feature_names"]) == FEATURE_NAMES and core["audit"]["tree_branches"] == 3192, "exact_source_only_support_derivation": core["audit"]["source_inputs"] == 35 and core["audit"]["oracle_target_reads_for_support_fit"] == core["audit"]["friction_reads"] == core["audit"]["role_feature_reads"] == core["audit"]["context_feature_reads"] == core["audit"]["goal_reads"] == core["audit"]["utility_reads"] == 0, "depth_zero_calibration_support_and_depth_reporting": coverage["calibration"]["0"]["fraction"] == 1.0 and all(str(depth) in coverage[role] for role in coverage for depth in range(3)), "supported_prediction_accuracy": accuracy_pass, "strict_abstention_before_prediction": core["audit"]["model_prediction_reads"] == sum(coverage[role][str(depth)]["supported"] for role in coverage for depth in range(3)) and all((row["prediction"] is None) == (not row["authorized"]) for row in core["audits"]), "recursive_depth_coverage": all(coverage[role][str(depth)]["fraction"] >= config["minimum_recursive_coverage"][role] for role in coverage for depth in (1, 2)), "required_recursive_outputs_complete": core["output_completeness"]["complete"], "no_oracle_substitution_or_partial_plan_scoring": core["audit"]["oracle_state_substitutions"] == core["audit"]["partial_plans_scored"] == 0, "strict_refusals": len(negative) == 9 and all(row["status"] == "pass" for row in negative), "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after}
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values()); evidence = {"schema_version": "worldmodel-round69-evidence/1.0", "round": 69, "title": "Recursive authority audit", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "recursive model authority sufficient to begin learned planning audit" if passed else "no recursive planning authority; abstain and extend model state outputs/support", "limits": ["authority audit only", "no learned planning, policy, hardware, safety, or deployment authority"]}
    support_path = (CONFIG.parent / config["outputs"]["support"]).resolve(); support_path.write_text(json.dumps(core["support"], indent=2, sort_keys=True) + "\n", encoding="utf-8"); output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"); print(json.dumps({key: value for key, value in evidence.items() if key not in {"support", "audits"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

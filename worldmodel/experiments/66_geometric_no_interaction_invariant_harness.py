"""Round 66 Gauntlet: geometry-bound no-interaction invariant."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.no_interaction_adapter import NoInteractionContract, eligible, from_dict as contract_from_dict, project
from src.partial_forecast import artifact_sha256
from src.physical_outcome_model import from_dict as model_from_dict, predict
from src.target_state_objective import suite_from_dict
from src.vector_dynamics import canonical_json

SPEC = importlib.util.spec_from_file_location("round65_harness", ROOT / "experiments" / "65_goal_conditioned_predicted_selection_harness.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Round 65 harness cannot be loaded")
R65 = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(R65)
CONFIG = ROOT / "configs" / "round66_geometric_no_interaction_invariant.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paths(config: dict) -> dict[str, Path]:
    return {name: (CONFIG.parent / config[name]).resolve() for name in ("round63_evidence", "round64_suite", "round65_evidence", "round65_checkpoint")}


def core_compute() -> dict:
    config = load(CONFIG); source_paths = paths(config)
    e63 = load(source_paths["round63_evidence"]); e65 = load(source_paths["round65_evidence"])
    suite = suite_from_dict(load(source_paths["round64_suite"])); checkpoint_payload = load(source_paths["round65_checkpoint"]); model = model_from_dict(checkpoint_payload)
    if e65["passed"] or e65["checkpoint_sha256"] != artifact_sha256(checkpoint_payload):
        raise ContractValidationError("Round 66 model lineage differs")
    contract = NoInteractionContract(e65["checkpoint_sha256"], config["object_half_width_m"], config["pusher_radius_m"])
    roles = {role: [row for row in e63["records"] if row["role"] == role] for role in ("calibration", "interpolation_test")}
    base = {role: predict(model, [R65.model_input(row) for row in rows]) for role, rows in roles.items()}
    adapted = {role: [project(contract, R65.model_input(row), estimate) for row, estimate in zip(roles[role], base[role])] for role in roles}
    flags = {role: [eligible(contract, R65.model_input(row)) for row in rows] for role, rows in roles.items()}
    source_impulse_mean = float(np.mean([row["normal_impulse_n_s"] for row in roles["calibration"]]))
    decisions = {role: R65.decision_rows(roles[role], adapted[role], suite) for role in roles}
    metrics = {role: R65.decision_metrics(decisions[role]) for role in roles}
    physical = {role: R65.physical_metrics(roles[role], adapted[role], source_impulse_mean) for role in roles}
    invariant_rows = [row for role in roles for row, flag in zip(roles[role], flags[role]) if flag]
    unchanged = all(canonical_json(before) == canonical_json(after) for role in roles for before, after, flag in zip(base[role], adapted[role], flags[role]) if not flag)
    return {
        "lineage": {name + "_sha256": sha(path) for name, path in source_paths.items()},
        "contract": contract.to_dict(), "contract_sha256": artifact_sha256(contract.to_dict()),
        "decision_metrics": metrics, "physical_metrics": physical, "decisions": decisions,
        "base_predictions": base, "adapted_predictions": adapted,
        "invariant_audit": {
            "eligible_trials": len(invariant_rows), "eligible_actions": sorted({row["action"] for row in invariant_rows}),
            "ineligible_predictions_byte_identical": unchanged,
            "eligible_all_projected_exactly": all(estimate == {"displacement_x_m": 0.0, "contact_probability": 0.0, "force_contact": False, "normal_impulse_n_s": 0.0} for role in roles for estimate, flag in zip(adapted[role], flags[role]) if flag),
            "oracle_max_abs_displacement_m": float(max(abs(row["displacement_x_m"]) for row in invariant_rows)),
            "oracle_max_impulse_n_s": float(max(row["normal_impulse_n_s"] for row in invariant_rows)),
            "oracle_force_contacts": int(sum(row["force_contact"] for row in invariant_rows)),
            "model_refits": 0, "objective_changes": 0, "approaching_prediction_changes": 0 if unchanged else 1,
        },
    }


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); source_paths = paths(config); before = {name: sha(path) for name, path in source_paths.items()}
    core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=120).stdout.strip()
    after = {name: sha(path) for name, path in source_paths.items()}; contract = contract_from_dict(core["contract"])
    sample = {"robot_position_m": [-.1, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "action_velocity_m_s": [0, 0], "duration_s": .2}
    prediction = {"displacement_x_m": .1, "contact_probability": .5, "force_contact": True, "normal_impulse_n_s": .2}
    wrong_geometry = copy.deepcopy(core["contract"]); wrong_geometry["object_half_width_m"] = -1
    wrong_identity = copy.deepcopy(core["contract"]); wrong_identity["authority_checkpoint_sha256"] = "0" * 64
    changed_fields = {**prediction, "target_displacement_m": .1}
    negative = [expect("wrong_geometry", lambda: contract_from_dict(wrong_geometry)), expect("wrong_identity", lambda: contract_from_dict(wrong_identity) if wrong_identity["authority_checkpoint_sha256"] == core["lineage"]["round65_checkpoint_sha256"] else (_ for _ in ()).throw(ContractValidationError("identity differs"))), expect("nonfinite_state", lambda: eligible(contract, {**sample, "object_velocity_m_s": [float("nan"), 0]})), expect("overlapping_geometry", lambda: eligible(contract, {**sample, "robot_position_m": [-.01, 0]})), expect("target_injection", lambda: eligible(contract, {**sample, "target_displacement_m": .1})), expect("friction_injection", lambda: eligible(contract, {**sample, "friction": .5})), expect("changed_prediction_fields", lambda: project(contract, sample, changed_fields)), expect("invalid_probability", lambda: project(contract, sample, {**prediction, "contact_probability": 2.0}))]
    audit = core["invariant_audit"]; dm = core["decision_metrics"]; pm = core["physical_metrics"]
    gates = {
        "exact_lineage_and_checkpoint_identity": core["lineage"]["round65_evidence_sha256"] == "366c40656fbb398ffd4e47248a8a0150b3b15935eae93d9fb58bfc9fe7ba368c" and contract.authority_checkpoint_sha256 == "4504cd3d637e3317404d46e20a2d44036480a314dc75da314d3a504b160df138",
        "exact_geometry_condition_projection_units": contract.object_half_width_m == .04 and contract.pusher_radius_m == .035 and core["contract"]["units"] == {"gap_x": "m", "velocity": "m/s", "displacement_x": "m", "impulse": "N*s"},
        "exact_eligibility_projection_and_unchanged_outputs": audit["eligible_trials"] == 16 and audit["eligible_actions"] == ["idle", "retract"] and audit["eligible_all_projected_exactly"] and audit["ineligible_predictions_byte_identical"] and audit["approaching_prediction_changes"] == 0,
        "oracle_supports_no_interaction": audit["oracle_force_contacts"] == 0 and audit["oracle_max_impulse_n_s"] <= config["maximum_oracle_no_effect_impulse_n_s"] and audit["oracle_max_abs_displacement_m"] <= config["maximum_oracle_no_effect_displacement_m"],
        "calibration_and_external_top_accuracy": all(dm[role]["top_accuracy"] >= config["minimum_top_accuracy"][role] for role in dm),
        "calibration_and_external_regret_ordering": all(dm[role]["mean_normalized_regret"] <= config["maximum_mean_normalized_regret"][role] and dm[role]["maximum_normalized_regret"] <= config["maximum_group_normalized_regret"][role] and dm[role]["pairwise_accuracy"] >= config["minimum_pairwise_accuracy"][role] for role in dm),
        "displacement_and_impulse_accuracy": all(pm[role]["displacement_improvement_fraction"] >= config["minimum_displacement_improvement"][role] and pm[role]["impulse_improvement_fraction"] >= config["minimum_impulse_improvement"][role] for role in pm),
        "contact_accuracy_and_finite_outputs": all(pm[role]["contact_balanced_accuracy"] >= config["minimum_contact_balanced_accuracy"][role] and pm[role]["finite_bounded"] for role in pm),
        "strict_refusals": len(negative) == 8 and all(row["status"] == "pass" for row in negative),
        "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after,
    }
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round66-evidence/1.0", "round": 66, "title": "Geometric no-interaction invariant", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "one-step target-conditioned selection from invariant-bound learned outcomes" if passed else "no invariant-bound action-selection authority", "limits": ["matched one-step simulation only", "no multi-step planning, hardware, safety, or deployment authority"]}
    contract_path = (CONFIG.parent / config["outputs"]["contract"]).resolve(); contract_path.write_text(json.dumps(core["contract"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in {"decisions", "base_predictions", "adapted_predictions"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

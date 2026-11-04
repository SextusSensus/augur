from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.heldout_intervention_validation import HeldoutInterventionValidationError, validate_heldout_interventions
from src.variable_scene_reasoning_contract import canonical

GATE6 = ROOT / "data/round-658-hybrid-contact-identification-evidence.json"
CONTACT = ROOT / "data/round-658-hybrid-contact-identification-certificate.json"
SMOOTH = ROOT / "data/round-658-feasible-parameter-contraction-certificate.json"
RESIDUALS = ROOT / "data/round-658-interval-residual-construction-certificate.json"
POLICY = ROOT / "specs/round658_gate7_heldout_intervention_validation_policy.json"
REQUEST = ROOT / "examples/round658_physical_law_identification/heldout-intervention-validation-request.json"
TRAJECTORIES = REQUEST.parent / "structured-trajectory-evidence.json"
HELDOUT_CONTACT = REQUEST.parent / "heldout-contact-interventions.json"


def build(gate6: Path = GATE6, contact: Path = CONTACT, smooth: Path = SMOOTH, residuals: Path = RESIDUALS, policy: Path = POLICY, request: Path = REQUEST) -> dict:
    return validate_heldout_interventions(gate6, contact, smooth, residuals, policy, request)


def normalized_trajectory_hash(value: dict) -> str:
    normalized = copy.deepcopy(value)
    normalized["trajectories"] = sorted(normalized["trajectories"], key=lambda item: item["trajectory_id"])
    for trajectory in normalized["trajectories"]:
        trajectory["transitions"] = sorted(trajectory["transitions"], key=lambda item: item["sequence_index"])
    return hashlib.sha256(canonical(normalized)).hexdigest()


def normalized_contact_hash(value: dict) -> str:
    normalized = copy.deepcopy(value)
    normalized["cases"] = sorted(normalized["cases"], key=lambda item: item["case_id"])
    return hashlib.sha256(canonical(normalized)).hexdigest()


def main() -> int:
    inputs = (GATE6, CONTACT, SMOOTH, RESIDUALS, POLICY, REQUEST, TRAJECTORIES, HELDOUT_CONTACT)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate6_contact_and_smooth_parameter_receipts_are_self_verified", result["gate_6_evidence_identity"] == "731e109b6d4193a6c9391074bf6ded43f98b640069604b8ae2b537075ddaa3a4" and result["hybrid_contact_identification_receipt_id"] == "f8f3739ffb5d220d810770d5c72f420544c83246fe6432d76e01928ab82b546b" and result["smooth_parameter_contraction_receipt_id"] == "0d4513eec2e92c9d3dbe84112a3bf66515902200e71e235365d4b0dceef83c62")
    check("heldout_smooth_trajectory_is_disjoint_from_two_calibration_trajectories", result["heldout_trajectory_ids"] == ["validation-positive-pulse"] and result["calibration_trajectory_ids"] == ["calibration-alternating-force", "calibration-rest-release"] and not (set(result["heldout_trajectory_ids"]) & set(result["calibration_trajectory_ids"])))
    check("three_heldout_contact_ids_are_disjoint_from_six_identification_events", len(result["heldout_contact_case_ids"]) == 3 and len(result["identified_contact_event_ids"]) == 6 and not (set(result["heldout_contact_case_ids"]) & set(result["identified_contact_event_ids"])))
    check("all_three_unseen_smooth_interventions_are_covered", result["smooth_case_count"] == 3 and all(item["passed"] and item["case_family"] == "smooth_next_velocity" for item in result["smooth_cases"]))
    check("unseen_impact_slide_and_stick_interventions_are_covered", result["contact_case_count"] == 3 and {item["case_family"] for item in result["contact_cases"]} == {"normal_impact", "tangential_slide", "tangential_stick"} and all(item["passed"] for item in result["contact_cases"]))
    check("all_six_observation_intervals_or_capacities_pass", result["heldout_case_count"] == result["heldout_cases_passed"] == 6)
    all_cases = result["smooth_cases"] + result["contact_cases"]
    check("every_identified_prediction_width_is_below_frozen_limit", all(item["identified_width"] <= 0.05 for item in all_cases))
    check("identified_sets_strictly_improve_aggregate_width_over_declared_priors", result["identified_prediction_width_sum"] < result["prior_prediction_width_sum"] and 0.03 < result["aggregate_width_ratio"] < 0.04)
    receipts_valid = True
    for item in all_cases:
        unsigned = dict(item)
        stored = unsigned.pop("case_receipt")
        receipts_valid &= stored == hashlib.sha256(canonical(unsigned)).hexdigest()
    check("all_heldout_case_certificates_are_self_verified", receipts_valid and len({item["case_receipt"] for item in all_cases}) == 6)
    with tempfile.TemporaryDirectory(prefix="wm658-g7-") as temporary:
        directory = Path(temporary)
        trajectories = json.loads(TRAJECTORIES.read_text())
        trajectories["trajectories"].reverse()
        for trajectory in trajectories["trajectories"]:
            trajectory["transitions"].reverse()
        trajectory_path = directory / "trajectories.json"
        trajectory_path.write_bytes(canonical(trajectories))
        heldout = json.loads(HELDOUT_CONTACT.read_text())
        heldout["cases"].reverse()
        heldout_path = directory / "contact.json"
        heldout_path.write_bytes(canonical(heldout))
        request_value = json.loads(REQUEST.read_text())
        request_value["structured_trajectory_file"] = trajectory_path.name
        request_value["heldout_contact_file"] = heldout_path.name
        permuted_request = directory / "permuted-request.json"
        permuted_request.write_bytes(canonical(request_value))
        alternate = build(request=permuted_request)
        check("heldout_storage_permutations_preserve_complete_receipt", alternate["heldout_intervention_validation_receipt_id"] == result["heldout_intervention_validation_receipt_id"])
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_heldout_intervention_validation.py"), "--gate6-evidence", str(GATE6), "--contact-certificate", str(CONTACT), "--smooth-certificate", str(SMOOTH), "--residual-certificate", str(RESIDUALS), "--policy", str(POLICY), "--request", str(REQUEST), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("heldout_intervention_validation_receipt_id") == result["heldout_intervention_validation_receipt_id"] == build()["heldout_intervention_validation_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        base_request = json.loads(REQUEST.read_text())

        def refused_modified(trajectory_mutator=None, contact_mutator=None, request_mutator=None) -> bool:
            trajectory_value = json.loads(TRAJECTORIES.read_text())
            contact_value = json.loads(HELDOUT_CONTACT.read_text())
            request_attack = copy.deepcopy(base_request)
            if trajectory_mutator:
                trajectory_mutator(trajectory_value)
            if contact_mutator:
                contact_mutator(contact_value)
            trajectory_attack = directory / f"trajectory-attack-{len(list(directory.glob('trajectory-attack-*.json')))}.json"
            contact_attack = directory / f"contact-attack-{len(list(directory.glob('contact-attack-*.json')))}.json"
            trajectory_attack.write_bytes(canonical(trajectory_value))
            contact_attack.write_bytes(canonical(contact_value))
            request_attack["structured_trajectory_file"] = trajectory_attack.name
            request_attack["structured_trajectory_content_sha256"] = normalized_trajectory_hash(trajectory_value)
            request_attack["heldout_contact_file"] = contact_attack.name
            request_attack["heldout_contact_content_sha256"] = normalized_contact_hash(contact_value)
            if request_mutator:
                request_mutator(request_attack)
            request_attack_path = directory / f"request-attack-{len(list(directory.glob('request-attack-*.json')))}.json"
            request_attack_path.write_bytes(canonical(request_attack))
            try:
                build(request=request_attack_path)
                return False
            except (HeldoutInterventionValidationError, ValueError, OSError):
                return True

        check("out_of_envelope_smooth_and_contact_outcomes_fail_validation", all((
            refused_modified(trajectory_mutator=lambda value: value["trajectories"][0]["transitions"][0]["state_after"].__setitem__("velocity", [8.0, 9.0])),
            refused_modified(contact_mutator=lambda value: value["cases"][0].__setitem__("observed_post_normal_velocity", [8.0, 9.0])),
        )))
        check("trajectory_and_contact_identity_leakage_fail_closed", all((
            refused_modified(trajectory_mutator=lambda value: value["trajectories"][0].__setitem__("trajectory_id", "calibration-rest-release")),
            refused_modified(contact_mutator=lambda value: value["cases"][0].__setitem__("case_id", "impact-low-speed")),
        )))
        check("heldout_dimension_frame_unknown_case_and_prior_baseline_attacks_fail_closed", all((
            refused_modified(contact_mutator=lambda value: value["cases"][0]["dimensions"].__setitem__("impulse", [1, 0, -1, 0, 0, 0, 0])),
            refused_modified(contact_mutator=lambda value: value["cases"][0]["frames"].__setitem__("normal_velocity", "world")),
            refused_modified(contact_mutator=lambda value: value["cases"][0].__setitem__("case_type", "unknown")),
            refused_modified(request_mutator=lambda value: (value["smooth_prior_baseline"].update({"mass": [1.7993038215455726, 2.1916950719556776], "damping": [0.0, 1.0992276242174321], "stiffness": [3.4974421506795257, 4.502260923885793]}), value["contact_prior_baseline"].update({"coulomb_friction": [0.49625935162094753, 0.5037593984962407], "normal_restitution": [0.39108910891089094, 0.4090909090909092]}))),
        )))
        substitutions = []
        for original, mutator, keyword in (
            (GATE6, lambda value: value.__setitem__("evidence_identity", "0" * 64), "gate6"),
            (CONTACT, lambda value: value["contact_parameter_outer_intervals"].__setitem__("coulomb_friction", [0.0, 1.0]), "contact"),
            (SMOOTH, lambda value: value["contracted_parameter_outer_intervals"].__setitem__("mass", [1.0, 3.0]), "smooth"),
            (RESIDUALS, lambda value: value["constraints"][0].__setitem__("trajectory_id", "invented"), "residuals"),
            (POLICY, lambda value: value["split_invariants"].__setitem__("all_cases_must_pass", False), "policy"),
        ):
            attacked = json.loads(original.read_text())
            mutator(attacked)
            path = directory / f"bad-{keyword}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(**{keyword: path})
                substitutions.append(False)
            except (HeldoutInterventionValidationError, ValueError, OSError, ZeroDivisionError):
                substitutions.append(True)
        check("lineage_parameter_residual_and_policy_substitution_fail_closed", all(substitutions))
        check("heldout_validation_does_not_update_intervals_or_claim_external_authority", result["heldout_intervention_validation_executed"] and not result["identified_intervals_updated_from_heldout"] and not result["external_validation_claimed"] and not any(result[name] for name in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round658.heldout-intervention-validation-evidence.v1", "round": 658, "gate": 7, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate_6_evidence_identity": result["gate_6_evidence_identity"], "hybrid_contact_identification_receipt_id": result["hybrid_contact_identification_receipt_id"], "smooth_parameter_contraction_receipt_id": result["smooth_parameter_contraction_receipt_id"], "heldout_intervention_validation_receipt_id": result["heldout_intervention_validation_receipt_id"], "smooth_case_count": result["smooth_case_count"], "contact_case_count": result["contact_case_count"], "heldout_case_count": result["heldout_case_count"], "heldout_cases_passed": result["heldout_cases_passed"], "aggregate_width_ratio": result["aggregate_width_ratio"], "heldout_intervention_validation_executed": True, "identified_intervals_updated_from_heldout": False, "repository_fixture_only": True, "external_validation_claimed": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-heldout-intervention-validation-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-heldout-intervention-validation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

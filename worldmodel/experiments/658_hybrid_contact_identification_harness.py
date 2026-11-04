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

from src.hybrid_contact_identification import HybridContactIdentificationError, identify_hybrid_contact_parameters
from src.variable_scene_reasoning_contract import canonical

GATE5 = ROOT / "data/round-658-feasible-parameter-contraction-evidence.json"
SMOOTH = ROOT / "data/round-658-feasible-parameter-contraction-certificate.json"
POLICY = ROOT / "specs/round658_gate6_hybrid_contact_identification_policy.json"
REQUEST = ROOT / "examples/round658_physical_law_identification/hybrid-contact-identification-request.json"
CONTACT = REQUEST.parent / "hybrid-contact-evidence.json"


def build(gate5: Path = GATE5, smooth: Path = SMOOTH, policy: Path = POLICY, request: Path = REQUEST) -> dict:
    return identify_hybrid_contact_parameters(gate5, smooth, policy, request)


def main() -> int:
    inputs = (GATE5, SMOOTH, POLICY, REQUEST, CONTACT)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate5_smooth_parameter_evidence_and_certificate_are_self_verified", result["gate_5_evidence_identity"] == "bc4561f3b17907595464b4ea1d8dc3a090b3ed88c098471ba30240d00f737be6" and result["smooth_parameter_contraction_receipt_id"] == "0d4513eec2e92c9d3dbe84112a3bf66515902200e71e235365d4b0dceef83c62")
    check("six_typed_content_addressed_contact_events_are_ingested", result["event_count"] == 6 and len(result["event_certificates"]) == 6 and len(result["contact_evidence_sha256"]) == 64 and result["event_type_counts"] == {"normal_impact": 2, "tangential_slide": 2, "tangential_stick": 1, "tangential_ambiguous": 1})
    intervals = result["contact_parameter_outer_intervals"]
    check("definite_slides_contract_friction_around_fixture_value", 0.496 < intervals["coulomb_friction"][0] < 0.497 and 0.503 < intervals["coulomb_friction"][1] < 0.504 and intervals["coulomb_friction"][0] <= 0.5 <= intervals["coulomb_friction"][1])
    check("definite_impacts_contract_restitution_around_fixture_value", 0.391 < intervals["normal_restitution"][0] < 0.392 and 0.409 < intervals["normal_restitution"][1] < 0.410 and intervals["normal_restitution"][0] <= 0.4 <= intervals["normal_restitution"][1])
    impact_intervals = [item["identified_interval"] for item in result["event_certificates"] if item["event_type"] == "normal_impact"]
    slide_intervals = [item["identified_interval"] for item in result["event_certificates"] if item["event_type"] == "tangential_slide"]
    check("final_equalities_are_intersections_of_all_definite_event_intervals", intervals["normal_restitution"] == [max(item[0] for item in impact_intervals), min(item[1] for item in impact_intervals)] and intervals["coulomb_friction"] == [max(item[0] for item in slide_intervals), min(item[1] for item in slide_intervals)])
    ambiguous = next(item for item in result["event_certificates"] if item["event_type"] == "tangential_ambiguous")
    check("ambiguous_observation_retains_stick_and_slide_union", result["ambiguous_event_count"] == 1 and result["ambiguous_modes_preserved"] and ambiguous["retained_modes"] == ["stick", "slide"] and result["retained_mode_branch_count"] == 7)
    stick_interval = next(item for item in result["event_certificates"] if item["event_type"] == "tangential_stick")["identified_interval"]
    check("sticking_is_one_sided_and_does_not_fake_friction_equality", stick_interval[0] < 0.20 and stick_interval[1] > 0.50 and stick_interval[1] - stick_interval[0] > 0.30)
    receipts_valid = True
    for item in result["event_certificates"]:
        unsigned = dict(item)
        stored = unsigned.pop("event_receipt")
        receipts_valid &= stored == hashlib.sha256(canonical(unsigned)).hexdigest()
    check("all_event_certificates_are_self_verified", receipts_valid and len({item["event_receipt"] for item in result["event_certificates"]}) == 6)
    with tempfile.TemporaryDirectory(prefix="wm658-g6-") as temporary:
        directory = Path(temporary)
        contact = json.loads(CONTACT.read_text())
        contact["events"].reverse()
        permuted_contact = directory / "contact.json"
        permuted_contact.write_bytes(canonical(contact))
        request_value = json.loads(REQUEST.read_text())
        request_value["contact_evidence_file"] = "contact.json"
        permuted_request = directory / "request.json"
        permuted_request.write_bytes(canonical(request_value))
        alternate = build(request=permuted_request)
        check("contact_event_storage_order_preserves_complete_receipt", alternate["hybrid_contact_identification_receipt_id"] == result["hybrid_contact_identification_receipt_id"])
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_hybrid_contact_identification.py"), "--gate5-evidence", str(GATE5), "--smooth-certificate", str(SMOOTH), "--policy", str(POLICY), "--request", str(REQUEST), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("hybrid_contact_identification_receipt_id") == result["hybrid_contact_identification_receipt_id"] == build()["hybrid_contact_identification_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        base_request = json.loads(REQUEST.read_text())
        base_contact = json.loads(CONTACT.read_text())

        def refused_contact(mutator) -> bool:
            attacked_contact = copy.deepcopy(base_contact)
            mutator(attacked_contact)
            contact_path = directory / f"attack-contact-{len(list(directory.glob('attack-contact-*.json')))}.json"
            contact_path.write_bytes(canonical(attacked_contact))
            attacked_request = copy.deepcopy(base_request)
            attacked_request["contact_evidence_file"] = contact_path.name
            request_path = directory / f"attack-request-{len(list(directory.glob('attack-request-*.json')))}.json"
            request_path.write_bytes(canonical(attacked_request))
            try:
                build(request=request_path)
                return False
            except (HybridContactIdentificationError, ValueError, OSError):
                return True

        check("dimension_frame_duplicate_type_and_content_substitution_fail_closed", all((
            refused_contact(lambda value: value["events"][0]["dimensions"].__setitem__("impulse", [1, 0, -1, 0, 0, 0, 0])),
            refused_contact(lambda value: value["events"][0]["frames"].__setitem__("normal_velocity", "world")),
            refused_contact(lambda value: value["events"][1].__setitem__("event_id", value["events"][0]["event_id"])),
            refused_contact(lambda value: value["events"][0].__setitem__("event_type", "invented")),
        )))
        check("nonpositive_impulse_nonclosing_and_nonseparating_impacts_fail_closed", all((
            refused_contact(lambda value: value["events"][0].__setitem__("normal_impulse", [0.0, 1.0])),
            refused_contact(lambda value: value["events"][0].__setitem__("pre_normal_velocity", [-0.1, 0.1])),
            refused_contact(lambda value: value["events"][0].__setitem__("post_normal_velocity", [-0.1, 0.1])),
        )))
        check("slide_direction_stick_and_ambiguous_mode_attacks_fail_closed", all((
            refused_contact(lambda value: value["events"][2].__setitem__("tangent_impulse", [0.99, 1.01])),
            refused_contact(lambda value: value["events"][4].__setitem__("post_tangent_slip", [0.1, 0.2])),
            refused_contact(lambda value: value["events"][5].__setitem__("post_tangent_slip", [0.1, 0.2])),
        )))
        bad_prior = copy.deepcopy(base_request)
        bad_prior["prior_parameter_intervals"]["coulomb_friction"] = [0.8, 1.0]
        bad_prior_path = directory / "bad-prior.json"
        bad_prior_path.write_bytes(canonical(bad_prior))
        escaped = copy.deepcopy(base_request)
        escaped["contact_evidence_file"] = "../hybrid-contact-evidence.json"
        escaped_path = directory / "escaped.json"
        escaped_path.write_bytes(canonical(escaped))
        prior_refused = escape_refused = False
        try:
            build(request=bad_prior_path)
        except (HybridContactIdentificationError, ValueError, OSError):
            prior_refused = True
        try:
            build(request=escaped_path)
        except (HybridContactIdentificationError, ValueError, OSError):
            escape_refused = True
        check("empty_contact_prior_and_path_escape_fail_closed", prior_refused and escape_refused)
        substitutions = []
        for original, mutator, keyword in (
            (GATE5, lambda value: value.__setitem__("evidence_identity", "0" * 64), "gate5"),
            (SMOOTH, lambda value: value["contracted_parameter_outer_intervals"].__setitem__("mass", [9.0, 10.0]), "smooth"),
            (POLICY, lambda value: value["mode_invariants"].__setitem__("ambiguous_mode_union_not_intersection", False), "policy"),
        ):
            attacked = json.loads(original.read_text())
            mutator(attacked)
            path = directory / f"bad-{keyword}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(**{keyword: path})
                substitutions.append(False)
            except (HybridContactIdentificationError, ValueError, OSError):
                substitutions.append(True)
        check("lineage_smooth_certificate_and_mode_policy_substitution_fail_closed", all(substitutions))
        check("contact_identification_emits_no_point_training_law_or_authority", result["hybrid_contact_identification_executed"] and not any(result[name] for name in ("point_estimate_emitted", "calibrated_law_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round658.hybrid-contact-identification-evidence.v1", "round": 658, "gate": 6, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate_5_evidence_identity": result["gate_5_evidence_identity"], "smooth_parameter_contraction_receipt_id": result["smooth_parameter_contraction_receipt_id"], "hybrid_contact_identification_receipt_id": result["hybrid_contact_identification_receipt_id"], "event_count": result["event_count"], "retained_mode_branch_count": result["retained_mode_branch_count"], "ambiguous_event_count": result["ambiguous_event_count"], "contact_parameter_outer_intervals": result["contact_parameter_outer_intervals"], "hybrid_contact_identification_executed": True, "ambiguous_modes_preserved": True, "point_estimate_emitted": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-hybrid-contact-identification-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-hybrid-contact-identification-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

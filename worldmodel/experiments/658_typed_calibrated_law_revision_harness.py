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

from src.typed_calibrated_law_revision import (
    TypedCalibratedLawRevisionError,
    emit_typed_calibrated_law_revision,
)
from src.variable_scene_reasoning_contract import canonical

GATE7 = ROOT / "data/round-658-heldout-intervention-validation-evidence.json"
HELDOUT = ROOT / "data/round-658-heldout-intervention-validation-certificate.json"
SMOOTH = ROOT / "data/round-658-feasible-parameter-contraction-certificate.json"
CONTACT = ROOT / "data/round-658-hybrid-contact-identification-certificate.json"
POLICY = ROOT / "specs/round658_gate8_typed_calibrated_law_revision_policy.json"
REQUEST = ROOT / "examples/round658_physical_law_identification/typed-calibrated-law-revision-request.json"
R657_G1 = ROOT / "data/round-657-physical-law-compiler-contract-evidence.json"
R657_G2 = ROOT / "data/round-657-dimension-dag-validation-evidence.json"
R657_G2_POLICY = ROOT / "specs/round657_gate2_dimension_dag_validation_policy.json"
R657_G3_POLICY = ROOT / "specs/round657_gate3_interval_evaluation_policy.json"
LAW_SET = ROOT / "examples/round657_physical_law_compiler/seven-family-typed-laws.json"
BASE_BINDINGS = ROOT / "examples/round657_physical_law_compiler/interval-bindings.json"


def build(**overrides: Path) -> dict:
    values = {
        "gate7_evidence_path": GATE7,
        "heldout_certificate_path": HELDOUT,
        "smooth_certificate_path": SMOOTH,
        "contact_certificate_path": CONTACT,
        "policy_path": POLICY,
        "request_path": REQUEST,
        "round657_gate1_evidence_path": R657_G1,
        "round657_gate2_evidence_path": R657_G2,
        "round657_gate2_policy_path": R657_G2_POLICY,
        "round657_gate3_policy_path": R657_G3_POLICY,
        "law_set_path": LAW_SET,
        "base_bindings_path": BASE_BINDINGS,
    }
    values.update(overrides)
    return emit_typed_calibrated_law_revision(**values)


def main() -> int:
    inputs = (GATE7, HELDOUT, SMOOTH, CONTACT, POLICY, REQUEST, R657_G1, R657_G2, R657_G2_POLICY, R657_G3_POLICY, LAW_SET, BASE_BINDINGS)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate7_and_identification_receipts_are_self_verified", result["gate_7_evidence_identity"] == "574c3439f847e3f79d812e8136768c0b403a23a6c21998a6d91827dec3c04405" and result["heldout_intervention_validation_receipt_id"] == "d74e559ec1fce4151de985f1a5d0751a60301a429dc45866bd23a0d2a406ac76" and result["smooth_parameter_contraction_receipt_id"] == "0d4513eec2e92c9d3dbe84112a3bf66515902200e71e235365d4b0dceef83c62" and result["hybrid_contact_identification_receipt_id"] == "f8f3739ffb5d220d810770d5c72f420544c83246fe6432d76e01928ab82b546b")
    check("exact_round657_source_law_is_bound_and_immutable", result["emitted_revision"]["round657_law_set_sha256"] == "5d3701e68fa85df90bcf81e244304c2a90c6cbdf004f9f9b8276f6c633ed8da7" and result["source_law_bytes_immutable"])
    revision = result["emitted_revision"]
    unsigned_revision = dict(revision)
    revision_id = unsigned_revision.pop("calibrated_law_revision_id")
    check("typed_five_parameter_revision_is_content_addressed", revision["schema"] == "worldmodel.round657.calibrated-parameter-binding-revision.v1" and revision["parameter_order"] == ["mass", "damping", "stiffness", "coulomb_friction", "normal_restitution"] and revision_id == hashlib.sha256(canonical(unsigned_revision)).hexdigest())
    expected = {
        "mass": [1.7993038215455726, 2.1916950719556776],
        "damping": [0.0, 1.0992276242174321],
        "stiffness": [3.4974421506795257, 4.502260923885793],
        "coulomb_friction": [0.49625935162094753, 0.5037593984962407],
        "normal_restitution": [0.39108910891089094, 0.4090909090909092],
    }
    check("revision_exactly_preserves_all_identified_outer_intervals", revision["identified_parameter_intervals"] == expected)
    check("compiler_and_supplemental_parameter_partition_is_typed", set(revision["compiler_parameter_intervals"]) == {"damping", "stiffness"} and set(revision["supplemental_typed_parameter_intervals"]) == {"mass", "coulomb_friction", "normal_restitution"} and len(revision["parameter_dimensions"]) == 5)
    check("round657_dimension_compiler_is_reused", result["round657_dimension_compiler_reused"] and len(result["round657_dimension_dag_validation_receipt_id"]) == 64)
    check("round657_interval_evaluator_is_reused_for_distinct_prior_and_identified_bindings", result["round657_interval_evaluator_reused"] and result["identified_interval_evaluation_receipt_id"] != result["prior_interval_evaluation_receipt_id"])
    rows = {row["output"]: row for row in result["consequence_comparisons"]}
    check("five_required_physical_consequences_are_compared", set(rows) == {"elastic_potential_energy_twice", "damping_force", "smooth_next_velocity", "impact_post_velocity", "sliding_impulse_magnitude"})
    check("every_identified_consequence_is_no_wider_than_its_prior", all(row["width_not_increased"] and row["identified_width"] <= row["prior_width"] for row in rows.values()))
    check("aggregate_consequence_uncertainty_contracts_strictly", 0.42 < result["aggregate_consequence_width_ratio"] < 0.43 and result["identified_consequence_width_sum"] < result["prior_consequence_width_sum"])

    with tempfile.TemporaryDirectory(prefix="wm658-g8-test-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        command = [sys.executable, str(ROOT / "build_typed_calibrated_law_revision.py"), "--gate7-evidence", str(GATE7), "--heldout-certificate", str(HELDOUT), "--smooth-certificate", str(SMOOTH), "--contact-certificate", str(CONTACT), "--policy", str(POLICY), "--request", str(REQUEST), "--round657-gate1-evidence", str(R657_G1), "--round657-gate2-evidence", str(R657_G2), "--round657-gate2-policy", str(R657_G2_POLICY), "--round657-gate3-policy", str(R657_G3_POLICY), "--law-set", str(LAW_SET), "--base-bindings", str(BASE_BINDINGS), "--output", str(output)]
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_all_inputs_remain_immutable", run.returncode == 0 and cli.get("typed_calibrated_law_revision_receipt_id") == result["typed_calibrated_law_revision_receipt_id"] == build()["typed_calibrated_law_revision_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        def attacked(original: Path, key: str, mutator) -> bool:
            value = json.loads(original.read_text())
            mutator(value)
            path = directory / f"attack-{key}-{len(list(directory.glob('attack-*.json')))}.json"
            path.write_bytes(canonical(value))
            try:
                build(**{key: path})
                return False
            except (TypedCalibratedLawRevisionError, ValueError, OSError, KeyError, ZeroDivisionError):
                return True

        check("gate7_and_identification_certificate_mutations_fail_closed", all((
            attacked(GATE7, "gate7_evidence_path", lambda value: value.__setitem__("checks_passed", 15)),
            attacked(HELDOUT, "heldout_certificate_path", lambda value: value.__setitem__("heldout_cases_passed", 5)),
            attacked(SMOOTH, "smooth_certificate_path", lambda value: value["contracted_parameter_outer_intervals"].__setitem__("mass", [1.0, 3.0])),
            attacked(CONTACT, "contact_certificate_path", lambda value: value["contact_parameter_outer_intervals"].__setitem__("coulomb_friction", [0.0, 1.0])),
        )))
        check("frozen_policy_and_round657_law_mutations_fail_closed", all((
            attacked(POLICY, "policy_path", lambda value: value["revision_invariants"].__setitem__("source_law_bytes_immutable", False)),
            attacked(LAW_SET, "law_set_path", lambda value: value.__setitem__("law_set_id", "mutated")),
        )))
        check("invalid_prior_probe_domain_and_binding_path_requests_fail_closed", all((
            attacked(REQUEST, "request_path", lambda value: value["declared_prior_intervals"].__setitem__("mass", [2.0, 2.1])),
            attacked(REQUEST, "request_path", lambda value: value["smooth_consequence_probe"].__setitem__("time_step", [0.2, 0.1])),
            attacked(REQUEST, "request_path", lambda value: value.__setitem__("round657_base_bindings_file", "missing.json")),
        )))
        wrong_bindings = directory / "wrong-bindings.json"
        wrong_bindings.write_bytes(BASE_BINDINGS.read_bytes())
        try:
            build(base_bindings_path=wrong_bindings)
            binding_refused = False
        except (TypedCalibratedLawRevisionError, ValueError, OSError):
            binding_refused = True
        check("base_binding_substitution_fails_closed", binding_refused)
    check("revision_remains_fixture_only_without_training_or_physical_authority", result["calibrated_law_emitted"] and result["fixture_calibrated_only"] and not result["external_calibration_claimed"] and not any(result[name] for name in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round658.typed-calibrated-law-revision-evidence.v1",
        "round": 658,
        "gate": 8,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate_7_evidence_identity": result["gate_7_evidence_identity"],
        "typed_calibrated_law_revision_receipt_id": result["typed_calibrated_law_revision_receipt_id"],
        "calibrated_law_revision_id": revision_id,
        "aggregate_consequence_width_ratio": result["aggregate_consequence_width_ratio"],
        "parameter_count": len(expected),
        "consequence_count": len(rows),
        "calibrated_law_emitted": True,
        "repository_fixture_only": True,
        "external_calibration_claimed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-typed-calibrated-law-revision-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-typed-calibrated-law-revision-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

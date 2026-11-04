from __future__ import annotations

import copy
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.physical_relation_operator_registry import PhysicalRelationOperatorError, evaluate_physical_relation_operators
from src.variable_scene_reasoning_contract import canonical

GATE2 = ROOT / "data/round-656-variable-scene-ingestion-evidence.json"
POLICY = ROOT / "specs/round656_gate3_physical_relation_operator_policy.json"
BENCHMARK = ROOT / "examples/round656_variable_scene_reasoning/variable-scene-benchmark.json"


def build(gate2: Path = GATE2, policy: Path = POLICY, benchmark: Path = BENCHMARK) -> dict:
    return evaluate_physical_relation_operators(gate2, policy, benchmark)


def main() -> int:
    inputs = (GATE2, POLICY, BENCHMARK)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    relations = {item["query_id"]: item for item in result["relation_certificates"]}
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate2_variable_scene_evidence_is_self_verified", result["round_656_gate2_evidence_identity"] == "f54997a80892aaaa55c106ba03efeb5e69545e8215bb4ddddff8f1ab7f33da30")
    check("seven_complete_operator_descriptors_are_instantiated", result["operator_descriptor_count"] == 7)
    check("every_registered_kernel_has_one_typed_query", result["query_count"] == 7 and {item["operator_id"] for item in relations.values()} == {"surface_gap", "projected_overlap", "swept_clearance", "metric_reach", "ray_occlusion", "attachment_state", "counterfactual_dependency"})
    check("five_true_one_false_and_one_unresolved_are_preserved", result["truth_counts"] == {"true": 5, "false": 1, "unresolved": 1})
    gap = relations["gap-parcel-a-bench-a"]
    check("surface_gap_uses_uncertain_contact_surfaces", gap["truth"] == "true" and math.isclose(gap["evidence"]["gap_interval_m"][0], -0.01, abs_tol=1e-12) and math.isclose(gap["evidence"]["gap_interval_m"][1], 0.01, abs_tol=1e-12) and gap["evidence"]["tolerance_m"] == 0.015)
    overlap = relations["overlap-parcel-a-bench-a"]
    check("projected_overlap_has_positive_two_axis_containment_margin", overlap["truth"] == "true" and overlap["evidence"]["containment_margin_lower_bounds_m"] == [0.53, 0.33])
    reach = relations["reach-arm-a-parcel-a"]
    check("metric_reach_uses_interval_distance_and_capability_margin", reach["truth"] == "true" and reach["evidence"]["distance_interval_m"][1] < 0.8 and reach["evidence"]["robust_margin_m"] > 0.035)
    attachment = relations["attachment-arm-a-parcel-a"]
    check("attachment_without_explicit_receipt_remains_unresolved", attachment["truth"] == "unresolved" and attachment["evidence"]["explicit_attachment_receipt"] is None and not attachment["evidence"]["proximity_used_as_attachment_evidence"])
    dependency = relations["dependency-parcel-a-bench-a"]
    check("dependency_uses_matched_support_removal_gravity_counterfactual", dependency["truth"] == "true" and dependency["evidence"]["supported_acceleration_interval_m_s2"] == [0.0, 0.0] and dependency["evidence"]["support_removed_acceleration_interval_m_s2"] == [-9.82, -9.8])
    clearance = relations["clearance-base-a-person-a"]
    check("swept_clearance_uses_relative_interval_hull_over_closed_horizon", clearance["truth"] == "true" and clearance["evidence"]["relative_xy_hull_m"] == [[0.99, 1.22], [-0.065, 0.065]] and math.isclose(clearance["evidence"]["clearance_lower_bound_m"], 0.49, abs_tol=1e-12))
    occlusion = relations["occlusion-base-a-door-b-bollard-a"]
    check("ray_occlusion_false_certificate_inflates_for_uncertainty", occlusion["truth"] == "false" and occlusion["evidence"]["distance_lower_bound_m"] > occlusion["evidence"]["inflated_occluder_threshold_m"])
    check("relation_certificates_are_unique_and_content_bound", len({item["relation_certificate_id"] for item in relations.values()}) == 7 and all(len(item["relation_certificate_id"]) == 64 for item in relations.values()))
    check("relation_evaluation_performs_no_affordance_or_proposal_reasoning", result["relation_reasoning_executed"] and not result["affordance_compilation_executed"] and not result["proposal_emitted"])

    with tempfile.TemporaryDirectory(prefix="wm656-g3-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([
            sys.executable, str(ROOT / "build_physical_relation_operator_registry.py"),
            "--gate2", str(GATE2), "--policy", str(POLICY),
            "--benchmark", str(BENCHMARK), "--output", str(output),
        ], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("physical_relation_operator_registry_receipt_id") == result["physical_relation_operator_registry_receipt_id"] == build()["physical_relation_operator_registry_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        policy_base = json.loads(POLICY.read_text())
        policy_attacks = (
            lambda value: value["operator_descriptors"].pop(),
            lambda value: value["operator_descriptors"][0]["domain_types"].clear(),
            lambda value: value["operator_descriptors"][0]["geometry_prerequisites"].clear(),
            lambda value: value["operator_descriptors"][0].__setitem__("uncertainty_rule", "point_estimate"),
            lambda value: value["operator_descriptors"][0]["tolerance"].__setitem__("value", -1),
            lambda value: value["queries"][0].__setitem__("operator_id", "unknown"),
            lambda value: value["queries"][0].__setitem__("subject_id", "person-a"),
            lambda value: value["queries"][0].__setitem__("scene_id", "shared-aisle-302"),
        )
        refused = []
        for index, attack in enumerate(policy_attacks):
            value = copy.deepcopy(policy_base)
            attack(value)
            path = directory / f"policy-attack-{index}.json"
            path.write_bytes(canonical(value))
            try:
                build(policy=path)
                refused.append(False)
            except (PhysicalRelationOperatorError, ValueError, OSError):
                refused.append(True)
        bad_gate2 = json.loads(GATE2.read_text())
        bad_gate2["variable_scene_ingestion_receipt_id"] = "0" * 64
        path = directory / "bad-gate2.json"
        path.write_bytes(canonical(bad_gate2))
        try:
            build(gate2=path)
            refused.append(False)
        except (PhysicalRelationOperatorError, ValueError, OSError):
            refused.append(True)
        check("operator_domain_geometry_uncertainty_tolerance_entity_scene_and_lineage_attacks_fail_closed", all(refused))

    check("nonvisual_untrained_nondispatching_authority_boundary", not any(result[key] for key in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round656.physical-relation-operator-registry-evidence.v1",
        "round": 656, "gate": 3, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "round_656_gate2_evidence_identity": result["round_656_gate2_evidence_identity"],
        "physical_relation_operator_registry_receipt_id": result["physical_relation_operator_registry_receipt_id"],
        "operator_descriptor_count": result["operator_descriptor_count"],
        "relation_certificate_count": result["query_count"],
        "truth_counts": result["truth_counts"],
        "relation_certificate_ids": [item["relation_certificate_id"] for item in result["relation_certificates"]],
        "relation_reasoning_executed": True, "affordance_compilation_executed": False,
        "proposal_emitted": False, "repository_fixture_only": True,
        "visual_processing_performed": False, "training_executed": False,
        "hardware_dispatch_performed": False, "safety_approval_received": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-physical-relation-operator-registry-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

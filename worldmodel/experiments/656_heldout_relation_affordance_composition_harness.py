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

from src.heldout_relation_affordance_composition import HeldoutRelationAffordanceCompositionError, compose_heldout_relations_and_affordances
from src.variable_scene_reasoning_contract import canonical

GATE5 = ROOT / "data/round-656-heldout-variable-scene-generalization-evidence.json"
SCENES = ROOT / "data/round-656-heldout-variable-scene-generalization.json"
POLICY = ROOT / "specs/round656_gate6_heldout_relation_affordance_composition_policy.json"
BASE = ROOT / "examples/round656_variable_scene_reasoning/variable-scene-benchmark.json"


def build(gate5: Path = GATE5, scenes: Path = SCENES, policy: Path = POLICY, base: Path = BASE) -> dict:
    return compose_heldout_relations_and_affordances(gate5, scenes, policy, base)


def main() -> int:
    inputs = (GATE5, SCENES, POLICY, BASE)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    relations = {item["query_id"]: item for item in result["relation_certificates"]}
    affordances = {item["affordance_id"]: item for item in result["affordance_certificates"]}
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate5_heldout_scene_evidence_is_self_verified", result["round_656_gate5_evidence_identity"] == "8ed11c913794ff698fd5bda820916d7eb956467c746de1f6b1f7ebbe09ee07cd")
    check("composition_binds_the_exact_twelve_entity_heldout_scene", result["scene_id"] == "heldout-crowded-aisle-402" and result["scene_state_identity"] == "b4ce1c71ddaed3acba92fe3403fc1844d0c5d3751e8906d6cabab7264c28414b")
    check("all_seven_existing_relation_kernels_compose_without_action_branches", result["relation_certificate_count"] == 7 and {item["operator_id"] for item in relations.values()} == {"surface_gap", "projected_overlap", "metric_reach", "attachment_state", "counterfactual_dependency", "swept_clearance", "ray_occlusion"})
    check("heldout_relations_include_two_true_three_false_two_unresolved", result["relation_truth_counts"] == {"true": 2, "false": 3, "unresolved": 2})
    gap = relations["heldout-gap-parcel-d-bench-d"]
    check("heldout_surface_gap_correctly_rejects_half_meter_separation", gap["truth"] == "false" and gap["evidence"]["gap_interval_m"] == [-0.5, -0.5])
    overlap = relations["heldout-overlap-parcel-d-bench-d"]
    check("heldout_projected_overlap_detects_negative_x_margin", overlap["truth"] == "false" and math.isclose(overlap["evidence"]["minimum_margin_m"], -0.31, abs_tol=1e-12))
    reach = relations["heldout-reach-arm-d-parcel-d"]
    check("heldout_interval_reach_has_positive_robust_margin", reach["truth"] == "true" and reach["evidence"]["distance_interval_m"][1] < 1.0 and reach["evidence"]["robust_margin_m"] > 0.179)
    attachment, dependency = relations["heldout-attachment-arm-d-parcel-d"], relations["heldout-dependency-parcel-d-bench-d"]
    check("missing_attachment_and_failed_support_prerequisites_remain_unresolved", attachment["truth"] == dependency["truth"] == "unresolved" and not attachment["evidence"]["proximity_used_as_attachment_evidence"] and not dependency["evidence"]["support_prerequisites_complete"])
    clearance = relations["heldout-clearance-base-d-person-c"]
    check("heldout_swept_clearance_propagates_relative_motion", clearance["truth"] == "true" and clearance["evidence"]["relative_xy_hull_m"] == [[0.815, 1.02], [0.15, 0.25]] and clearance["evidence"]["clearance_lower_bound_m"] > 0.338)
    occlusion = relations["heldout-occlusion-base-d-door-d-bollard-d"]
    check("heldout_ray_occlusion_certifies_clear_line_with_uncertainty", occlusion["truth"] == "false" and occlusion["evidence"]["distance_lower_bound_m"] > occlusion["evidence"]["inflated_occluder_threshold_m"])
    check("heldout_affordances_include_two_available_two_unavailable_one_unresolved", result["affordance_certificate_count"] == 5 and result["affordance_disposition_counts"] == {"available": 2, "unavailable": 2, "unresolved": 1})
    check("payload_clearance_visibility_attachment_and_support_drive_dispositions", affordances["lift-parcel-d"]["disposition"] == "unavailable" and affordances["pass-person-c"]["disposition"] == "available" and affordances["observe-door-d"]["disposition"] == "available" and affordances["place-parcel-d"]["disposition"] == "unresolved" and affordances["support-parcel-d"]["disposition"] == "unavailable")
    check("all_relation_and_affordance_certificates_are_unique_and_content_bound", len({item["relation_certificate_id"] for item in relations.values()}) == 7 and len({item["affordance_certificate_id"] for item in affordances.values()}) == 5)

    with tempfile.TemporaryDirectory(prefix="wm656-g6-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_heldout_relation_affordance_composition.py"), "--gate5", str(GATE5), "--heldout-scenes", str(SCENES), "--policy", str(POLICY), "--base-benchmark", str(BASE), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("heldout_relation_affordance_composition_receipt_id") == result["heldout_relation_affordance_composition_receipt_id"] == build()["heldout_relation_affordance_composition_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        base_policy = json.loads(POLICY.read_text())
        attacks = (
            lambda value: value["relation_queries"][0].__setitem__("operator_id", "unknown"),
            lambda value: value["relation_queries"][0].__setitem__("subject_id", "unknown"),
            lambda value: value["relation_queries"][0].__setitem__("subject_id", "base-d"),
            lambda value: value["relation_queries"][0].pop("axis"),
            lambda value: value["affordance_descriptors"][0]["predicates"][0].__setitem__("predicate", "language_guess"),
            lambda value: value["affordance_descriptors"][0].__setitem__("actor_id", "unknown"),
            lambda value: value["affordance_descriptors"][0]["effect_schema"].pop("state_changes"),
            lambda value: value["affordance_descriptors"][0]["predicates"].extend(copy.deepcopy(value["affordance_descriptors"][0]["predicates"]) * 30),
        )
        refused = []
        for index, attack in enumerate(attacks):
            value = copy.deepcopy(base_policy)
            attack(value)
            path = directory / f"policy-attack-{index}.json"
            path.write_bytes(canonical(value))
            try:
                build(policy=path)
                refused.append(False)
            except (HeldoutRelationAffordanceCompositionError, ValueError, OSError, KeyError):
                refused.append(True)
        bad_gate5 = json.loads(GATE5.read_text())
        bad_gate5["heldout_variable_scene_generalization_receipt_id"] = "0" * 64
        path = directory / "bad-gate5.json"
        path.write_bytes(canonical(bad_gate5))
        try:
            build(gate5=path)
            refused.append(False)
        except (HeldoutRelationAffordanceCompositionError, ValueError, OSError):
            refused.append(True)
        check("operator_entity_domain_geometry_predicate_effect_resource_and_lineage_attacks_fail_closed", all(refused))
    check("effects_selection_training_and_physical_authority_remain_false", result["heldout_relation_composition_executed"] and result["heldout_affordance_composition_executed"] and not any(result[key] for key in ("causal_effect_execution_performed", "action_selection_executed", "proposal_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema":"worldmodel.round656.heldout-relation-affordance-composition-evidence.v1","round":656,"gate":6,"status":"pass" if passed == 16 else "fail",
        "checks":checks,"checks_passed":passed,"checks_total":16,"round_656_gate5_evidence_identity":result["round_656_gate5_evidence_identity"],
        "heldout_relation_affordance_composition_receipt_id":result["heldout_relation_affordance_composition_receipt_id"],"scene_state_identity":result["scene_state_identity"],
        "relation_certificate_count":result["relation_certificate_count"],"relation_truth_counts":result["relation_truth_counts"],"affordance_certificate_count":result["affordance_certificate_count"],"affordance_disposition_counts":result["affordance_disposition_counts"],
        "heldout_relation_composition_executed":True,"heldout_affordance_composition_executed":True,"causal_effect_execution_performed":False,"action_selection_executed":False,"proposal_emitted":False,
        "repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-heldout-relation-affordance-composition-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

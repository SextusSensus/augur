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

from src.dynamic_variable_scene_provider import DynamicVariableSceneProviderError, compile_dynamic_variable_scene_provider
from src.variable_scene_reasoning_contract import canonical

G8_EVIDENCE = ROOT / "data/round-656-robust-goal-embodiment-selection-evidence.json"
G8_SELECTION = ROOT / "data/round-656-robust-goal-embodiment-selection.json"
BASE_SCENES = ROOT / "data/round-656-heldout-variable-scene-generalization.json"
BENCHMARK = ROOT / "examples/round656_variable_scene_reasoning/variable-scene-benchmark.json"
POLICY = ROOT / "specs/round656_gate9_dynamic_variable_scene_provider_policy.json"
REQUEST = ROOT / "examples/round656_variable_scene_reasoning/dynamic-sequence-403-add-update-delete.json"


def build(g8_evidence: Path = G8_EVIDENCE, g8_selection: Path = G8_SELECTION, base_scenes: Path = BASE_SCENES, benchmark: Path = BENCHMARK, policy: Path = POLICY, request: Path = REQUEST) -> dict:
    return compile_dynamic_variable_scene_provider(g8_evidence, g8_selection, base_scenes, benchmark, policy, request)


def main() -> int:
    inputs = (G8_EVIDENCE, G8_SELECTION, BASE_SCENES, BENCHMARK, POLICY, REQUEST)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    entities = {item["entity_id"]: item for item in result["fresh_scene"]["entities"]}
    relations = {item["relation_id"]: item for item in result["relation_certificates"]}
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate8_evidence_selection_and_base_scene_lineage_are_exact", result["round_656_gate8_evidence_identity"] == "42cfc45905375d7da0f559df90e1156d0653f75195fc49f3b8200994aa96a33e" and result["round_656_gate8_receipt_id"] == "b70702cfe518df871d1850e04b29cdce2438a7d5f2114af4be06676a4e086447" and result["previous_scene_state_identity"] == "b4ce1c71ddaed3acba92fe3403fc1844d0c5d3751e8906d6cabab7264c28414b")
    check("fresh_sequence_and_source_time_advance_monotonically", result["fresh_scene"]["state_sequence"] == 403 and result["fresh_scene"]["source_time_ns"] == 3040000000 and result["fresh_scene"]["state_sequence"] > 402 and result["fresh_scene"]["source_time_ns"] > 3020000000)
    check("one_add_one_update_and_one_delete_are_receipt_bound", result["operation_counts"] == {"add": 1, "update": 1, "delete": 1} and len(result["operation_receipts"]) == 3 and {item["operation"] for item in result["operation_receipts"]} == {"add", "update", "delete"})
    check("fresh_scene_has_new_identity_with_same_cardinality", result["fresh_scene"]["entity_count"] == len(entities) == 12 and result["fresh_scene"]["scene_state_identity"] != result["previous_scene_state_identity"] and result["fresh_scene"]["permutation_trial_count"] == 16)
    check("person_is_deleted_door_is_updated_and_new_parcel_is_complete", "person-c" not in entities and entities["door-d"]["joint_position"] == [[0.60, 0.65]] and entities["parcel-f"]["type_id"] == "parcel" and entities["parcel-f"]["mass_kg"] == [1.4, 1.7])
    check("fresh_scene_identity_recomputes_from_canonical_payload", result["fresh_scene"]["scene_state_identity"] == hashlib.sha256(canonical({key: result["fresh_scene"][key] for key in ("scene_id", "state_sequence", "source_time_ns", "reference_frame", "type_registry_identity", "entities")})).hexdigest())
    reach = relations["arm-d-reaches-parcel-f"]
    check("new_parcel_reach_is_recomputed_with_positive_margin", reach["truth"] == "true" and reach["evidence"]["distance_interval_m"][1] < 1.0 and all(math.isfinite(value) for value in reach["evidence"]["distance_interval_m"]))
    visibility = relations["base-d-door-d-occluded-by-bollard-d"]
    check("updated_door_visibility_is_recomputed_from_fresh_geometry", visibility["truth"] == "false" and visibility["evidence"]["distance_lower_bound_m"] > visibility["evidence"]["threshold_m"] == 0.19)
    check("all_three_affordance_dispositions_recompute_from_fresh_entities", result["affordance_dispositions"] == {"lift-parcel-f": {"disposition": "available", "reason": None}, "observe-door-d": {"disposition": "available", "reason": None}, "pass-person-c": {"disposition": "unavailable", "reason": "stale_target_deleted"}})
    check("stale_passage_is_invalidated_and_door_goal_selects_observation", result["status"] == "fresh_scene_recomputed_and_selected" and result["invalidated_stale_affordance_id"] == "pass-person-c" and result["selected_affordance_id"] == "observe-door-d" and result["eligible_candidates"] == ["observe-door-d"] and result["abstention_reason"] is None and not result["stale_selection_reused"])
    check("operation_relation_and_result_identities_are_canonical", all(item["operation_receipt_id"] == hashlib.sha256(canonical({key: value for key, value in item.items() if key != "operation_receipt_id"})).hexdigest() for item in result["operation_receipts"]) and all(item["relation_certificate_id"] == hashlib.sha256(canonical({key: value for key, value in item.items() if key != "relation_certificate_id"})).hexdigest() for item in result["relation_certificates"]) and result["dynamic_variable_scene_provider_receipt_id"] == hashlib.sha256(canonical({key: value for key, value in result.items() if key != "dynamic_variable_scene_provider_receipt_id"})).hexdigest())

    with tempfile.TemporaryDirectory(prefix="wm656-g9-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "run_dynamic_variable_scene_provider.py"), "--gate8-evidence", str(G8_EVIDENCE), "--gate8-selection", str(G8_SELECTION), "--base-scenes", str(BASE_SCENES), "--benchmark", str(BENCHMARK), "--policy", str(POLICY), "--request", str(REQUEST), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("dynamic_variable_scene_provider_receipt_id") == result["dynamic_variable_scene_provider_receipt_id"] == build()["dynamic_variable_scene_provider_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        request = json.loads(REQUEST.read_text())
        reordered = copy.deepcopy(request)
        reordered["operations"].reverse()
        path = directory / "reordered.json"
        path.write_bytes(canonical(reordered))
        reordered_result = build(request=path)
        check("operation_storage_order_preserves_scene_reasoning_and_receipt", reordered_result["fresh_scene"]["scene_state_identity"] == result["fresh_scene"]["scene_state_identity"] and reordered_result["dynamic_variable_scene_provider_receipt_id"] == result["dynamic_variable_scene_provider_receipt_id"])
        acquire = copy.deepcopy(request)
        acquire["goal_id"] = "acquire-parcel"
        path = directory / "acquire.json"
        path.write_bytes(canonical(acquire))
        acquire_result = build(request=path)
        unsupported = copy.deepcopy(request)
        unsupported["goal_id"] = "invent-unknown-goal"
        path = directory / "unsupported.json"
        path.write_bytes(canonical(unsupported))
        unsupported_result = build(request=path)
        check("fresh_goal_change_selects_new_lift_or_abstains_on_unsupported_goal", acquire_result["selected_affordance_id"] == "lift-parcel-f" and acquire_result["eligible_candidates"] == ["lift-parcel-f"] and unsupported_result["selected_affordance_id"] is None and unsupported_result["abstention_reason"] == "unsupported_goal" and unsupported_result["status"] == "fresh_scene_recomputed_and_abstained")
        refused = []
        mutations = (
            lambda value: value.__setitem__("state_sequence", 402),
            lambda value: value.__setitem__("source_time_ns", 3020000000),
            lambda value: value["operations"].append(copy.deepcopy(value["operations"][0])),
            lambda value: value["operations"][2]["entity"].__setitem__("entity_id", "base-d"),
            lambda value: value["operations"][1].__setitem__("entity_id", "unknown"),
            lambda value: value["operations"][0].__setitem__("entity_id", "unknown"),
            lambda value: value["operations"][1]["changes"].__setitem__("type_id", "parcel"),
            lambda value: value["operations"][2]["entity"]["mass_kg"].__setitem__(1, -1.0),
            lambda value: value.__setitem__("pixels", [1, 2, 3]),
        )
        for index, mutation in enumerate(mutations):
            attacked = copy.deepcopy(request)
            mutation(attacked)
            path = directory / f"request-attack-{index}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(request=path)
                refused.append(False)
            except (DynamicVariableSceneProviderError, ValueError, OSError, KeyError, TypeError):
                refused.append(True)
        for index, (source, argument, mutation) in enumerate(((POLICY, "policy", lambda value: value["claim_policy"].__setitem__("dynamic_selection_is_advisory_not_proposal", False)), (BENCHMARK, "benchmark", lambda value: value["type_descriptors"].pop()), (G8_SELECTION, "g8_selection", lambda value: value.__setitem__("physical_execution_authorized", True)))):
            attacked = copy.deepcopy(json.loads(source.read_text()))
            mutation(attacked)
            path = directory / f"input-attack-{index}.json"
            path.write_bytes(canonical(attacked))
            try:
                build(**{argument: path})
                refused.append(False)
            except (DynamicVariableSceneProviderError, ValueError, OSError):
                refused.append(True)
        check("freshness_duplicate_add_update_delete_type_interval_raw_policy_schema_and_lineage_attacks_fail_closed", all(refused))
    check("provider_remains_structured_nonvisual_untrained_nonsafety_unproposed_and_nondispatching", result["dynamic_recompute_executed"] and not result["raw_perception_executed"] and not any(result[key] for key in ("proposal_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "independent_safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round656.dynamic-variable-scene-provider-evidence.v1", "round": 656, "gate": 9, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "round_656_gate8_evidence_identity": result["round_656_gate8_evidence_identity"], "round_656_gate8_receipt_id": result["round_656_gate8_receipt_id"], "previous_scene_state_identity": result["previous_scene_state_identity"], "fresh_scene_state_identity": result["fresh_scene"]["scene_state_identity"], "dynamic_variable_scene_provider_receipt_id": result["dynamic_variable_scene_provider_receipt_id"], "operation_counts": result["operation_counts"], "active_entity_count": result["fresh_scene"]["entity_count"], "selected_affordance_id": result["selected_affordance_id"], "invalidated_stale_affordance_id": result["invalidated_stale_affordance_id"], "stale_selection_reused": False, "dynamic_recompute_executed": True, "proposal_emitted": False, "raw_perception_executed": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "independent_safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-dynamic-variable-scene-provider-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

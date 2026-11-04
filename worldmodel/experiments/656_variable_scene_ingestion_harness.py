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

from src.variable_scene_ingestion import VariableSceneIngestionError, ingest_variable_scenes
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-656-variable-scene-reasoning-contract-evidence.json"
POLICY = ROOT / "specs/round656_gate2_variable_scene_ingestion_policy.json"
BENCHMARK = ROOT / "examples/round656_variable_scene_reasoning/variable-scene-benchmark.json"


def build(gate1: Path = GATE1, policy: Path = POLICY, benchmark: Path = BENCHMARK) -> dict:
    return ingest_variable_scenes(gate1, policy, benchmark)


def main() -> int:
    inputs = (GATE1, POLICY, BENCHMARK)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    benchmark = json.loads(BENCHMARK.read_text())
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate1_contract_evidence_is_self_verified", result["round_656_gate1_evidence_identity"] == "8ecaa26d3e7fc17f593552db702304b7394170dd106d54bc259c351b3171904d")
    check("seven_declarative_type_descriptors_are_canonicalized", result["type_descriptor_count"] == 7 and len(result["type_registry_identity"]) == 64)
    check("three_dimensioned_quantity_definitions_are_bound", result["quantity_definition_count"] == 3 and all(len(value["dimension_vector"]) == 7 and value["component_order"] for value in benchmark["quantity_definitions"].values()))
    check("all_five_geometry_models_are_exercised", result["geometry_models_exercised"] == ["aabb", "articulated_chain", "capsule", "plane", "sphere"])
    check("two_different_scene_cardinalities_are_materialized", result["scene_count"] == 2 and [scene["entity_count"] for scene in result["scenes"]] == [4, 9])
    check("thirteen_entities_cover_all_seven_declared_types", result["total_entity_count"] == 13 and result["distinct_instantiated_type_count"] == 7)
    check("sixteen_storage_permutations_preserve_scene_identity", result["permutation_trial_count"] == 16 and all(scene["permutation_trial_count"] == 8 for scene in result["scenes"]))
    check("canonical_entities_are_sorted_by_stable_identity", all([entity["entity_id"] for entity in scene["entities"]] == sorted(entity["entity_id"] for entity in scene["entities"]) for scene in result["scenes"]))
    check("scene_sequence_and_source_time_are_strictly_fresh", [scene["state_sequence"] for scene in result["scenes"]] == [301, 302] and [scene["source_time_ns"] for scene in result["scenes"]] == [2010000000, 2020000000])
    descriptors = {item["type_id"]: item for item in benchmark["type_descriptors"]}
    complete = all(set(descriptors[entity["type_id"]]["physical_properties"] + descriptors[entity["type_id"]]["geometry_parameters"] + descriptors[entity["type_id"]]["required_quantities"]) <= set(entity) for scene in benchmark["scenes"] for entity in scene["entities"])
    check("every_entity_has_declared_quantities_physics_and_geometry", complete)
    finite = all(math.isfinite(float(number)) for scene in benchmark["scenes"] for entity in scene["entities"] for value in entity.values() if isinstance(value, (int, float)) for number in [value])
    check("materialized_numeric_state_is_finite_and_frame_bound", finite and all(scene["reference_frame"] == "world" for scene in result["scenes"]))
    check("ingestion_performs_no_relation_affordance_or_proposal_reasoning", result["scene_ingestion_executed"] and not result["relation_reasoning_executed"] and not result["affordance_compilation_executed"] and not result["proposal_emitted"])

    with tempfile.TemporaryDirectory(prefix="wm656-g2-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([
            sys.executable, str(ROOT / "build_variable_scene_ingestion.py"),
            "--gate1", str(GATE1), "--policy", str(POLICY),
            "--benchmark", str(BENCHMARK), "--output", str(output),
        ], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("variable_scene_ingestion_receipt_id") == result["variable_scene_ingestion_receipt_id"] == build()["variable_scene_ingestion_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        base = json.loads(BENCHMARK.read_text())
        attacks = (
            lambda value: value["scenes"][0]["entities"].append(copy.deepcopy(value["scenes"][0]["entities"][0])),
            lambda value: value["scenes"][0]["entities"][0].__setitem__("type_id", "undeclared"),
            lambda value: value["type_descriptors"][0].__setitem__("geometry_model", "mesh"),
            lambda value: value["scenes"][0]["entities"][1]["position"][0].__setitem__(0, 2.0),
            lambda value: value["quantity_definitions"]["position"].__setitem__("dimension_vector", [0] * 7),
            lambda value: value["scenes"][0].__setitem__("reference_frame", "unknown"),
            lambda value: value["scenes"][0]["entities"][1].pop("half_extent_m"),
            lambda value: value["scenes"][1].__setitem__("state_sequence", 300),
        )
        refused = []
        for index, attack in enumerate(attacks):
            value = copy.deepcopy(base)
            attack(value)
            path = directory / f"benchmark-attack-{index}.json"
            path.write_bytes(canonical(value))
            try:
                build(benchmark=path)
                refused.append(False)
            except (VariableSceneIngestionError, ValueError, OSError):
                refused.append(True)
        bad_gate1 = json.loads(GATE1.read_text())
        bad_gate1["variable_scene_reasoning_contract_receipt_id"] = "0" * 64
        path = directory / "bad-gate1.json"
        path.write_bytes(canonical(bad_gate1))
        try:
            build(gate1=path)
            refused.append(False)
        except (VariableSceneIngestionError, ValueError, OSError):
            refused.append(True)
        check("identity_type_geometry_interval_dimension_frame_completeness_freshness_and_lineage_attacks_fail_closed", all(refused))

    check("scene_identities_and_receipt_are_content_bound", len({scene["scene_state_identity"] for scene in result["scenes"]}) == 2 and len(result["variable_scene_ingestion_receipt_id"]) == 64)
    check("nonvisual_untrained_nondispatching_authority_boundary", not any(result[key] for key in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round656.variable-scene-ingestion-evidence.v1",
        "round": 656, "gate": 2, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "round_656_gate1_evidence_identity": result["round_656_gate1_evidence_identity"],
        "variable_scene_ingestion_receipt_id": result["variable_scene_ingestion_receipt_id"],
        "type_registry_identity": result["type_registry_identity"],
        "scene_state_identities": [scene["scene_state_identity"] for scene in result["scenes"]],
        "scene_entity_counts": [scene["entity_count"] for scene in result["scenes"]],
        "type_descriptor_count": result["type_descriptor_count"],
        "geometry_model_count": len(result["geometry_models_exercised"]),
        "total_entity_count": result["total_entity_count"],
        "permutation_trial_count": result["permutation_trial_count"],
        "scene_ingestion_executed": True, "relation_reasoning_executed": False,
        "affordance_compilation_executed": False, "proposal_emitted": False,
        "repository_fixture_only": True, "visual_processing_performed": False,
        "training_executed": False, "hardware_dispatch_performed": False,
        "safety_approval_received": False, "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-variable-scene-ingestion-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

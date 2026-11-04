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

from src.heldout_variable_scene_generalization import HeldoutVariableSceneGeneralizationError, evaluate_heldout_scene_generalization
from src.variable_scene_reasoning_contract import canonical

GATE4 = ROOT / "data/round-656-declarative-affordance-compilation-evidence.json"
POLICY = ROOT / "specs/round656_gate5_heldout_scene_generalization_policy.json"
BASE = ROOT / "examples/round656_variable_scene_reasoning/variable-scene-benchmark.json"
HELDOUT = ROOT / "examples/round656_variable_scene_reasoning/heldout-variable-scenes.json"


def build(gate4: Path = GATE4, policy: Path = POLICY, base: Path = BASE, heldout: Path = HELDOUT) -> dict:
    return evaluate_heldout_scene_generalization(gate4, policy, base, heldout)


def main() -> int:
    inputs = (GATE4, POLICY, BASE, HELDOUT)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    base = json.loads(BASE.read_text())
    heldout = json.loads(HELDOUT.read_text())
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate4_affordance_compilation_evidence_is_self_verified", result["round_656_gate4_evidence_identity"] == "2818abe71e11d9056b7c112f0b0df801b51b42230ce83c71b52ad49a4ce9e7a1")
    check("heldout_scenes_reuse_the_exact_gate2_type_registry", result["type_registry_identity"] == "624c014a21f43095f3bd2c167aa1ab9dd543b3fdce120a31d66bdf91d1df29e9")
    training_ids = {entity["entity_id"] for scene in base["scenes"] for entity in scene["entities"]}
    heldout_ids = {entity["entity_id"] for scene in heldout["scenes"] for entity in scene["entities"]}
    check("all_heldout_scene_and_entity_identifiers_are_unseen", not training_ids & heldout_ids and not {scene["scene_id"] for scene in base["scenes"]} & {scene["scene_id"] for scene in heldout["scenes"]})
    check("six_and_twelve_entity_cardinalities_are_new", result["heldout_entity_counts"] == [6, 12] and not set(result["heldout_entity_counts"]) & {4, 9})
    check("eighteen_heldout_entities_are_materialized", result["heldout_scene_count"] == 2 and result["heldout_total_entity_count"] == 18)
    check("heldout_compositions_cover_all_seven_types", result["heldout_distinct_type_count"] == 7)
    check("heldout_compositions_exercise_all_five_geometry_models", result["geometry_models_exercised"] == ["aabb", "articulated_chain", "capsule", "plane", "sphere"])
    check("twenty_four_entity_storage_permutations_preserve_identities", result["entity_permutation_trial_count"] == 24 and all(scene["permutation_trial_count"] == 12 for scene in result["scenes"]))
    check("scene_storage_order_permutations_preserve_scene_set_identity", result["scene_order_permutation_trial_count"] == 2 and len(result["scene_set_identity"]) == 64)
    check("heldout_sequences_times_and_frames_are_fresh_and_explicit", [scene["state_sequence"] for scene in result["scenes"]] == [401, 402] and [scene["source_time_ns"] for scene in result["scenes"]] == [3010000000, 3020000000] and all(scene["reference_frame"] == "world" for scene in result["scenes"]))
    descriptor_by_type = {item["type_id"]: item for item in base["type_descriptors"]}
    complete = all(set(descriptor_by_type[entity["type_id"]]["required_quantities"] + descriptor_by_type[entity["type_id"]]["physical_properties"] + descriptor_by_type[entity["type_id"]]["geometry_parameters"]) <= set(entity) for scene in heldout["scenes"] for entity in scene["entities"])
    check("heldout_entities_preserve_complete_state_physics_and_geometry", complete)
    check("claim_boundary_distinguishes_composition_from_semantic_or_learned_generalization", result["new_entity_cardinalities_demonstrated"] and result["new_entity_identifiers_demonstrated"] and result["new_type_compositions_demonstrated"] and not result["new_type_semantics_demonstrated"] and not result["learned_generalization_demonstrated"])
    check("heldout_materialization_performs_no_relation_affordance_or_proposal_reasoning", not result["relation_reasoning_executed"] and not result["affordance_compilation_executed"] and not result["proposal_emitted"])

    with tempfile.TemporaryDirectory(prefix="wm656-g5-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([
            sys.executable, str(ROOT / "build_heldout_variable_scene_generalization.py"),
            "--gate4", str(GATE4), "--policy", str(POLICY),
            "--base-benchmark", str(BASE), "--heldout-scenes", str(HELDOUT), "--output", str(output),
        ], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("heldout_variable_scene_generalization_receipt_id") == result["heldout_variable_scene_generalization_receipt_id"] == build()["heldout_variable_scene_generalization_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        source = json.loads(HELDOUT.read_text())
        attacks = (
            lambda value: value["scenes"][0].__setitem__("scene_id", "compact-workcell-301"),
            lambda value: value["scenes"][0]["entities"].append(copy.deepcopy(value["scenes"][0]["entities"][0])),
            lambda value: value["scenes"][0]["entities"][0].__setitem__("type_id", "unknown"),
            lambda value: value["scenes"][0]["entities"][1].pop("position"),
            lambda value: value["scenes"][0]["entities"][1].pop("mass_kg"),
            lambda value: value["scenes"][0]["entities"][1].pop("half_extent_m"),
            lambda value: value["scenes"][0]["entities"][1]["position"][0].__setitem__(0, 9.0),
            lambda value: value["scenes"][0].__setitem__("reference_frame", "map"),
        )
        refused = []
        for index, attack in enumerate(attacks):
            value = copy.deepcopy(source)
            attack(value)
            path = directory / f"heldout-attack-{index}.json"
            path.write_bytes(canonical(value))
            try:
                build(heldout=path)
                refused.append(False)
            except (HeldoutVariableSceneGeneralizationError, ValueError, OSError):
                refused.append(True)
        bad_gate4 = json.loads(GATE4.read_text())
        bad_gate4["declarative_affordance_compilation_receipt_id"] = "0" * 64
        path = directory / "bad-gate4.json"
        path.write_bytes(canonical(bad_gate4))
        try:
            build(gate4=path)
            refused.append(False)
        except (HeldoutVariableSceneGeneralizationError, ValueError, OSError):
            refused.append(True)
        check("reuse_identity_type_quantity_physics_geometry_interval_frame_and_lineage_attacks_fail_closed", all(refused))

    check("nonvisual_untrained_nondispatching_authority_boundary", not any(result[key] for key in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round656.heldout-variable-scene-generalization-evidence.v1",
        "round": 656, "gate": 5, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "round_656_gate4_evidence_identity": result["round_656_gate4_evidence_identity"],
        "heldout_variable_scene_generalization_receipt_id": result["heldout_variable_scene_generalization_receipt_id"],
        "type_registry_identity": result["type_registry_identity"],
        "scene_set_identity": result["scene_set_identity"],
        "heldout_scene_state_identities": [scene["scene_state_identity"] for scene in result["scenes"]],
        "heldout_entity_counts": result["heldout_entity_counts"],
        "heldout_total_entity_count": result["heldout_total_entity_count"],
        "heldout_distinct_type_count": result["heldout_distinct_type_count"],
        "entity_permutation_trial_count": result["entity_permutation_trial_count"],
        "new_entity_cardinalities_demonstrated": True, "new_type_compositions_demonstrated": True,
        "new_type_semantics_demonstrated": False, "learned_generalization_demonstrated": False,
        "relation_reasoning_executed": False, "affordance_compilation_executed": False,
        "proposal_emitted": False, "repository_fixture_only": True,
        "visual_processing_performed": False, "training_executed": False,
        "hardware_dispatch_performed": False, "safety_approval_received": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-heldout-variable-scene-generalization-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

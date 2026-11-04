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

from src.declarative_affordance_compiler import DeclarativeAffordanceCompilationError, compile_declarative_affordances
from src.variable_scene_reasoning_contract import canonical

GATE3 = ROOT / "data/round-656-physical-relation-operator-registry-evidence.json"
RELATIONS = ROOT / "data/round-656-physical-relation-operator-registry.json"
POLICY = ROOT / "specs/round656_gate4_declarative_affordance_compilation_policy.json"
BENCHMARK = ROOT / "examples/round656_variable_scene_reasoning/variable-scene-benchmark.json"


def build(gate3: Path = GATE3, relations: Path = RELATIONS, policy: Path = POLICY, benchmark: Path = BENCHMARK) -> dict:
    return compile_declarative_affordances(gate3, relations, policy, benchmark)


def main() -> int:
    inputs = (GATE3, RELATIONS, POLICY, BENCHMARK)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    affordances = {item["affordance_id"]: item for item in result["affordance_certificates"]}
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate3_relation_registry_evidence_is_self_verified", result["round_656_gate3_evidence_identity"] == "e8d4a0a31a3e0b2e5c9886414fbd1b835165a85e1aac8e71c13bf5bdaab46bfa")
    check("four_generic_predicate_forms_are_compiled", result["predicate_grammar_count"] == 4)
    check("five_affordances_compile_sixteen_predicate_certificates", result["affordance_descriptor_count"] == 5 and result["predicate_certificate_count"] == 16)
    check("three_available_and_two_unresolved_dispositions_are_preserved", result["disposition_counts"] == {"available": 3, "unavailable": 0, "unresolved": 2})
    pick = affordances["pick-parcel-a"]
    pick_evidence = [item["evidence"] for item in pick["predicate_certificates"]]
    check("pick_requires_reach_capability_payload_and_aperture", pick["disposition"] == "available" and all(item["status"] == "true" for item in pick["predicate_certificates"]) and any(item.get("property") == "mass_kg" and item["margin"] == 0.8 for item in pick_evidence) and any(item.get("property") == "half_extent_m" and abs(item["margin"] - 0.02) < 1e-12 for item in pick_evidence))
    place = affordances["place-parcel-a"]
    check("place_remains_unresolved_without_attachment_receipt", place["disposition"] == "unresolved" and place["failure_reason"] == "incomplete_physical_evidence" and place["predicate_certificates"][0]["status"] == "unresolved")
    passage = affordances["pass-person-a"]
    check("passage_requires_swept_clearance_and_locomotion", passage["disposition"] == "available" and [item["status"] for item in passage["predicate_certificates"]] == ["true", "true"])
    opening = affordances["open-door-b"]
    check("open_remains_unresolved_when_relation_certificate_is_missing", opening["disposition"] == "unresolved" and opening["failure_reason"] == "incomplete_predicate_set" and opening["predicate_certificates"][0]["evidence"]["reason"] == "missing_relation_certificate")
    stabilize = affordances["stabilize-parcel-a"]
    check("stabilization_requires_contact_overlap_dependency_and_capability", stabilize["disposition"] == "available" and all(item["status"] == "true" for item in stabilize["predicate_certificates"]))
    check("causal_effect_schemas_are_complete_but_never_executed", not result["causal_effect_execution_performed"] and all(not item["effect_executed"] and set(item["causal_effect_schema"]) == {"effect_type", "target_id", "state_changes", "relation_changes"} for item in affordances.values()))
    check("compiler_uses_uniform_descriptor_and_certificate_shapes", len({tuple(sorted(item.keys())) for item in affordances.values()}) == 1 and all(item["predicate_certificates"] for item in affordances.values()))
    predicate_ids = [predicate["predicate_certificate_id"] for item in affordances.values() for predicate in item["predicate_certificates"]]
    check("affordances_are_unique_and_repeated_physical_predicates_share_content_ids", len({item["affordance_certificate_id"] for item in affordances.values()}) == 5 and len(predicate_ids) == 16 and len(set(predicate_ids)) == 12 and all(len(identity) == 64 for identity in predicate_ids))
    check("compilation_performs_no_effect_execution_selection_or_proposal", result["affordance_compilation_executed"] and not result["causal_effect_execution_performed"] and not result["action_selection_executed"] and not result["proposal_emitted"])

    with tempfile.TemporaryDirectory(prefix="wm656-g4-") as temporary:
        directory = Path(temporary)
        output = directory / "nested/result.json"
        run = subprocess.run([
            sys.executable, str(ROOT / "build_declarative_affordances.py"),
            "--gate3", str(GATE3), "--relations", str(RELATIONS),
            "--policy", str(POLICY), "--benchmark", str(BENCHMARK), "--output", str(output),
        ], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("declarative_affordance_compilation_receipt_id") == result["declarative_affordance_compilation_receipt_id"] == build()["declarative_affordance_compilation_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        base = json.loads(POLICY.read_text())
        attacks = (
            lambda value: value["predicate_grammar"].pop("relation_truth"),
            lambda value: value["affordance_descriptors"][0]["predicate_conjunction"][0].__setitem__("predicate", "language_guess"),
            lambda value: value["affordance_descriptors"][0]["predicate_conjunction"][0].pop("required_truth"),
            lambda value: value["affordance_descriptors"][0]["predicate_conjunction"][1].__setitem__("actor_id", "unknown"),
            lambda value: value["affordance_descriptors"][0]["predicate_conjunction"][1].__setitem__("capability_id", "unknown"),
            lambda value: value["affordance_descriptors"][0]["predicate_conjunction"][2].__setitem__("dimension", "m"),
            lambda value: value["affordance_descriptors"][0]["causal_effect_schema"].pop("relation_changes"),
            lambda value: value["affordance_descriptors"][0]["predicate_conjunction"].extend(copy.deepcopy(value["affordance_descriptors"][0]["predicate_conjunction"]) * 20),
        )
        refused = []
        for index, attack in enumerate(attacks):
            value = copy.deepcopy(base)
            attack(value)
            path = directory / f"policy-attack-{index}.json"
            path.write_bytes(canonical(value))
            try:
                build(policy=path)
                refused.append(False)
            except (DeclarativeAffordanceCompilationError, ValueError, OSError):
                refused.append(True)
        bad_gate3 = json.loads(GATE3.read_text())
        bad_gate3["physical_relation_operator_registry_receipt_id"] = "0" * 64
        path = directory / "bad-gate3.json"
        path.write_bytes(canonical(bad_gate3))
        try:
            build(gate3=path)
            refused.append(False)
        except (DeclarativeAffordanceCompilationError, ValueError, OSError):
            refused.append(True)
        check("grammar_predicate_entity_capability_dimension_effect_resource_and_lineage_attacks_fail_closed", all(refused))

    check("nonvisual_untrained_nondispatching_authority_boundary", not any(result[key] for key in ("visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {
        "schema": "worldmodel.round656.declarative-affordance-compilation-evidence.v1",
        "round": 656, "gate": 4, "status": "pass" if passed == 16 else "fail",
        "checks": checks, "checks_passed": passed, "checks_total": 16,
        "round_656_gate3_evidence_identity": result["round_656_gate3_evidence_identity"],
        "declarative_affordance_compilation_receipt_id": result["declarative_affordance_compilation_receipt_id"],
        "predicate_grammar_count": result["predicate_grammar_count"],
        "affordance_certificate_count": result["affordance_descriptor_count"],
        "predicate_certificate_count": result["predicate_certificate_count"],
        "disposition_counts": result["disposition_counts"],
        "affordance_certificate_ids": [item["affordance_certificate_id"] for item in result["affordance_certificates"]],
        "affordance_compilation_executed": True, "causal_effect_execution_performed": False,
        "action_selection_executed": False, "proposal_emitted": False,
        "repository_fixture_only": True, "visual_processing_performed": False,
        "training_executed": False, "hardware_dispatch_performed": False,
        "safety_approval_received": False, "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-656-declarative-affordance-compilation-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE3_RECEIPT = "fcb4f7d1b0059a67a328a76b4b5ab8c403ed70852623157120a8774e75c2d215"
GATE3_EVIDENCE = "e8d4a0a31a3e0b2e5c9886414fbd1b835165a85e1aac8e71c13bf5bdaab46bfa"
POLICY_SHA256 = "8bcee799e88a09ddf68a840e01ed369fad7ac2b8e17184a30d459f9be1666440"
BENCHMARK_SHA256 = "d217966317a1971568cb4bdad4594712268bb46abab37677ace538f891705262"


class DeclarativeAffordanceCompilationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise DeclarativeAffordanceCompilationError("JSON input differs") from error
    if not isinstance(value, dict):
        raise DeclarativeAffordanceCompilationError("JSON root differs")
    return value


def _self_valid(value: dict[str, Any]) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    return stored == hashlib.sha256(canonical(unsigned)).hexdigest()


def compile_declarative_affordances(
    gate3_evidence_path: Path,
    relations_path: Path,
    policy_path: Path,
    benchmark_path: Path,
) -> dict[str, Any]:
    gate3 = _load(gate3_evidence_path)
    if not (gate3.get("schema") == "worldmodel.round656.physical-relation-operator-registry-evidence.v1" and gate3.get("status") == "pass" and gate3.get("evidence_identity") == GATE3_EVIDENCE and gate3.get("physical_relation_operator_registry_receipt_id") == GATE3_RECEIPT and gate3.get("physical_execution_authorized") is False and _self_valid(gate3)):
        raise DeclarativeAffordanceCompilationError("Gate 3 evidence differs")
    relations = _load(relations_path)
    if relations.get("physical_relation_operator_registry_receipt_id") != GATE3_RECEIPT or relations.get("round_656_gate2_evidence_identity") != gate3.get("round_656_gate2_evidence_identity"):
        raise DeclarativeAffordanceCompilationError("relation registry differs")
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256 or hashlib.sha256(benchmark_path.read_bytes()).hexdigest() != BENCHMARK_SHA256:
        raise DeclarativeAffordanceCompilationError("frozen Gate 4 input bytes differ")
    policy, benchmark = _load(policy_path), _load(benchmark_path)
    if policy.get("round_656_gate3_receipt_id") != GATE3_RECEIPT or policy.get("status") != "frozen-before-execution":
        raise DeclarativeAffordanceCompilationError("Gate 4 policy differs")
    grammar = policy.get("predicate_grammar")
    expected_grammar = {
        "relation_truth": ["query_id", "required_truth"],
        "capability_present": ["actor_id", "capability_id"],
        "property_upper_lte": ["entity_id", "property", "limit", "dimension"],
        "geometry_full_extent_lte": ["entity_id", "property", "axis", "limit", "dimension"],
    }
    if grammar != expected_grammar:
        raise DeclarativeAffordanceCompilationError("predicate grammar differs")
    descriptors = policy.get("affordance_descriptors")
    descriptor_fields = {"affordance_id", "actor_domain", "target_domain", "required_capabilities", "predicate_conjunction", "causal_effect_schema", "constraint_families", "failure_semantics"}
    if not isinstance(descriptors, list) or not descriptors or len(descriptors) > policy["resource_bounds"]["maximum_affordance_descriptors"] or any(set(item) != descriptor_fields for item in descriptors):
        raise DeclarativeAffordanceCompilationError("affordance descriptors differ")
    entities = {entity["entity_id"]: entity for scene in benchmark["scenes"] for entity in scene["entities"]}
    type_by_entity = {entity["entity_id"]: entity["type_id"] for scene in benchmark["scenes"] for entity in scene["entities"]}
    relation_by_query = {item["query_id"]: item for item in relations["relation_certificates"]}
    capabilities = policy.get("capability_registry", {})
    certificates: list[dict[str, Any]] = []

    for descriptor in descriptors:
        predicates = descriptor["predicate_conjunction"]
        if not isinstance(predicates, list) or not predicates or len(predicates) > policy["resource_bounds"]["maximum_predicates_per_affordance"]:
            raise DeclarativeAffordanceCompilationError("predicate resource differs")
        effect = descriptor["causal_effect_schema"]
        if set(effect) != {"effect_type", "target_id", "state_changes", "relation_changes"} or effect["target_id"] not in entities or not effect["state_changes"] or not effect["relation_changes"] or len(effect["state_changes"]) + len(effect["relation_changes"]) > policy["resource_bounds"]["maximum_effect_changes"]:
            raise DeclarativeAffordanceCompilationError("effect schema differs")
        if type_by_entity[effect["target_id"]] not in descriptor["target_domain"]:
            raise DeclarativeAffordanceCompilationError("target domain differs")
        predicate_results: list[dict[str, Any]] = []
        actor_ids: set[str] = set()
        for predicate in predicates:
            kind = predicate.get("predicate")
            if kind not in grammar or set(predicate) != {"predicate", *grammar[kind]}:
                raise DeclarativeAffordanceCompilationError("unknown or malformed predicate")
            status: str
            evidence: dict[str, Any]
            if kind == "relation_truth":
                relation = relation_by_query.get(predicate["query_id"])
                if relation is None:
                    status, evidence = "unresolved", {"reason": "missing_relation_certificate", "query_id": predicate["query_id"]}
                elif relation["truth"] == "unresolved":
                    status, evidence = "unresolved", {"reason": "relation_truth_unresolved", "query_id": predicate["query_id"], "relation_certificate_id": relation["relation_certificate_id"]}
                else:
                    status = "true" if relation["truth"] == predicate["required_truth"] else "false"
                    evidence = {"query_id": predicate["query_id"], "required_truth": predicate["required_truth"], "actual_truth": relation["truth"], "relation_certificate_id": relation["relation_certificate_id"]}
            elif kind == "capability_present":
                actor_id = predicate["actor_id"]
                if actor_id not in entities:
                    raise DeclarativeAffordanceCompilationError("unknown capability actor")
                actor_ids.add(actor_id)
                present = predicate["capability_id"] in capabilities.get(actor_id, [])
                status, evidence = ("true" if present else "false"), {"actor_id": actor_id, "capability_id": predicate["capability_id"], "present": present}
            elif kind == "property_upper_lte":
                entity = entities.get(predicate["entity_id"])
                value = entity.get(predicate["property"]) if entity else None
                if not isinstance(value, list) or len(value) != 2:
                    status, evidence = "unresolved", {"reason": "missing_property", "entity_id": predicate["entity_id"], "property": predicate["property"]}
                else:
                    passed = value[1] <= predicate["limit"]
                    status, evidence = ("true" if passed else "false"), {"entity_id": predicate["entity_id"], "property": predicate["property"], "upper": value[1], "limit": predicate["limit"], "dimension": predicate["dimension"], "margin": predicate["limit"] - value[1]}
            else:
                entity = entities.get(predicate["entity_id"])
                value = entity.get(predicate["property"]) if entity else None
                axis = predicate["axis"]
                if not isinstance(value, list) or axis < 0 or axis >= len(value):
                    status, evidence = "unresolved", {"reason": "missing_geometry", "entity_id": predicate["entity_id"], "property": predicate["property"]}
                else:
                    full_extent = 2.0 * value[axis]
                    passed = full_extent <= predicate["limit"]
                    status, evidence = ("true" if passed else "false"), {"entity_id": predicate["entity_id"], "property": predicate["property"], "axis": axis, "full_extent": full_extent, "limit": predicate["limit"], "dimension": predicate["dimension"], "margin": predicate["limit"] - full_extent}
            predicate_certificate = {"predicate": kind, "status": status, "evidence": evidence}
            predicate_certificate["predicate_certificate_id"] = hashlib.sha256(canonical(predicate_certificate)).hexdigest()
            predicate_results.append(predicate_certificate)

        if len(actor_ids) != 1:
            raise DeclarativeAffordanceCompilationError("actor identity differs")
        actor_id = next(iter(actor_ids))
        if type_by_entity[actor_id] not in descriptor["actor_domain"]:
            raise DeclarativeAffordanceCompilationError("actor domain differs")
        if not set(descriptor["required_capabilities"]) <= set(capabilities.get(actor_id, [])):
            raise DeclarativeAffordanceCompilationError("required capability registry differs")
        statuses = {item["status"] for item in predicate_results}
        if "unresolved" in statuses:
            disposition, failure_reason = "unresolved", descriptor["failure_semantics"]["unresolved"]
        elif "false" in statuses:
            disposition, failure_reason = "unavailable", descriptor["failure_semantics"]["false"]
        else:
            disposition, failure_reason = "available", None
        certificate = {
            "affordance_id": descriptor["affordance_id"], "actor_id": actor_id,
            "target_id": effect["target_id"], "actor_domain": descriptor["actor_domain"],
            "target_domain": descriptor["target_domain"], "required_capabilities": descriptor["required_capabilities"],
            "predicate_certificates": predicate_results, "causal_effect_schema": effect,
            "constraint_families": descriptor["constraint_families"], "disposition": disposition,
            "failure_reason": failure_reason, "effect_executed": False,
        }
        certificate["affordance_certificate_id"] = hashlib.sha256(canonical(certificate)).hexdigest()
        certificates.append(certificate)

    counts = {name: sum(item["disposition"] == name for item in certificates) for name in ("available", "unavailable", "unresolved")}
    if counts != policy["expected_disposition_counts"]:
        raise DeclarativeAffordanceCompilationError(f"disposition counts differ: {counts}")
    result: dict[str, Any] = {
        "schema": "worldmodel.round656.declarative-affordance-compilation.v1",
        "status": "affordances_compiled",
        "round_656_gate3_evidence_identity": gate3["evidence_identity"],
        "round_656_gate3_receipt_id": GATE3_RECEIPT,
        "predicate_grammar_count": len(grammar),
        "affordance_descriptor_count": len(descriptors),
        "predicate_certificate_count": sum(len(item["predicate_certificates"]) for item in certificates),
        "disposition_counts": counts,
        "affordance_certificates": certificates,
        "affordance_compilation_executed": True,
        "causal_effect_execution_performed": False,
        "action_selection_executed": False,
        "proposal_emitted": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["declarative_affordance_compilation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


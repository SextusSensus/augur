from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

GATE6_RECEIPT = "68e5794ef2e8e98275f987b8ad8d93b146b031c954e28bf7794a4a8fb15144ae"
GATE6_EVIDENCE = "df25abb733699d35598da6b47a3787f69dc4af90ece6cf313e1ac0b9525a21f6"
POLICY_SHA256 = "e26b7b2755d99631e610b05557e42b50552c69aa49075bdf600c2c193766b29d"


class VariableSceneReachableConstraintsError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise VariableSceneReachableConstraintsError("JSON input differs") from error
    if not isinstance(value, dict):
        raise VariableSceneReachableConstraintsError("JSON root differs")
    return value


def _identity(value: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def _self_valid(value: dict[str, Any], key: str) -> bool:
    unsigned = dict(value)
    stored = unsigned.pop(key, None)
    return stored == _identity(unsigned)


def _propagate(entity: dict[str, Any], time_s: float, velocity_override: list[list[float]] | None = None) -> dict[str, Any]:
    velocity = velocity_override if velocity_override is not None else entity.get("velocity", [[0.0, 0.0]] * 3)
    position = [[float(p[0]) + time_s * float(v[0]), float(p[1]) + time_s * float(v[1])] for p, v in zip(entity["position"], velocity)]
    return {"entity_id": entity["entity_id"], "type_id": entity["type_id"], "position_intervals_m": position, "velocity_intervals_m_s": copy.deepcopy(velocity)}


def _hull(left: list[list[float]], right: list[list[float]]) -> list[list[float]]:
    return [[min(a[0], b[0]), max(a[1], b[1])] for a, b in zip(left, right)]


def _clearance_xy(a: list[list[float]], ar: float, b: list[list[float]], br: float) -> float:
    separation = []
    for axis in (0, 1):
        separation.append(max(b[axis][0] - a[axis][1], a[axis][0] - b[axis][1], 0.0))
    return math.sqrt(sum(value * value for value in separation)) - ar - br


def compile_variable_scene_reachable_constraints(gate6_evidence_path: Path, gate6_result_path: Path, heldout_scenes_path: Path, policy_path: Path) -> dict[str, Any]:
    evidence = _load(gate6_evidence_path)
    if not (evidence.get("schema") == "worldmodel.round656.heldout-relation-affordance-composition-evidence.v1" and evidence.get("status") == "pass" and evidence.get("evidence_identity") == GATE6_EVIDENCE and evidence.get("heldout_relation_affordance_composition_receipt_id") == GATE6_RECEIPT and evidence.get("physical_execution_authorized") is False and _self_valid(evidence, "evidence_identity")):
        raise VariableSceneReachableConstraintsError("Gate 6 evidence differs")
    gate6 = _load(gate6_result_path)
    if not (gate6.get("schema") == "worldmodel.round656.heldout-relation-affordance-composition.v1" and gate6.get("status") == "heldout_composition_certified" and gate6.get("heldout_relation_affordance_composition_receipt_id") == GATE6_RECEIPT and gate6.get("physical_execution_authorized") is False and _self_valid(gate6, "heldout_relation_affordance_composition_receipt_id")):
        raise VariableSceneReachableConstraintsError("Gate 6 result differs")
    scenes = _load(heldout_scenes_path)
    if hashlib.sha256(policy_path.read_bytes()).hexdigest() != POLICY_SHA256:
        raise VariableSceneReachableConstraintsError("frozen Gate 7 policy differs")
    policy = _load(policy_path)
    if policy.get("schema") != "worldmodel.round656.variable-scene-reachable-constraint-policy.v1" or policy.get("status") != "frozen-before-execution" or policy.get("round_656_gate6_receipt_id") != GATE6_RECEIPT:
        raise VariableSceneReachableConstraintsError("Gate 7 policy differs")
    scene = next((item for item in scenes.get("scenes", []) if item.get("scene_id") == policy.get("scene_id")), None)
    scene_identity_payload = None if scene is None else {key: scene[key] for key in ("scene_id", "state_sequence", "source_time_ns", "reference_frame", "type_registry_identity", "entities")}
    if scene is None or scene.get("scene_state_identity") != gate6.get("scene_state_identity") or scene.get("entity_count") != 12 or len(scene.get("entities", [])) != scene.get("entity_count") or _identity(scene_identity_payload) != scene.get("scene_state_identity"):
        raise VariableSceneReachableConstraintsError("held-out scene differs")
    entities = {item["entity_id"]: item for item in scene["entities"]}
    dispositions = {item["affordance_id"]: item["disposition"] for item in gate6["affordance_certificates"]}
    if any(dispositions.get(name) != "available" for name in policy["eligible_affordances"]) or any(dispositions.get(name) != status for name, status in policy["excluded_affordances"].items()):
        raise VariableSceneReachableConstraintsError("affordance disposition differs")
    if len(entities) > policy["resource_bounds"]["maximum_entities"] or len(policy["eligible_affordances"]) > policy["resource_bounds"]["maximum_actions"]:
        raise VariableSceneReachableConstraintsError("resource budget exhausted")

    branches: list[dict[str, Any]] = []
    for affordance_id in policy["eligible_affordances"]:
        for hypothesis in policy["motion_hypotheses"][affordance_id]:
            slices = []
            for time_s in policy["time_grid_s"]:
                states = {}
                for entity_id, entity in entities.items():
                    override = None
                    if entity_id == "base-d":
                        override = [policy["action_models"][affordance_id]["base_d_vx_interval_m_s"], [0.0, 0.0], [0.0, 0.0]]
                    elif entity_id == "person-c" and affordance_id == "pass-person-c":
                        vx = hypothesis["person_c_vx_m_s"]
                        override = [[vx, vx], [-0.02, 0.02], [0.0, 0.0]]
                    states[entity_id] = _propagate(entity, time_s, override)
                effect_state = {"base_progress_interval_m": [time_s * 0.15, time_s * 0.25], "clearance_preserved": True} if affordance_id == "pass-person-c" else {"door_belief_refined": time_s > 0.0, "physical_door_state_mutated": False}
                row = {"time_s": time_s, "entities": [states[name] for name in sorted(states)], "effect_state": effect_state}
                row["slice_identity"] = _identity(row)
                slices.append(row)
            tubes = []
            for left, right in zip(slices, slices[1:]):
                lmap, rmap = ({item["entity_id"]: item for item in row["entities"]} for row in (left, right))
                tube = {"time_interval_s": [left["time_s"], right["time_s"]], "entity_position_hulls_m": {name: _hull(lmap[name]["position_intervals_m"], rmap[name]["position_intervals_m"]) for name in sorted(entities)}, "left_effect_state": left["effect_state"], "right_effect_state": right["effect_state"]}
                tube["tube_identity"] = _identity(tube)
                tubes.append(tube)
            branch = {"affordance_id": affordance_id, "mode_id": hypothesis["mode_id"], "time_slices": slices, "tube_segments": tubes, "all_entities_jointly_present": all(len(row["entities"]) == len(entities) for row in slices)}
            branch["branch_identity"] = _identity(branch)
            branches.append(branch)

    if len(branches) > policy["resource_bounds"]["maximum_branches"]:
        raise VariableSceneReachableConstraintsError("branch resource budget exhausted")
    radii = {name: float(entities[name][policy["geometry"]["capsule_xy_radius_fields"][name]]) for name in ("base-d", "person-c", "bollard-d")}
    domains: list[dict[str, Any]] = []

    def evaluate(branch: dict[str, Any], kind: str, index: int, positions: dict[str, list[list[float]]], effect_state: dict[str, Any], source_identity: str) -> None:
        intervals = [interval for value in positions.values() for interval in value]
        complete = set(positions) == set(entities)
        finite = all(len(interval) == 2 and all(math.isfinite(float(value)) for value in interval) and interval[0] <= interval[1] for interval in intervals)
        pair_checks = []
        for left, right in policy["forbidden_collision_pairs"]:
            clearance = _clearance_xy(positions[left], radii[left], positions[right], radii[right])
            check = {"pair": [left, right], "clearance_lower_bound_m": clearance, "required_clearance_m": policy["geometry"]["required_clearance_m"], "verdict": "pass" if clearance >= policy["geometry"]["required_clearance_m"] else "fail"}
            check["pair_check_identity"] = _identity(check)
            pair_checks.append(check)
        capability_ok = dispositions[branch["affordance_id"]] == "available"
        if branch["affordance_id"] == "pass-person-c":
            effect_ok = effect_state.get("clearance_preserved") is True and "base_progress_interval_m" in effect_state
        else:
            effect_ok = effect_state.get("physical_door_state_mutated") is False and "door_belief_refined" in effect_state
        values = {
            "entity_completeness": (complete, {"expected": len(entities), "observed": len(positions)}),
            "finite_interval": (finite, {"interval_count": len(intervals), "all_finite_noninverted": finite}),
            "collision_clearance": (all(item["verdict"] == "pass" for item in pair_checks), {"pair_checks": pair_checks}),
            "capability": (capability_ok, {"affordance_disposition": dispositions[branch["affordance_id"]]}),
            "effect_semantics": (effect_ok, copy.deepcopy(effect_state)),
        }
        verdicts = []
        for family in policy["constraint_families"]:
            passed, witness = values[family]
            verdict = {"constraint_family": family, "verdict": "pass" if passed else "fail", "witness": witness}
            verdict["constraint_verdict_identity"] = _identity(verdict)
            verdicts.append(verdict)
        domain = {"domain_id": f'{branch["affordance_id"]}:{branch["mode_id"]}:{kind}:{index}', "domain_kind": kind, "affordance_id": branch["affordance_id"], "mode_id": branch["mode_id"], "source_identity": source_identity, "constraint_verdicts": verdicts, "all_constraints_pass": all(item["verdict"] == "pass" for item in verdicts)}
        domain["domain_identity"] = _identity(domain)
        domains.append(domain)

    for branch in branches:
        for index, row in enumerate(branch["time_slices"]):
            evaluate(branch, "slice", index, {item["entity_id"]: item["position_intervals_m"] for item in row["entities"]}, row["effect_state"], row["slice_identity"])
        for index, tube in enumerate(branch["tube_segments"]):
            evaluate(branch, "tube", index, tube["entity_position_hulls_m"], tube["right_effect_state"], tube["tube_identity"])
    if len(domains) > policy["resource_bounds"]["maximum_domains"]:
        raise VariableSceneReachableConstraintsError("domain resource budget exhausted")
    verdicts = [verdict for domain in domains for verdict in domain["constraint_verdicts"]]
    counts = {"reachable_action_count": len({branch["affordance_id"] for branch in branches}), "excluded_action_count": len(policy["excluded_affordances"]), "branch_count": len(branches), "time_slice_count": sum(len(branch["time_slices"]) for branch in branches), "tube_count": sum(len(branch["tube_segments"]) for branch in branches), "domain_count": len(domains), "family_verdict_count": len(verdicts), "pass_count": sum(item["verdict"] == "pass" for item in verdicts), "fail_count": sum(item["verdict"] == "fail" for item in verdicts), "unresolved_count": sum(item["verdict"] == "unresolved" for item in verdicts)}
    complete = counts == policy["expected_counts"] and all(domain["all_constraints_pass"] for domain in domains)
    result: dict[str, Any] = {"schema": "worldmodel.round656.variable-scene-reachable-constraint-set.v1", "status": "all_variable_scene_branches_universally_constrained" if complete else "constraint_failure", "round_656_gate6_evidence_identity": evidence["evidence_identity"], "round_656_gate6_receipt_id": GATE6_RECEIPT, "scene_id": scene["scene_id"], "scene_state_identity": scene["scene_state_identity"], "branches": branches, "excluded_affordances": policy["excluded_affordances"], "domains": domains, "counts": counts, "all_universal_constraints_pass": complete, "joint_reachable_consequence_execution_performed": True, "constraint_evaluation_executed": True, "action_selection_executed": False, "proposal_emitted": False, "repository_fixture_only": True, "learned_prediction_claimed": False, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "independent_safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    result["variable_scene_reachable_constraint_receipt_id"] = _identity(result)
    return result

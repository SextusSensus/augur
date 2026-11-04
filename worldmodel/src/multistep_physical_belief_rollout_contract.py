from __future__ import annotations

import hashlib
import json
import math
from collections import deque
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

SEAL_IDENTITY = "f841c8fff987ba6d4dee7504b922e289babd351839941de4c2d3a04888225d43"
SEAL_SCHEMA = "worldmodel.round651.packaging-regression-seal-evidence.v1"
ACTIONS = ("reverse", "hold", "forward")
OPERATIONS = (
    "complete_state_materialization",
    "contact_geometry_regeneration",
    "contact_frame_jacobian_relinearization",
    "mass_compliance_delassus_reconstruction",
    "continuous_event_contact_response",
    "complete_branch_transition",
    "physical_constraint_revalidation",
)
OUTPUTS = (
    "complete_node_states",
    "parent_and_action_ancestry",
    "per_depth_physics_receipts",
    "uncertainty_and_constraint_certificates",
    "terminal_policy_costs",
    "robust_policy_and_first_action_or_abstention",
)


class MultistepPhysicalBeliefRolloutContractError(ValueError):
    pass


def _load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise MultistepPhysicalBeliefRolloutContractError("JSON root must be an object")
    return value


def _verify_seal(path: Path) -> dict[str, Any]:
    value = _load_object(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != SEAL_SCHEMA
        or value.get("round") != 651
        or value.get("gate") != 10
        or value.get("status") != "pass"
        or value.get("seal_gate_closed") is not True
        or stored != SEAL_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("physical_execution_authorized") is not False
    ):
        raise MultistepPhysicalBeliefRolloutContractError("Round 651 seal differs")
    return value


def compile_multistep_physical_belief_rollout_contract(
    seal_path: Path, contract_path: Path
) -> dict[str, Any]:
    _verify_seal(seal_path)
    q = _load_object(contract_path)
    expected_fields = {
        "schema",
        "contract_id",
        "round_651_seal_evidence_identity",
        "root_state",
        "units",
        "horizon",
        "actions",
        "per_depth_operations",
        "observation_policy",
        "uncertainty_policy",
        "required_outputs",
        "modalities",
        "authority",
    }
    if set(q) != expected_fields:
        raise MultistepPhysicalBeliefRolloutContractError("contract fields differ")
    if (
        q["schema"] != "worldmodel.multistep-physical-belief-rollout-contract.v1"
        or q["contract_id"] != "round652-depth3-branching-physical-relinearization"
        or q["round_651_seal_evidence_identity"] != SEAL_IDENTITY
        or q["authority"] != AUTHORITY
        or q["modalities"]
        != {"image_input": False, "image_output": False, "video_input": False, "video_output": False}
    ):
        raise MultistepPhysicalBeliefRolloutContractError("identity, modality, or authority differs")
    root = q["root_state"]
    if root != {
        "state_sequence": 43,
        "timestamp_s": 12.502,
        "source": "round651-consecutive-fresh-feedback-revalidation",
    }:
        raise MultistepPhysicalBeliefRolloutContractError("root state differs")
    if q["units"] != {
        "time": "s",
        "position": "m",
        "linear_velocity": "m/s",
        "angular_velocity": "rad/s",
        "force": "N",
        "impulse": "N*s",
    }:
        raise MultistepPhysicalBeliefRolloutContractError("units differ")
    horizon = q["horizon"]
    if horizon != {
        "step_duration_s": 0.001,
        "maximum_depth": 3,
        "branch_factor": 3,
        "maximum_nodes": 40,
        "maximum_leaves": 27,
    }:
        raise MultistepPhysicalBeliefRolloutContractError("horizon differs")
    if not math.isfinite(horizon["step_duration_s"]) or horizon["step_duration_s"] <= 0:
        raise MultistepPhysicalBeliefRolloutContractError("step duration differs")
    if q["actions"] != [{"action_id": name, "order": i} for i, name in enumerate(ACTIONS)]:
        raise MultistepPhysicalBeliefRolloutContractError("action ordering differs")
    if tuple(q["per_depth_operations"]) != OPERATIONS:
        raise MultistepPhysicalBeliefRolloutContractError("per-depth operations differ")
    if q["observation_policy"] != "root_observed_then_predicted_state_with_optional_fresh_observation_reconciliation":
        raise MultistepPhysicalBeliefRolloutContractError("observation policy differs")
    if q["uncertainty_policy"] != {
        "representation": "declared_interval_corners",
        "maximum_corners_per_node": 32,
        "pruning": "only_proven_physically_infeasible_branches",
        "preserve_abstention": True,
        "learned_calibration_claimed": False,
    }:
        raise MultistepPhysicalBeliefRolloutContractError("uncertainty policy differs")
    if tuple(q["required_outputs"]) != OUTPUTS:
        raise MultistepPhysicalBeliefRolloutContractError("required outputs differ")

    nodes: list[dict[str, Any]] = []
    queue = deque([(0, None, (), 0)])
    while queue:
        node_index, parent_index, action_path, depth = queue.popleft()
        node_id = f"d{depth}-n{node_index}"
        node = {
            "node_id": node_id,
            "node_index": node_index,
            "parent_node_index": parent_index,
            "depth": depth,
            "action_path": list(action_path),
            "state_sequence": root["state_sequence"] + depth,
            "timestamp_s": root["timestamp_s"] + depth * horizon["step_duration_s"],
            "root_observation_bound": depth == 0,
            "predicted_state_input": depth > 0,
            "optional_fresh_observation_reconciliation": depth > 0,
            "required_physics_operations": [] if depth == 0 else list(OPERATIONS),
            "complete_state_required": True,
            "ancestry_preserved": True,
        }
        nodes.append(node)
        if depth < horizon["maximum_depth"]:
            first_child = len(nodes) + len(queue)
            for offset, action in enumerate(ACTIONS):
                queue.append((first_child + offset, node_index, action_path + (action,), depth + 1))
    if len(nodes) != horizon["maximum_nodes"]:
        raise MultistepPhysicalBeliefRolloutContractError("tree node count differs")
    leaves = [node for node in nodes if node["depth"] == horizon["maximum_depth"]]
    if len(leaves) != horizon["maximum_leaves"] or len({tuple(x["action_path"]) for x in leaves}) != len(leaves):
        raise MultistepPhysicalBeliefRolloutContractError("leaf policy count differs")

    result = {
        "schema": "worldmodel.multistep-physical-belief-rollout-plan.v1",
        "status": "complete_bounded_rollout_plan_materialized",
        "contract_id": q["contract_id"],
        "round_651_seal_evidence_identity": SEAL_IDENTITY,
        "root_state": root,
        "units": q["units"],
        "horizon": horizon,
        "action_order": list(ACTIONS),
        "per_depth_operations": list(OPERATIONS),
        "nodes": nodes,
        "node_count": len(nodes),
        "leaf_policy_count": len(leaves),
        "maximum_depth": horizon["maximum_depth"],
        "physics_relinearization_required_at_every_nonroot_node": all(
            tuple(node["required_physics_operations"]) == OPERATIONS for node in nodes if node["depth"] > 0
        ),
        "uncertainty_policy": q["uncertainty_policy"],
        "required_outputs": q["required_outputs"],
        "rollout_dynamics_executed": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "authority": AUTHORITY,
    }
    result["multistep_rollout_contract_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

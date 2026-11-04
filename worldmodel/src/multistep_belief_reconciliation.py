from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.multistep_physical_belief_rollout_contract import (
    MultistepPhysicalBeliefRolloutContractError,
    compile_multistep_physical_belief_rollout_contract,
)
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

GATE1_IDENTITY = "1b9a083f1be5c3059dd6620d133b85530f2f199cfa54de02e06341c7e8961b32"
GATE1_RECEIPT = "25491dd9d76dc3f6e20d56f004d57b6351b501d93cf0a97f7b0053a718ae7af8"
GATE8_IDENTITY = "2e568fb0aa382e845f12c0325cae754d9f8e624ef7021283addc1d2ce028c982"
GATE8_RECEIPT = "99be9cbab7795d6ff059da6d8ea002cfd8ca1fe31eef14dcf3ff5f0a02b91bec"
STATE_FIELDS = {
    "state_sequence",
    "timestamp_s",
    "deformable_position_m",
    "deformable_velocity_m_s",
    "rigid_center_m",
    "rigid_linear_velocity_m_s",
    "rigid_angular_velocity_rad_s",
    "rigid_orientation_quaternion_wxyz",
}


class MultistepBeliefReconciliationError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise MultistepBeliefReconciliationError("JSON root must be an object")
    return value


def _finite_vector(value: Any, length: int) -> bool:
    return isinstance(value, list) and len(value) == length and all(
        isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in value
    )


def _verified_gate1(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != "worldmodel.round652.multistep-physical-belief-rollout-contract-evidence.v1"
        or value.get("round") != 652
        or value.get("gate") != 1
        or value.get("status") != "pass"
        or value.get("checks_passed") != 16
        or stored != GATE1_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("multistep_rollout_contract_receipt_id") != GATE1_RECEIPT
        or value.get("physical_execution_authorized") is not False
    ):
        raise MultistepBeliefReconciliationError("Gate 1 evidence differs")
    return value


def _validate_state(state: Any) -> None:
    if not isinstance(state, dict) or set(state) != STATE_FIELDS:
        raise MultistepBeliefReconciliationError("complete state fields differ")
    if not isinstance(state["state_sequence"], int) or not math.isfinite(state["timestamp_s"]):
        raise MultistepBeliefReconciliationError("state sequence or timestamp differs")
    positions = state["deformable_position_m"]
    velocities = state["deformable_velocity_m_s"]
    ids = [f"n{i}" for i in range(7)]
    if list(positions) != ids or list(velocities) != ids or not all(_finite_vector(positions[x], 3) and _finite_vector(velocities[x], 3) for x in ids):
        raise MultistepBeliefReconciliationError("deformable state differs")
    if not all(_finite_vector(state[key], length) for key, length in (("rigid_center_m", 3), ("rigid_linear_velocity_m_s", 3), ("rigid_angular_velocity_rad_s", 3), ("rigid_orientation_quaternion_wxyz", 4))):
        raise MultistepBeliefReconciliationError("rigid state differs")
    norm = math.sqrt(sum(x * x for x in state["rigid_orientation_quaternion_wxyz"]))
    if abs(norm - 1.0) > 1e-12:
        raise MultistepBeliefReconciliationError("orientation differs")


def _advance_prior(parent: dict[str, Any], sequence: int, timestamp: float, dt: float) -> dict[str, Any]:
    return {
        "state_sequence": sequence,
        "timestamp_s": timestamp,
        "deformable_position_m": {
            node: [parent["deformable_position_m"][node][i] + dt * parent["deformable_velocity_m_s"][node][i] for i in range(3)]
            for node in parent["deformable_position_m"]
        },
        "deformable_velocity_m_s": {node: list(value) for node, value in parent["deformable_velocity_m_s"].items()},
        "rigid_center_m": [parent["rigid_center_m"][i] + dt * parent["rigid_linear_velocity_m_s"][i] for i in range(3)],
        "rigid_linear_velocity_m_s": list(parent["rigid_linear_velocity_m_s"]),
        "rigid_angular_velocity_rad_s": list(parent["rigid_angular_velocity_rad_s"]),
        "rigid_orientation_quaternion_wxyz": list(parent["rigid_orientation_quaternion_wxyz"]),
    }


def compile_multistep_belief_reconciliation(
    seal_path: Path,
    gate1_evidence_path: Path,
    rollout_contract_path: Path,
    belief_input_path: Path,
) -> dict[str, Any]:
    gate1 = _verified_gate1(gate1_evidence_path)
    try:
        plan = compile_multistep_physical_belief_rollout_contract(seal_path, rollout_contract_path)
    except MultistepPhysicalBeliefRolloutContractError as error:
        raise MultistepBeliefReconciliationError(str(error)) from error
    if plan["multistep_rollout_contract_receipt_id"] != gate1["multistep_rollout_contract_receipt_id"]:
        raise MultistepBeliefReconciliationError("Gate 1 replay differs")
    q = _load(belief_input_path)
    required = {
        "schema",
        "input_id",
        "gate_1_evidence_identity",
        "root_state",
        "root_state_lineage",
        "prediction_policy",
        "fresh_observations",
        "maximum_observation_age_s",
        "maximum_position_residual_norm_m",
        "maximum_velocity_residual_norm_m_s",
        "modalities",
        "authority",
    }
    if set(q) != required or q["schema"] != "worldmodel.multistep-belief-reconciliation-input.v1" or q["input_id"] != "round652-sequence43-root-with-depth2-fresh-correction":
        raise MultistepBeliefReconciliationError("belief input fields differ")
    if q["gate_1_evidence_identity"] != GATE1_IDENTITY or q["authority"] != AUTHORITY or q["modalities"] != {"image_input": False, "image_output": False, "video_input": False, "video_output": False}:
        raise MultistepBeliefReconciliationError("belief identity, modality, or authority differs")
    if q["prediction_policy"] != "constant_velocity_prior_without_action_or_contact_claim":
        raise MultistepBeliefReconciliationError("prediction policy differs")
    if q["root_state_lineage"] != {"round_651_gate_8_evidence_identity": GATE8_IDENTITY, "round_651_feedback_receipt_id": GATE8_RECEIPT, "selected_branch_id": "hold"}:
        raise MultistepBeliefReconciliationError("root lineage differs")
    root = q["root_state"]
    _validate_state(root)
    if root["state_sequence"] != plan["root_state"]["state_sequence"] or abs(root["timestamp_s"] - plan["root_state"]["timestamp_s"]) > 1e-12:
        raise MultistepBeliefReconciliationError("root state and plan differ")
    limits = (q["maximum_observation_age_s"], q["maximum_position_residual_norm_m"], q["maximum_velocity_residual_norm_m_s"])
    if any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) or x <= 0 for x in limits):
        raise MultistepBeliefReconciliationError("reconciliation limits differ")
    observations: dict[int, dict[str, Any]] = {}
    for observation in q["fresh_observations"]:
        fields = {"node_index", "state_sequence", "timestamp_s", "evaluation_timestamp_s", "rigid_center_m", "rigid_linear_velocity_m_s", "center_half_width_m", "linear_velocity_half_width_m_s", "valid"}
        if not isinstance(observation, dict) or set(observation) != fields or observation["node_index"] in observations:
            raise MultistepBeliefReconciliationError("observation fields differ")
        if not all(_finite_vector(observation[key], 3) for key in ("rigid_center_m", "rigid_linear_velocity_m_s", "center_half_width_m", "linear_velocity_half_width_m_s")) or any(x < 0 for key in ("center_half_width_m", "linear_velocity_half_width_m_s") for x in observation[key]):
            raise MultistepBeliefReconciliationError("observation values differ")
        observations[observation["node_index"]] = observation
    if set(observations) != {7}:
        raise MultistepBeliefReconciliationError("frozen fresh-observation placement differs")

    states: dict[int, dict[str, Any]] = {}
    records: list[dict[str, Any]] = []
    position_residuals: list[float] = []
    velocity_residuals: list[float] = []
    for node in plan["nodes"]:
        index = node["node_index"]
        if index == 0:
            prior = json.loads(json.dumps(root))
            source = "verified_round651_root_observation"
        else:
            prior = _advance_prior(states[node["parent_node_index"]], node["state_sequence"], node["timestamp_s"], plan["horizon"]["step_duration_s"])
            source = "constant_velocity_prior_from_parent_complete_belief"
        state = prior
        observation = observations.get(index)
        center_residual = 0.0
        velocity_residual = 0.0
        intervals = None
        if observation is not None:
            age = observation["evaluation_timestamp_s"] - observation["timestamp_s"]
            if not observation["valid"] or observation["state_sequence"] != node["state_sequence"] or abs(observation["timestamp_s"] - node["timestamp_s"]) > 1e-12 or age < 0 or age > q["maximum_observation_age_s"]:
                raise MultistepBeliefReconciliationError("observation freshness differs")
            center_residual = math.sqrt(sum((observation["rigid_center_m"][i] - prior["rigid_center_m"][i]) ** 2 for i in range(3)))
            velocity_residual = math.sqrt(sum((observation["rigid_linear_velocity_m_s"][i] - prior["rigid_linear_velocity_m_s"][i]) ** 2 for i in range(3)))
            if center_residual <= 0 or velocity_residual <= 0 or center_residual > q["maximum_position_residual_norm_m"] or velocity_residual > q["maximum_velocity_residual_norm_m_s"]:
                raise MultistepBeliefReconciliationError("observation residual differs")
            state = dict(prior)
            state["rigid_center_m"] = list(observation["rigid_center_m"])
            state["rigid_linear_velocity_m_s"] = list(observation["rigid_linear_velocity_m_s"])
            source = "fresh_rigid_observation_plus_predicted_unobserved_channels"
            intervals = {
                "rigid_center_interval_m": [[x - h, x + h] for x, h in zip(observation["rigid_center_m"], observation["center_half_width_m"])],
                "rigid_linear_velocity_interval_m_s": [[x - h, x + h] for x, h in zip(observation["rigid_linear_velocity_m_s"], observation["linear_velocity_half_width_m_s"])],
            }
            position_residuals.append(center_residual)
            velocity_residuals.append(velocity_residual)
        _validate_state(state)
        states[index] = state
        record = {
            "node_id": node["node_id"],
            "node_index": index,
            "parent_node_index": node["parent_node_index"],
            "depth": node["depth"],
            "action_path": node["action_path"],
            "complete_belief_state": state,
            "belief_source": source,
            "channel_provenance": {
                "rigid_center_m": "fresh_observation" if observation else source,
                "rigid_linear_velocity_m_s": "fresh_observation" if observation else source,
                "deformable_position_m": "predicted_or_verified_complete_belief",
                "deformable_velocity_m_s": "predicted_or_verified_complete_belief",
                "rigid_angular_velocity_rad_s": "predicted_or_verified_complete_belief",
                "rigid_orientation_quaternion_wxyz": "predicted_or_verified_complete_belief",
            },
            "fresh_observation_applied": observation is not None,
            "position_residual_norm_m": center_residual,
            "velocity_residual_norm_m_s": velocity_residual,
            "observation_intervals": intervals,
            "action_effect_applied": False,
            "contact_effect_applied": False,
        }
        record["belief_state_receipt_id"] = hashlib.sha256(canonical(record)).hexdigest()
        records.append(record)
    result = {
        "schema": "worldmodel.multistep-belief-reconciliation.v1",
        "status": "complete_multistep_belief_lineage_materialized",
        "gate_1_evidence_identity": GATE1_IDENTITY,
        "multistep_rollout_contract_receipt_id": plan["multistep_rollout_contract_receipt_id"],
        "root_state_lineage": q["root_state_lineage"],
        "prediction_policy": q["prediction_policy"],
        "belief_records": records,
        "complete_belief_state_count": len(records),
        "fresh_observation_reconciliation_count": len(observations),
        "maximum_position_residual_norm_m": max(position_residuals),
        "maximum_velocity_residual_norm_m_s": max(velocity_residuals),
        "all_parent_action_ancestry_preserved": all(record["parent_node_index"] == plan["nodes"][record["node_index"]]["parent_node_index"] for record in records),
        "all_states_complete": len(records) == plan["node_count"],
        "physics_relinearization_executed": False,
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
    result["multistep_belief_reconciliation_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

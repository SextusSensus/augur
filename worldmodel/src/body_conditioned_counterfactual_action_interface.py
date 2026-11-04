"""Typed, receipt-only counterfactual action proposals over structured environment state."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

import torch
from safetensors.torch import load_file, save_file

from .body_conditioned_environment_graph_adapter import inspect_graph_adapter_package
from .body_conditioned_environment_inference import MODEL_INPUTS, enforce_observation_policy, inspect_environment_inference_package
from .body_conditioned_physics_graph import ActionScoringPolicy, BodyConditionedPhysicsGraphCore, PhysicsGraphConfig, counterfactual_rollout, score_counterfactual_actions
from .contracts import ContractValidationError


SCHEMA = "worldmodel.structured-counterfactual-action-request.v1"
HEX = set("0123456789abcdef")


def canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("counterfactual JSON is unreadable") from exc
    reject(not isinstance(value, dict), "counterfactual JSON root differs")
    return value


def is_hash(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and set(value) <= HEX


def validate_action_request(raw: Mapping[str, Any]) -> dict[str, Any]:
    fields = {"schema", "request_id", "environment_state_id", "environment_timestamp_ns", "request_timestamp_ns", "maximum_state_age_ns", "capability_manifest_sha256", "controlled_body_id", "horizon_steps", "action_semantics", "supported_capabilities", "candidates", "scoring_policy", "authority"}
    reject(not isinstance(raw, Mapping) or set(raw) != fields or raw.get("schema") != SCHEMA, "counterfactual request fields differ")
    reject(not isinstance(raw["request_id"], str) or not raw["request_id"] or not is_hash(raw["environment_state_id"]) or not is_hash(raw["capability_manifest_sha256"]), "counterfactual request identity differs")
    for name in ("environment_timestamp_ns", "request_timestamp_ns", "maximum_state_age_ns", "horizon_steps"):
        reject(not isinstance(raw[name], int) or isinstance(raw[name], bool), f"{name} differs")
    reject(raw["maximum_state_age_ns"] <= 0 or raw["request_timestamp_ns"] < raw["environment_timestamp_ns"] or raw["request_timestamp_ns"] - raw["environment_timestamp_ns"] > raw["maximum_state_age_ns"], "environment state is stale")
    reject(raw["horizon_steps"] < 8 or raw["horizon_steps"] > 128, "counterfactual horizon differs")
    semantics = raw["action_semantics"]
    semantic_fields = {"type", "units", "channels", "model_channel_indices", "minimum", "maximum", "required_capability"}
    reject(not isinstance(semantics, Mapping) or set(semantics) != semantic_fields or semantics["type"] != "body-frame-planar-acceleration-proposal" or semantics["units"] != "m/s^2", "action semantics differ")
    count = len(semantics["channels"])
    reject(count != 2 or any(not isinstance(x, str) or not x for x in semantics["channels"]) or len(set(semantics["channels"])) != count, "action channels differ")
    reject(semantics["model_channel_indices"] != [0, 1] or len(semantics["minimum"]) != count or len(semantics["maximum"]) != count, "action channel mapping differs")
    reject(any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in semantics["minimum"] + semantics["maximum"]) or any(lo >= hi for lo, hi in zip(semantics["minimum"], semantics["maximum"])), "action bounds differ")
    supported = raw["supported_capabilities"]
    reject(not isinstance(supported, list) or any(not isinstance(x, str) or not x for x in supported) or len(set(supported)) != len(supported), "supported capabilities differ")
    candidates = raw["candidates"]
    reject(not isinstance(candidates, list) or len(candidates) < 8 or len(candidates) > 64, "candidate count differs")
    ids = []
    vectors = set()
    for candidate in candidates:
        reject(not isinstance(candidate, Mapping) or set(candidate) != {"candidate_id", "values"} or not isinstance(candidate["candidate_id"], str) or not candidate["candidate_id"], "candidate fields differ")
        values = candidate["values"]
        reject(not isinstance(values, list) or len(values) != count or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in values), "candidate values differ")
        reject(any(value < lo or value > hi for value, lo, hi in zip(values, semantics["minimum"], semantics["maximum"])), "candidate exceeds abstract action bounds")
        ids.append(candidate["candidate_id"]); vectors.add(tuple(float(x) for x in values))
    reject(len(set(ids)) != len(ids) or len(vectors) != len(candidates), "candidate identity or vector is duplicated")
    scoring = raw["scoring_policy"]
    reject(not isinstance(scoring, Mapping) or set(scoring) != {"minimum_member_feasibility", "maximum_constraint_probability", "epistemic_penalty", "aleatoric_penalty"}, "scoring policy fields differ")
    ActionScoringPolicy(**scoring).validate()
    reject(raw["authority"] != {"raw_actuator_values_requested": False, "dispatch_requested": False, "execution_authorized": False, "physical_execution_authorized": False}, "counterfactual request asks for authority")
    return dict(raw)


def _ensemble(job: Mapping[str, Any], checkpoint_path: Path) -> list[BodyConditionedPhysicsGraphCore]:
    state = load_file(str(checkpoint_path), device="cpu")
    config = job["model"]
    result = []
    for member in (0, 1, 2):
        model = BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(hidden_dimension=config["hidden_dimension"], message_layers=config["message_layers"], type_count=config["type_count"], epistemic_member_id=member))
        try:
            model.load_state_dict(state, strict=True)
        except Exception as exc:
            raise ContractValidationError("counterfactual model state differs") from exc
        model.eval(); result.append(model)
    return result


def execute_counterfactual_action_request(graph: Mapping[str, Any], inference: Mapping[str, Any], checkpoint: Path, job_path: Path, request_raw: Mapping[str, Any]) -> dict[str, Any]:
    request = validate_action_request(request_raw)
    metadata = graph["metadata"]; tensors = graph["tensors"]
    reject(request["environment_state_id"] != metadata["lineage"]["memory_state_id"] or request["environment_timestamp_ns"] != graph["scene"]["identity"]["timestamp_ns"], "request state lineage differs")
    reject(request["capability_manifest_sha256"] != graph["scene"]["identity"]["capability_manifest_sha256"], "request capability manifest differs")
    reject(request["controlled_body_id"] not in metadata["body_ids"], "controlled body differs")
    reject(inference["status"]["trained"] is not False or inference["status"]["decision_eligible"] is not False or inference["status"]["execution_authorized"] is not False, "upstream inference authority differs")
    policy = {"minimum_observation_confidence": 0.9, "allow_estimated_bodies": False}
    enforce_observation_policy(tensors["body_mask"], tensors["body_uncertainty"], tensors["body_estimated_mask"], policy)
    initial = {name: tensors[name].unsqueeze(0).contiguous() for name in MODEL_INPUTS}
    count = len(request["candidates"]); actions = torch.zeros((count, 32), dtype=torch.float32); masks = torch.zeros((count, 32), dtype=torch.bool)
    channels = request["action_semantics"]["model_channel_indices"]
    for row, candidate in enumerate(request["candidates"]):
        for channel, value in zip(channels, candidate["values"]):
            actions[row, channel] = float(value); masks[row, channel] = True
    controlled = metadata["body_ids"].index(request["controlled_body_id"])
    duration = float(tensors["duration_s"][0])
    def analytic_provider(current: Mapping[str, torch.Tensor], step: int) -> torch.Tensor:
        del step
        proposal = current["body"][..., :13].clone(); dt = current["duration_s"].view(-1, 1)
        acceleration = current["action"][:, :2]
        proposal[:, controlled, 7:9] = proposal[:, controlled, 7:9] + acceleration * dt
        proposal[:, :, :3] = proposal[:, :, :3] + proposal[:, :, 7:10] * dt.unsqueeze(-1)
        return proposal * current["body_mask"].unsqueeze(-1)
    provider_identity = hashlib.sha256(canonical({"schema": "worldmodel.planar-acceleration-analytic-provider.v1", "controlled_body_id": request["controlled_body_id"], "duration_s": duration, "integration": "semi-implicit-euler"})).hexdigest()
    job = read_json(job_path)
    with torch.inference_mode():
        rollout = counterfactual_rollout(_ensemble(job, checkpoint / "model.safetensors"), initial, actions, masks, request["horizon_steps"], analytic_provider, provider_identity, request["environment_state_id"])
        required = request["action_semantics"]["required_capability"]
        supported = [required in request["supported_capabilities"]] * count
        scored = score_counterfactual_actions(rollout, [item["candidate_id"] for item in request["candidates"]], supported, ActionScoringPolicy(**request["scoring_policy"]))
    terminal = rollout["steps"][-1]
    terminal_tensors = {"next_body_mean": terminal["next_body_mean"].cpu(), "epistemic_std": terminal["epistemic_std"].cpu(), "member_aleatoric_scale": terminal["member_aleatoric_scale"].cpu()}
    proposal = {"status": scored["status"], "selected_proposal": scored["selected_proposal"], "candidates": [{key: row[key] for key in ("candidate_id", "action_receipt", "terminal_branch_receipt", "robust_score", "eligible", "abstention_reasons", "minimum_member_feasibility", "maximum_constraint_probability", "epistemic_scale", "aleatoric_scale")} for row in scored["candidates"]], "output_contract": scored["output_contract"], "raw_actuator_values_returned": False, "dispatch_performed": False, "decision_eligible": False, "execution_authorized": False, "physical_execution_authorized": False}
    lineage = {"analytic_provider_identity": provider_identity, "parent_state_receipt": rollout["parent_state_receipt"], "action_receipts": rollout["action_receipts"], "branch_receipts": rollout["branch_receipts"], "epistemic_member_identities": rollout["epistemic_member_identities"], "horizon": rollout["horizon"]}
    return {"proposal": proposal, "lineage": lineage, "terminal_tensors": terminal_tensors}


def build_counterfactual_action_package(graph_package: Path, memory_path: Path, adapter_config: Path, inference_package: Path, checkpoint: Path, binding: Path, job: Path, inference_config: Path, request_path: Path, output: Path) -> dict[str, Any]:
    graph = inspect_graph_adapter_package(graph_package, memory_path, adapter_config)
    inference = inspect_environment_inference_package(inference_package, graph_package, memory_path, adapter_config, checkpoint, binding, job, inference_config)
    request = read_json(request_path); value = execute_counterfactual_action_request(graph, inference, checkpoint, job, request)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory); save_file(value["terminal_tensors"], str(temp / "terminal-consequences.safetensors"))
        (temp / "proposal.json").write_bytes(canonical(value["proposal"])); (temp / "lineage.json").write_bytes(canonical(value["lineage"]))
        status = {"counterfactual_reasoning_executed": True, "initialized_untrained_model": True, "decision_eligible": False, "raw_actuator_values_returned": False, "dispatch_performed": False, "training_executed": False, "simulation_eligible": False, "hardware_approved": False, "execution_authorized": False, "physical_execution_authorized": False}
        (temp / "status.json").write_bytes(canonical(status))
        scientific = {"schema": "worldmodel.structured-counterfactual-action-package.v1", "request_sha256": sha(request_path), "graph_manifest_sha256": sha(graph_package / "artifact_manifest.json"), "inference_manifest_sha256": sha(inference_package / "artifact_manifest.json"), "checkpoint_model_sha256": sha(checkpoint / "model.safetensors"), "parent_state_receipt": value["lineage"]["parent_state_receipt"], "analytic_provider_identity": value["lineage"]["analytic_provider_identity"], "candidate_count": len(value["lineage"]["action_receipts"]), "horizon": value["lineage"]["horizon"], "proposal_status": value["proposal"]["status"], "files": {name: sha(temp / name) for name in ("proposal.json", "lineage.json", "terminal-consequences.safetensors", "status.json")}}
        package_id = hashlib.sha256(canonical(scientific)).hexdigest(); manifest = {**scientific, "package_id": package_id}; (temp / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists(): shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_counterfactual_action_package(output, graph_package, memory_path, adapter_config, inference_package, checkpoint, binding, job, inference_config, request_path)


def inspect_counterfactual_action_package(package: Path, graph_package: Path, memory_path: Path, adapter_config: Path, inference_package: Path, checkpoint: Path, binding: Path, job: Path, inference_config: Path, request_path: Path) -> dict[str, Any]:
    manifest = read_json(package / "artifact_manifest.json"); proposal = read_json(package / "proposal.json"); lineage = read_json(package / "lineage.json"); status = read_json(package / "status.json")
    names = {"proposal.json", "lineage.json", "terminal-consequences.safetensors", "status.json"}
    reject(manifest.get("schema") != "worldmodel.structured-counterfactual-action-package.v1" or set(manifest.get("files", {})) != names or any(sha(package / name) != manifest["files"][name] for name in names), "counterfactual package receipt differs")
    scientific = {key: value for key, value in manifest.items() if key != "package_id"}; reject(manifest.get("package_id") != hashlib.sha256(canonical(scientific)).hexdigest(), "counterfactual package identity differs")
    graph = inspect_graph_adapter_package(graph_package, memory_path, adapter_config); inference = inspect_environment_inference_package(inference_package, graph_package, memory_path, adapter_config, checkpoint, binding, job, inference_config)
    expected = execute_counterfactual_action_request(graph, inference, checkpoint, job, read_json(request_path)); terminal = load_file(str(package / "terminal-consequences.safetensors"), device="cpu")
    reject(proposal != expected["proposal"] or lineage != expected["lineage"] or set(terminal) != set(expected["terminal_tensors"]) or any(not torch.equal(terminal[name], expected["terminal_tensors"][name]) for name in terminal), "counterfactual package content differs")
    reject(status != {"counterfactual_reasoning_executed": True, "initialized_untrained_model": True, "decision_eligible": False, "raw_actuator_values_returned": False, "dispatch_performed": False, "training_executed": False, "simulation_eligible": False, "hardware_approved": False, "execution_authorized": False, "physical_execution_authorized": False}, "counterfactual authority differs")
    return {"manifest": manifest, "proposal": proposal, "lineage": lineage, "status": status, "terminal_tensors": terminal}


__all__ = ["build_counterfactual_action_package", "execute_counterfactual_action_request", "inspect_counterfactual_action_package", "validate_action_request"]

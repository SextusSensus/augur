"""Fail-closed inference bridge from a Round 634 environment graph to the Round 631 core."""
from __future__ import annotations

import copy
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
from .body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore, PhysicsGraphConfig
from .contracts import ContractValidationError


CONFIG_SCHEMA = "worldmodel.body-conditioned-environment-inference-config.v1"
MODEL_INPUTS = {
    "body", "body_type", "body_mask", "relation", "relation_index", "relation_type",
    "relation_mask", "joint", "joint_index", "joint_type", "joint_mask", "contact",
    "contact_index", "contact_mask", "goal", "goal_mask", "action", "action_mask", "duration_s",
}
MODEL_OUTPUTS = {
    "next_body", "bounded_residual", "aleatoric_scale", "body_contact_logits",
    "constraint_violation_logits", "contact_mode_logits", "goal_conditioned_action_value",
    "feasibility_logit", "epistemic_member_identity", "body_mask", "contact_mask",
}
FALSE_AUTHORITY = {
    "trained": False,
    "evaluated": False,
    "decision_eligible": False,
    "simulation_eligible": False,
    "hardware_approved": False,
    "execution_authorized": False,
    "physical_execution_authorized": False,
}


def _canonical(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def _json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("inference JSON is unreadable") from exc
    _reject(not isinstance(value, dict), "inference JSON root differs")
    return value


def validate_inference_config(raw: Mapping[str, Any]) -> dict[str, Any]:
    fields = {"schema", "minimum_observation_confidence", "allow_estimated_bodies", "device", "dtype"}
    _reject(not isinstance(raw, Mapping) or set(raw) != fields or raw.get("schema") != CONFIG_SCHEMA, "inference config differs")
    confidence = raw["minimum_observation_confidence"]
    _reject(isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0.0 <= confidence <= 1.0, "minimum observation confidence differs")
    _reject(type(raw["allow_estimated_bodies"]) is not bool, "estimated-body policy differs")
    _reject(raw["device"] != "cpu" or raw["dtype"] != "float32", "inference runtime differs")
    return dict(raw)


def enforce_observation_policy(body_mask: torch.Tensor, uncertainty: torch.Tensor, estimated_mask: torch.Tensor, policy: Mapping[str, Any]) -> None:
    """Abstain before model execution when structured state is too uncertain for policy."""
    _reject(body_mask.ndim != 1 or body_mask.dtype != torch.bool or uncertainty.shape != (body_mask.shape[0], 13) or estimated_mask.shape != body_mask.shape or estimated_mask.dtype != torch.bool, "observation policy tensor contract differs")
    _reject(not bool(body_mask.any()), "environment graph has no bodies")
    confidence = uncertainty[:, 12]
    _reject(not bool(torch.isfinite(uncertainty).all()) or bool(((confidence < 0.0) | (confidence > 1.0))[body_mask].any()), "observation uncertainty differs")
    _reject(bool((confidence[body_mask] < policy["minimum_observation_confidence"]).any()), "observation confidence is below inference policy")
    _reject(not policy["allow_estimated_bodies"] and bool(estimated_mask[body_mask].any()), "estimated body requires abstention")


def _validate_initialized_checkpoint(checkpoint: Path, binding: Path, job: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    metadata = _json(checkpoint / "checkpoint.json")
    status = _json(checkpoint / "status.json")
    manifest = _json(checkpoint / "artifact_manifest.json")
    binding_meta = _json(binding / "binding.json")
    job_meta = _json(job)
    files = {p.name: _sha(p) for p in checkpoint.iterdir() if p.is_file() and p.name != "artifact_manifest.json"}
    _reject(manifest != {"schema": "worldmodel.body-conditioned-resume-checkpoint-manifest.v1", "checkpoint_id": metadata.get("checkpoint_id"), "files": files}, "checkpoint manifest differs")
    scientific = {k: v for k, v in metadata.items() if k != "checkpoint_id"}
    _reject(metadata.get("checkpoint_id") != hashlib.sha256(_canonical(scientific)).hexdigest(), "checkpoint identity differs")
    _reject(metadata.get("payloads", {}).get("model.safetensors") != _sha(checkpoint / "model.safetensors"), "checkpoint model receipt differs")
    _reject(status != {"atomic_commit": True, "resume_exact": True, "initialized_only": True, "training_executed": False, "dataset_rows_consumed_for_training": 0, "backward_calls": 0, "optimizer_steps": 0, "physical_execution_authorized": False}, "checkpoint is not an initialized-only artifact")
    _reject(any(metadata.get("authority", {}).values()) or metadata.get("state", {}).get("optimizer_step") != 0, "checkpoint authority or training state differs")
    _reject(binding_meta.get("checkpoint", {}).get("sha256") != _sha(checkpoint / "model.safetensors") or binding_meta.get("checkpoint", {}).get("initialized_only") is not True or binding_meta.get("checkpoint", {}).get("trained_weights") is not False, "binding checkpoint lineage differs")
    _reject(binding_meta.get("job_sha256") != _sha(job) or binding_meta.get("job_id") != job_meta.get("job_id"), "model job lineage differs")
    _reject(job_meta.get("model", {}).get("family") != "body-conditioned-physics-graph-core" or any(job_meta.get("authority", {}).values()), "model job authority differs")
    return metadata, job_meta


def _model(job: Mapping[str, Any], state_path: Path) -> BodyConditionedPhysicsGraphCore:
    cfg = job["model"]
    model = BodyConditionedPhysicsGraphCore(PhysicsGraphConfig(
        hidden_dimension=cfg["hidden_dimension"], message_layers=cfg["message_layers"],
        type_count=cfg["type_count"], epistemic_member_id=cfg["epistemic_member_id"],
    ))
    try:
        state = load_file(str(state_path), device="cpu")
        model.load_state_dict(state, strict=True)
    except Exception as exc:
        raise ContractValidationError("model state is unreadable or differs from the frozen architecture") from exc
    model.eval()
    return model


def execute_initialized_environment_inference(
    graph_package: Path, memory_path: Path, adapter_config_path: Path,
    checkpoint: Path, binding: Path, job: Path, inference_config_path: Path,
) -> dict[str, Any]:
    graph = inspect_graph_adapter_package(graph_package.resolve(), memory_path.resolve(), adapter_config_path.resolve())
    checkpoint_meta, job_meta = _validate_initialized_checkpoint(checkpoint.resolve(), binding.resolve(), job.resolve())
    policy = validate_inference_config(_json(inference_config_path.resolve()))
    stored = graph["tensors"]
    _reject(set(stored) != MODEL_INPUTS | {"analytic_next_body", "body_uncertainty", "body_estimated_mask", "goal_tolerance"}, "environment graph tensor fields differ")
    body_mask = stored["body_mask"]
    enforce_observation_policy(body_mask, stored["body_uncertainty"], stored["body_estimated_mask"], policy)
    inputs = {name: stored[name].unsqueeze(0).contiguous() for name in MODEL_INPUTS}
    analytic = stored["analytic_next_body"].unsqueeze(0).contiguous()
    model = _model(job_meta, checkpoint / "model.safetensors")
    with torch.inference_mode():
        outputs = {name: value.detach().cpu().contiguous() for name, value in model(inputs, analytic).items()}
    _reject(set(outputs) != MODEL_OUTPUTS, "reasoning-core output fields differ")
    _reject(any(torch.is_floating_point(value) and not bool(torch.isfinite(value).all()) for value in outputs.values()), "reasoning core produced a non-finite output")
    valid_quaternions = outputs["next_body"][..., 3:7][outputs["body_mask"]]
    _reject(valid_quaternions.numel() == 0 or not bool(torch.all(torch.abs(torch.linalg.vector_norm(valid_quaternions, dim=-1) - 1.0) <= 1e-4)), "reasoning-core quaternion output differs")
    return {
        "outputs": outputs,
        "graph": graph,
        "checkpoint": checkpoint_meta,
        "job": job_meta,
        "policy": policy,
        "model_parameter_count": sum(parameter.numel() for parameter in model.parameters()),
        "state_tensor_count": len(model.state_dict()),
    }


def analytic_reduction_audit(job: Path, checkpoint: Path, graph_tensors: Mapping[str, torch.Tensor]) -> bool:
    """Prove the architecture reduces exactly to its analytic proposal when its learned residual is zero."""
    job_meta = _json(job)
    model = _model(job_meta, checkpoint / "model.safetensors")
    model.zero_learned_transition()
    inputs = {name: graph_tensors[name].unsqueeze(0).contiguous() for name in MODEL_INPUTS}
    analytic = graph_tensors["analytic_next_body"].unsqueeze(0).contiguous()
    with torch.inference_mode():
        output = model(inputs, analytic)
    return bool(torch.equal(output["next_body"], analytic * inputs["body_mask"].unsqueeze(-1)) and torch.count_nonzero(output["bounded_residual"]) == 0)


def build_environment_inference_package(
    graph_package: Path, memory_path: Path, adapter_config_path: Path,
    checkpoint: Path, binding: Path, job: Path, inference_config_path: Path, output: Path,
) -> dict[str, Any]:
    value = execute_initialized_environment_inference(graph_package, memory_path, adapter_config_path, checkpoint, binding, job, inference_config_path)
    graph = value["graph"]; checkpoint_meta = value["checkpoint"]
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory)
        save_file(dict(sorted(value["outputs"].items())), str(temp / "predictions.safetensors"))
        scientific = {
            "schema": "worldmodel.body-conditioned-environment-inference.v1",
            "graph_canonical_tensor_sha256": graph["manifest"]["canonical_tensor_sha256"],
            "graph_package_manifest_sha256": _sha(graph_package / "artifact_manifest.json"),
            "memory_state_id": graph["metadata"]["lineage"]["memory_state_id"],
            "checkpoint_id": checkpoint_meta["checkpoint_id"],
            "checkpoint_model_sha256": _sha(checkpoint / "model.safetensors"),
            "model_job_sha256": _sha(job),
            "inference_config_sha256": _sha(inference_config_path),
            "model_parameter_count": value["model_parameter_count"],
            "state_tensor_count": value["state_tensor_count"],
            "output_shapes": {name: list(tensor.shape) for name, tensor in value["outputs"].items()},
            "predictions_sha256": _sha(temp / "predictions.safetensors"),
            "runtime": {"device": "cpu", "dtype": "float32", "inference_mode": True, "forward_calls": 1, "backward_calls": 0, "optimizer_steps": 0},
            "status": {"initialized_only": True, "model_inference_executed": True, "outputs_are_untrained_fixture_evidence": True, "raw_modalities_processed": [], **FALSE_AUTHORITY},
        }
        inference_id = hashlib.sha256(_canonical(scientific)).hexdigest()
        metadata = {**scientific, "inference_id": inference_id}
        (temp / "inference.json").write_bytes(_canonical(metadata))
        (temp / "status.json").write_bytes(_canonical(metadata["status"]))
        names = ("predictions.safetensors", "inference.json", "status.json")
        manifest = {"schema": "worldmodel.body-conditioned-environment-inference-manifest.v1", "inference_id": inference_id, "files": {name: _sha(temp / name) for name in names}}
        (temp / "artifact_manifest.json").write_bytes(_canonical(manifest))
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_environment_inference_package(output, graph_package, memory_path, adapter_config_path, checkpoint, binding, job, inference_config_path)


def inspect_environment_inference_package(
    package: Path, graph_package: Path, memory_path: Path, adapter_config_path: Path,
    checkpoint: Path, binding: Path, job: Path, inference_config_path: Path,
) -> dict[str, Any]:
    manifest = _json(package / "artifact_manifest.json"); metadata = _json(package / "inference.json"); status = _json(package / "status.json")
    names = {"predictions.safetensors", "inference.json", "status.json"}
    _reject(manifest.get("schema") != "worldmodel.body-conditioned-environment-inference-manifest.v1" or set(manifest.get("files", {})) != names or any(_sha(package / name) != manifest["files"][name] for name in names), "inference package receipt differs")
    scientific = {key: value for key, value in metadata.items() if key != "inference_id"}
    _reject(metadata.get("inference_id") != hashlib.sha256(_canonical(scientific)).hexdigest() or manifest.get("inference_id") != metadata.get("inference_id"), "inference identity differs")
    _reject(status != metadata.get("status") or status != {"initialized_only": True, "model_inference_executed": True, "outputs_are_untrained_fixture_evidence": True, "raw_modalities_processed": [], **FALSE_AUTHORITY}, "inference authority differs")
    current = execute_initialized_environment_inference(graph_package, memory_path, adapter_config_path, checkpoint, binding, job, inference_config_path)
    predictions = load_file(str(package / "predictions.safetensors"), device="cpu")
    _reject(set(predictions) != MODEL_OUTPUTS or any(not torch.equal(predictions[name], current["outputs"][name]) for name in MODEL_OUTPUTS), "inference predictions differ")
    _reject(metadata.get("predictions_sha256") != _sha(package / "predictions.safetensors") or metadata.get("checkpoint_model_sha256") != _sha(checkpoint / "model.safetensors") or metadata.get("graph_package_manifest_sha256") != _sha(graph_package / "artifact_manifest.json"), "inference lineage differs")
    return {"manifest": manifest, "metadata": metadata, "status": status, "predictions": predictions}


__all__ = ["MODEL_INPUTS", "analytic_reduction_audit", "build_environment_inference_package", "enforce_observation_policy", "execute_initialized_environment_inference", "inspect_environment_inference_package", "validate_inference_config"]

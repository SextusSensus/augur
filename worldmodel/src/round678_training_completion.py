"""Independent completion verification for the four Round 678 training runs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import torch

from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter


class Round678TrainingCompletionError(ValueError):
    """Raised when a run cannot enter the protected comparison."""


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_id(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _tensor_tree_hash(value: Any) -> str:
    digest = hashlib.sha256()

    def visit(node: Any, name: str) -> None:
        digest.update(name.encode())
        if isinstance(node, torch.Tensor):
            tensor = node.detach().cpu().contiguous()
            if not torch.isfinite(tensor).all():
                raise Round678TrainingCompletionError("checkpoint contains nonfinite tensor")
            digest.update(str(tensor.dtype).encode())
            digest.update(str(tuple(tensor.shape)).encode())
            digest.update(tensor.numpy().tobytes())
        elif isinstance(node, dict):
            for key in sorted(node, key=str):
                visit(node[key], f"{name}.{key}")
        elif isinstance(node, (str, int, float, bool, type(None), torch.Size)):
            digest.update(repr(node).encode())
        else:
            raise Round678TrainingCompletionError(f"unsupported checkpoint metadata type: {type(node).__name__}")

    visit(value, "root")
    return digest.hexdigest()


def _run_inventory(campaign: dict[str, Any]) -> dict[str, dict[str, Any]]:
    td = dict(campaign["tdmpc2"])
    policies = [dict(row) for row in campaign["task_policies"]["runs"]]
    return {row["run_id"]: row for row in [td, *policies]}


def verify_completed_campaign(
    root: Path,
    campaign_path: Path,
    seal_path: Path,
    preflight_path: Path,
    runner_path: Path,
    *,
    architecture_root: Path,
) -> dict[str, Any]:
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    seal = json.loads(seal_path.read_text(encoding="utf-8"))
    preflight = json.loads(preflight_path.read_text(encoding="utf-8"))
    runs = _run_inventory(campaign)
    if set(runs) != set(seal["run_ids"]) or len(runs) != 4:
        raise Round678TrainingCompletionError("campaign and seal run inventories differ")
    if sha256(campaign_path) != seal["campaign_sha256"] or sha256(runner_path) != seal["runner_sha256"]:
        raise Round678TrainingCompletionError("campaign or runner differs from executable seal")
    if not preflight.get("passed") or preflight.get("evidence_id") != seal["runner_preflight_evidence_id"]:
        raise Round678TrainingCompletionError("stable runner preflight differs")
    verified: list[dict[str, Any]] = []
    parameter_hashes: set[str] = set()
    for run_id in seal["run_ids"]:
        run = runs[run_id]
        run_dir = root / "build-round678-training" / "runs" / run_id
        result_path = run_dir / "terminal-result.json"
        checkpoint_path = run_dir / "terminal-checkpoint.pt"
        metrics_path = run_dir / "training-metrics.json"
        authorization_path = root / "build-round678-training" / "authorizations" / f"{run_id}.json"
        if not all(path.is_file() for path in (result_path, checkpoint_path, metrics_path, authorization_path)):
            raise Round678TrainingCompletionError(f"run package is incomplete: {run_id}")
        result = json.loads(result_path.read_text(encoding="utf-8"))
        authorization = json.loads(authorization_path.read_text(encoding="utf-8"))
        expected_result_keys = {
            "schema", "run_id", "status", "optimizer_steps", "terminal_metrics",
            "training_metrics_path", "training_metrics_sha256", "training_metrics_row_count",
            "all_metrics_finite", "checkpoint_path", "checkpoint_sha256",
            "terminal_checkpoint_bytes", "resources", "authorization_sha256",
            "retry_count", "calibration_or_protected_access", "hardware_dispatch_performed",
            "deployment_approved", "physical_execution_authorized", "result_id",
        }
        if set(result) != expected_result_keys or result["result_id"] != canonical_id({key: value for key, value in result.items() if key != "result_id"}):
            raise Round678TrainingCompletionError("terminal result schema or identity differs")
        expected_checkpoint_rel = f"build-round678-training/runs/{run_id}/terminal-checkpoint.pt"
        expected_metrics_rel = f"build-round678-training/runs/{run_id}/training-metrics.json"
        if result["schema"] != "worldmodel.round678.baseline-training-result.v1" or result["run_id"] != run_id or result["status"] != "completed_terminal_checkpoint":
            raise Round678TrainingCompletionError("run identity or terminal status differs")
        if result["optimizer_steps"] != run["optimizer_steps"] or result["all_metrics_finite"] is not True:
            raise Round678TrainingCompletionError("optimizer steps or finite-metric claim differs")
        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        expected_metric_keys = {"step", "model_loss", "policy_loss", "model_grad_norm", "policy_grad_norm"} if run_id == campaign["tdmpc2"]["run_id"] else {"step", "loss", "grad_norm"}
        if result["training_metrics_path"].replace("\\", "/") != expected_metrics_rel or result["training_metrics_sha256"] != sha256(metrics_path) or result["training_metrics_row_count"] != run["optimizer_steps"] or not isinstance(metrics, list) or len(metrics) != run["optimizer_steps"]:
            raise Round678TrainingCompletionError("training metric trace path, bytes, or length differs")
        if any(set(row) != expected_metric_keys or row["step"] != index + 1 or any(not isinstance(value, (int, float)) or isinstance(value, bool) or not np.isfinite(value) for value in row.values()) for index, row in enumerate(metrics)) or result["terminal_metrics"] != metrics[-1]:
            raise Round678TrainingCompletionError("training metric trace is nonfinite, discontinuous, or inconsistent")
        if result["checkpoint_path"].replace("\\", "/") != expected_checkpoint_rel or result["checkpoint_sha256"] != sha256(checkpoint_path) or result["terminal_checkpoint_bytes"] != checkpoint_path.stat().st_size:
            raise Round678TrainingCompletionError("terminal checkpoint bytes or path differ")
        if result["authorization_sha256"] != sha256(authorization_path):
            raise Round678TrainingCompletionError("training authorization bytes differ")
        expected_auth_keys = {"schema", "authorized", "one_use", "run_id", "maximum_optimizer_steps", "campaign_sha256", "runner_sha256", "preflight_evidence_id", "training_tensor_sha256"}
        if set(authorization) != expected_auth_keys or authorization["schema"] != "worldmodel.round678.baseline-run-authorization.v1" or authorization["authorized"] is not True or authorization["one_use"] is not True:
            raise Round678TrainingCompletionError("training authorization is malformed or false")
        if authorization["run_id"] != run_id or authorization["maximum_optimizer_steps"] != run["optimizer_steps"] or authorization["campaign_sha256"] != seal["campaign_sha256"] or authorization["runner_sha256"] != seal["runner_sha256"] or authorization["preflight_evidence_id"] != preflight["evidence_id"] or authorization["training_tensor_sha256"] != campaign["training_tensor_sha256"]:
            raise Round678TrainingCompletionError("training authorization bindings differ")
        resources = result["resources"]
        required_resources = set(campaign["resource_accounting_required"]) - {"terminal_checkpoint_bytes"}
        if set(resources) != required_resources or resources["optimizer_steps"] != run["optimizer_steps"]:
            raise Round678TrainingCompletionError("resource accounting differs")
        expected_examples = run["optimizer_steps"] * (run["batch_size"] * run["sequence_horizon"] if run_id == campaign["tdmpc2"]["run_id"] else campaign["task_policies"]["batch_size"])
        expected_parameters = run["parameter_count"] if run_id == campaign["tdmpc2"]["run_id"] else 156424
        numeric_nonnegative = ("optimizer_steps", "transition_examples_consumed", "accelerator_time_seconds", "wall_time_seconds", "peak_accelerator_memory_bytes", "trainable_parameter_count")
        if resources["transition_examples_consumed"] != expected_examples or resources["trainable_parameter_count"] != expected_parameters or any(not isinstance(resources[key], (int, float)) or isinstance(resources[key], bool) or not np.isfinite(resources[key]) or resources[key] < 0 for key in numeric_nonnegative) or not isinstance(resources["accelerator_model"], str) or not resources["accelerator_model"]:
            raise Round678TrainingCompletionError("resource values differ or are invalid")
        if result["retry_count"] != 0 or result["calibration_or_protected_access"] is not False or result["hardware_dispatch_performed"] is not False or result["deployment_approved"] is not False or result["physical_execution_authorized"] is not False:
            raise Round678TrainingCompletionError("run crossed a forbidden authority boundary")
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
        expected_state_keys = {"model_state_dict", "seed", "campaign_sha256", "training_tensor_sha256", "optimizer_steps"}
        if run_id != campaign["tdmpc2"]["run_id"]:
            expected_state_keys.add("task")
        if set(checkpoint) != expected_state_keys or checkpoint["seed"] != run["seed"] or checkpoint["optimizer_steps"] != run["optimizer_steps"] or checkpoint["campaign_sha256"] != seal["campaign_sha256"] or checkpoint["training_tensor_sha256"] != campaign["training_tensor_sha256"]:
            raise Round678TrainingCompletionError("checkpoint metadata differs")
        if run_id == campaign["tdmpc2"]["run_id"]:
            adapter = TDMPC2ArchitectureAdapter(architecture_root, seed=run["seed"])
            adapter.model.load_state_dict(checkpoint["model_state_dict"], strict=True)
        else:
            if checkpoint["task"] != run["task"]:
                raise Round678TrainingCompletionError("policy checkpoint task differs")
            adapter = TaskPolicyArchitectureAdapter(seed=run["seed"])
            adapter.policies[run["task"]].load_state_dict(checkpoint["model_state_dict"], strict=True)
        parameter_hash = _tensor_tree_hash(checkpoint["model_state_dict"])
        if parameter_hash in parameter_hashes:
            raise Round678TrainingCompletionError("terminal parameter artifacts are not unique")
        parameter_hashes.add(parameter_hash)
        verified.append({
            "run_id": run_id, "result_id": result["result_id"],
            "checkpoint_sha256": result["checkpoint_sha256"], "parameter_hash": parameter_hash,
            "training_metrics_sha256": result["training_metrics_sha256"],
            "optimizer_steps": result["optimizer_steps"], "transition_examples_consumed": resources["transition_examples_consumed"],
            "trainable_parameter_count": resources["trainable_parameter_count"],
            "accelerator_model": resources["accelerator_model"],
            "accelerator_time_seconds": resources["accelerator_time_seconds"],
            "wall_time_seconds": resources["wall_time_seconds"],
            "peak_accelerator_memory_bytes": resources["peak_accelerator_memory_bytes"],
            "terminal_checkpoint_bytes": result["terminal_checkpoint_bytes"],
        })
    completion = {
        "schema": "worldmodel.round678.completed-baseline-training-campaign.v1",
        "round": 678,
        "verification_passed": True,
        "verifier_module_sha256": sha256(Path(__file__)),
        "campaign_sha256": seal["campaign_sha256"],
        "runner_sha256": seal["runner_sha256"],
        "runner_preflight_evidence_id": preflight["evidence_id"],
        "run_count": 4,
        "runs": verified,
        "all_terminal_checkpoints_strictly_loaded": True,
        "all_authorizations_verified": True,
        "all_resources_accounted": True,
        "retry_count": 0,
        "calibration_or_protected_access": False,
        "hardware_dispatch_count": 0,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "claim_boundary": "Verified training completion only; no protected comparison, capability, hardware, safety, or deployment claim.",
    }
    completion["completion_id"] = canonical_id(completion)
    return completion


__all__ = ["Round678TrainingCompletionError", "canonical_id", "sha256", "verify_completed_campaign"]

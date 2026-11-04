"""Real validation-only checkpoint evaluation and frozen early-stop selection."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

import torch
from safetensors.torch import load as safe_load

from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .canonical_revision_trajectory_tensorizer import compile_tensors
from .contracts import ContractValidationError
from .platform_owned_bounded_optimizer_step import RUNTIME, compute_runtime_losses, parameter_digest
from .platform_owned_validation_selection import POLICY


def reject(condition: bool, message: str) -> None:
    if condition: raise ContractValidationError(message)


def validation_tensors(intake: Mapping[str, Any], dataset: Mapping[str, Any], architecture: Mapping[str, Any], tensorizer: Mapping[str, Any]) -> dict[str, Any]:
    groups = [group for group in intake["public_groups"] if group["lifecycle_role"] == "validation"]; reject(not groups, "scheduled validation partition is empty"); batch_id = hashlib.sha256(canonical({"intake_id": intake["intake_id"], "role": "validation", "groups": [group["causal_group_id"] for group in groups]})).hexdigest(); batch = {"revision_batch_id": batch_id, "dataset_id": intake["dataset_id"], "state_components": ["position", "orientation", "linear_velocity", "angular_velocity", "contact_state", "constraint_state"], "horizon_steps": [1, 4, 8], "action_width": 3, "step_seconds": dataset["step_seconds"], "causal_groups": groups, "actual_training_executed": False}; configured = copy.deepcopy(dict(tensorizer)); configured["lineage"]["revision_batch_id"] = batch_id; return compile_tensors(configured, architecture, batch)


def evaluate(model: BuiltinPhysicalRecurrentModel, tensors: Mapping[str, Any], objective: Mapping[str, Any]) -> float:
    before = parameter_digest(model); model.eval()
    with torch.no_grad(): _, diagnostics = compute_runtime_losses(model(tensors), tensors, objective); value = float(diagnostics["total"])
    reject(not torch.isfinite(torch.tensor(value)) or parameter_digest(model) != before, "scheduled validation evaluation differs"); return value


def select(candidates: list[dict[str, Any]], authorization_id: str, intake_id: str, classification: str, validation_ids: list[str]) -> dict[str, Any]:
    reject(not candidates or classification not in {"contract_probe", "external_candidate"}, "scheduled validation candidates differ"); best = None; stale = 0; trace = []
    for expected, row in enumerate(candidates):
        reject(row.get("checkpoint_sequence") != expected or row.get("optimizer_step") != expected or row.get("lifecycle_role") != "validation" or row.get("causal_group_ids") != validation_ids or row.get("metric") != POLICY["metric"] or row.get("checkpoint_frozen_for_evaluation") is not True, "scheduled validation candidate lineage differs"); value = float(row["value"]); reject(not torch.isfinite(torch.tensor(value)), "scheduled validation metric is nonfinite"); improved = best is None or value < float(best["value"]) - POLICY["minimum_delta"]
        if improved: best = dict(row); stale = 0
        else: stale += 1
        trace.append({"checkpoint_sequence": expected, "value": value, "improved": improved, "stale_evaluations": stale})
    record = {"schema": "worldmodel.platform-owned-scheduled-validation-selection.v1", "authorization_id": authorization_id, "intake_id": intake_id, "evidence_classification": classification, "policy": POLICY, "candidate_count": len(candidates), "candidates": candidates, "selected_checkpoint_id": best["checkpoint_id"], "selected_checkpoint_sequence": best["checkpoint_sequence"], "selected_parameter_digest": best["parameter_digest"], "selected_validation_value": float(best["value"]), "selection_role": "validation", "validation_causal_group_ids": validation_ids, "trace": trace, "early_stop_triggered": stale >= POLICY["patience_evaluations"], "stale_evaluations": stale, "train_metric_reads": 0, "calibration_metric_reads": 0, "test_metric_reads": 0, "blind_test_targets_opened": False, "checkpoint_mutations_during_selection": 0, "authentic_external_training_accepted": False, "external_evaluation_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; record["selection_id"] = hashlib.sha256(canonical(record)).hexdigest(); return record


def verify_selection(package: Path, selection: Mapping[str, Any], architecture: Mapping[str, Any], objective: Mapping[str, Any], tensors: Mapping[str, Any], seed: int) -> None:
    reject(selection.get("selection_id") != hashlib.sha256(canonical({key: value for key, value in selection.items() if key != "selection_id"})).hexdigest(), "scheduled validation selection identity differs"); candidates = selection["candidates"]; values = []
    torch.manual_seed(seed); initial = BuiltinPhysicalRecurrentModel(architecture, RUNTIME); values.append((parameter_digest(initial), evaluate(initial, tensors, objective)))
    for sequence in range(1, len(candidates)):
        model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME); model.load_state_dict(safe_load((package / "checkpoints" / f"{sequence:06d}" / "model.safetensors").read_bytes()), strict=True); values.append((parameter_digest(model), evaluate(model, tensors, objective)))
    reject(any(candidate["parameter_digest"] != digest or abs(float(candidate["value"]) - value) > 1e-15 for candidate, (digest, value) in zip(candidates, values)), "scheduled validation recomputation differs"); expected = select([dict(row) for row in candidates], selection["authorization_id"], selection["intake_id"], selection["evidence_classification"], selection["validation_causal_group_ids"]); reject(dict(selection) != expected, "scheduled validation selection differs")


def inspect_scheduled_validation_transaction(package: Path, job_path: Path, compiled: Mapping[str, Any], allow_downstream: bool = False) -> dict[str, Any]:
    from .platform_owned_multistep_training_loop import inspect_multistep_training_transaction, load, runtime_paths

    result = inspect_multistep_training_transaction(package, job_path, compiled, allow_downstream=True)
    journal, loop = result["journal"], result["loop"]
    completed = journal.get("completed_stages")
    reject(not isinstance(completed, list) or completed[:4] != ["authorize", "intake", "sample_and_train", "validate_and_select"] or (not allow_downstream and (len(completed) != 4 or journal.get("next_stage") != "calibrate" or journal.get("status") != "paused_after_scheduled_validation_gate5")), "scheduled validation lifecycle differs")
    events = journal.get("events", [])
    reject(len(events) < 4 or (not allow_downstream and len(events) != 4), "scheduled validation event count differs")
    fourth = events[3]
    reject(fourth.get("index") != 3 or fourth.get("stage") != "validate_and_select" or fourth.get("previous_event_hash") != events[2].get("event_hash") or fourth.get("input_identity") != loop.get("loop_id") or fourth.get("status") != "committed", "scheduled validation event differs")
    reject(fourth.get("event_hash") != hashlib.sha256(canonical({key: value for key, value in fourth.items() if key != "event_hash"})).hexdigest(), "scheduled validation event identity differs")
    selection = load(package / "validation/selection.json"); tensors = load(package / "validation/tensors.json"); architecture = load(package / "training/architecture.json"); objective = load(package / "training/objective.json")
    reject(fourth.get("output_identity") != selection.get("selection_id") or selection.get("authorization_id") != result["authorization"]["authorization_id"] or selection.get("intake_id") != result["intake"]["intake_id"], "scheduled validation receipt differs")
    validation_ids = [group["causal_group_id"] for group in result["intake"]["public_groups"] if group["lifecycle_role"] == "validation"]
    reject(selection.get("validation_causal_group_ids") != validation_ids or tensors.get("group_ids") != validation_ids, "scheduled validation role isolation differs")
    reject(selection.get("candidate_count") != len(loop["step_records"]) + 1 or loop.get("validation_evaluations") != selection.get("candidate_count") or loop.get("early_stop_triggered") != selection.get("early_stop_triggered"), "scheduled validation accounting differs")
    reject(any(selection.get(key) != expected for key, expected in {"train_metric_reads": 0, "calibration_metric_reads": 0, "test_metric_reads": 0, "blind_test_targets_opened": False, "checkpoint_mutations_during_selection": 0, "authentic_external_training_accepted": False, "external_evaluation_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}.items()), "scheduled validation authority differs")
    verify_selection(package, selection, architecture, objective, tensors, int(result["authorization"]["job_seed"]))
    try:
        selected_state = safe_load((package / "validation/selected-model.safetensors").read_bytes()); selected_model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME); selected_model.load_state_dict(selected_state, strict=True)
    except Exception as exc: raise ContractValidationError("scheduled validation selected model differs") from exc
    reject(parameter_digest(selected_model) != selection.get("selected_parameter_digest"), "scheduled validation selected payload differs")
    reject(journal.get("validation_evaluations") != selection.get("candidate_count") or journal.get("selected_checkpoint_id") != selection.get("selected_checkpoint_id") or journal.get("early_stop_triggered") != selection.get("early_stop_triggered"), "scheduled validation journal counters differ")
    return {**result, "selection": selection, "validation_tensors": tensors, "selected_model": selected_model}


__all__ = ["POLICY", "evaluate", "inspect_scheduled_validation_transaction", "select", "validation_tensors", "verify_selection"]

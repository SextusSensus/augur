"""Selected-weight calibration and single-use blind evaluation for an orchestrated job."""
from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping

import torch
from safetensors.torch import load as safe_load

from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .canonical_revision_trajectory_tensorizer import compile_tensors
from .contracts import ContractValidationError
from .platform_owned_bounded_optimizer_step import RUNTIME, parameter_digest

LIFECYCLE = ["selected_checkpoint_frozen", "calibration_frozen", "blind_predictions_committed", "test_targets_opened_once", "test_metrics_finalized"]


def reject(condition: bool, message: str) -> None:
    if condition: raise ContractValidationError(message)


def role_tensors(intake: Mapping[str, Any], dataset: Mapping[str, Any], architecture: Mapping[str, Any], tensorizer: Mapping[str, Any], role: str, expose_targets: bool) -> dict[str, Any]:
    groups = [copy.deepcopy(group) for group in intake["public_groups"] if group["lifecycle_role"] == role]; reject(not groups or role not in {"calibration", "test"}, "frozen evaluation role differs")
    if not expose_targets:
        reject(role != "test", "target hiding applies only to test")
        for group in groups:
            for branch in group["branches"]:
                reject("targets" in branch or "target_valid" in branch, "blind targets exposed before prediction commitment")
                branch["targets"] = [[0.0] * 6 for _ in (1, 4, 8)]; branch["target_valid"] = [False, False, False]; branch.pop("target_commitment", None)
    batch_id = hashlib.sha256(canonical({"intake_id": intake["intake_id"], "role": role, "targets_exposed": expose_targets, "groups": [group["causal_group_id"] for group in groups]})).hexdigest()
    batch = {"revision_batch_id": batch_id, "dataset_id": intake["dataset_id"], "state_components": ["position", "orientation", "linear_velocity", "angular_velocity", "contact_state", "constraint_state"], "horizon_steps": [1, 4, 8], "action_width": 3, "step_seconds": dataset["step_seconds"], "causal_groups": groups, "actual_training_executed": False}
    configured = copy.deepcopy(dict(tensorizer)); configured["lineage"]["revision_batch_id"] = batch_id
    return compile_tensors(configured, architecture, batch)


def outputs(model: BuiltinPhysicalRecurrentModel, tensors: Mapping[str, Any]) -> dict[str, torch.Tensor]:
    before = parameter_digest(model); model.eval()
    with torch.no_grad(): result = model(tensors)
    reject(parameter_digest(model) != before or any(not torch.isfinite(value).all() for value in result.values()), "frozen evaluation mutated model or produced nonfinite output")
    return result


def row_predictions(result: Mapping[str, torch.Tensor], tensors: Mapping[str, Any]) -> list[dict[str, Any]]:
    state = result["state_mean"]; events = torch.sigmoid(result["event_logits_mean"]); aleatoric = torch.sqrt(torch.mean(torch.exp(2.0 * result["aleatoric_log_scale_mean"]), dim=-1)); radius = aleatoric + result["epistemic_radius"]
    rows = []
    for group_index, group_id in enumerate(tensors["group_ids"]):
        for branch_index, branch_id in enumerate(tensors["branch_ids"][group_index]):
            body = {"causal_group_id": group_id, "branch_id": branch_id, "predicted_state": state[group_index, branch_index].tolist(), "predicted_event_probability": events[group_index, branch_index].tolist(), "raw_radius": radius[group_index, branch_index].tolist()}
            body["prediction_commitment"] = hashlib.sha256(canonical(body)).hexdigest(); rows.append(body)
    return rows


def compile_frozen_evaluation(selected_model_bytes: bytes, selection: Mapping[str, Any], intake: Mapping[str, Any], dataset: Mapping[str, Any], architecture: Mapping[str, Any], tensorizer: Mapping[str, Any]) -> dict[str, Any]:
    try: model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME); model.load_state_dict(safe_load(selected_model_bytes), strict=True)
    except Exception as exc: raise ContractValidationError("frozen evaluation selected model differs") from exc
    digest = parameter_digest(model); reject(digest != selection.get("selected_parameter_digest"), "frozen evaluation selected digest differs")
    calibration_tensors = role_tensors(intake, dataset, architecture, tensorizer, "calibration", True); calibration_output = outputs(model, calibration_tensors); calibration_predictions = row_predictions(calibration_output, calibration_tensors)
    calibration_errors = []
    for group_index in range(len(calibration_tensors["group_ids"])):
        for branch_index in range(2):
            for horizon_index in range(3):
                if calibration_tensors["target_mask"][group_index][branch_index][horizon_index]:
                    prediction = calibration_output["state_mean"][group_index, branch_index, horizon_index]; target = torch.tensor(calibration_tensors["target_state"][group_index][branch_index][horizon_index], dtype=torch.float64); error = float(torch.sqrt(torch.mean((prediction - target) ** 2))); radius = float(calibration_predictions[group_index * 2 + branch_index]["raw_radius"][horizon_index]); calibration_errors.append({"causal_group_id": calibration_tensors["group_ids"][group_index], "branch_id": calibration_tensors["branch_ids"][group_index][branch_index], "horizon": calibration_tensors["horizons"][horizon_index], "state_rmse": error, "raw_radius": radius, "ratio": error / radius})
    reject(not calibration_errors, "frozen calibration is empty"); factor = max(1.0, max(row["ratio"] for row in calibration_errors)); calibration = {"schema": "worldmodel.platform-owned-frozen-calibration.v1", "selection_id": selection["selection_id"], "selected_checkpoint_id": selection["selected_checkpoint_id"], "selected_parameter_digest": digest, "role": "calibration", "rows": calibration_errors, "calibration_factor": factor, "model_updates": 0, "checkpoint_mutations": 0}; calibration["calibration_id"] = hashlib.sha256(canonical(calibration)).hexdigest()
    blind_tensors = role_tensors(intake, dataset, architecture, tensorizer, "test", False); blind_rows = row_predictions(outputs(model, blind_tensors), blind_tensors); prediction_set = {"schema": "worldmodel.platform-owned-blind-prediction-set.v1", "selection_id": selection["selection_id"], "calibration_id": calibration["calibration_id"], "selected_checkpoint_id": selection["selected_checkpoint_id"], "selected_parameter_digest": digest, "role": "test", "targets_opened": False, "rows": blind_rows, "model_updates": 0}; prediction_set["prediction_set_id"] = hashlib.sha256(canonical(prediction_set)).hexdigest()
    full_test = {group["causal_group_id"]: group for group in dataset["causal_groups"] if group["lifecycle_role"] == "test"}; public_test = {group["causal_group_id"]: group for group in intake["public_groups"] if group["lifecycle_role"] == "test"}; openings = []
    for group_id, public_group in public_test.items():
        reject(group_id not in full_test, "blind test group opening differs"); full_branches = {branch["branch_id"]: branch for branch in full_test[group_id]["branches"]}
        for public_branch in public_group["branches"]:
            branch = full_branches.get(public_branch["branch_id"]); reject(branch is None, "blind test branch opening differs"); commitment = hashlib.sha256(canonical({"targets": branch["targets"], "target_valid": branch["target_valid"]})).hexdigest(); reject(commitment != public_branch.get("target_commitment"), "blind target commitment differs"); openings.append({"causal_group_id": group_id, "branch_id": branch["branch_id"], "targets": branch["targets"], "target_valid": branch["target_valid"], "target_commitment": commitment})
    opening = {"schema": "worldmodel.platform-owned-single-use-target-opening.v1", "prediction_set_id": prediction_set["prediction_set_id"], "test_open_count": 1, "role": "test", "rows": openings, "model_updates": 0, "checkpoint_mutations": 0}; opening["opening_id"] = hashlib.sha256(canonical(opening)).hexdigest()
    by_key = {(row["causal_group_id"], row["branch_id"]): row for row in blind_rows}; state_squared = []; event_squared = []; covered = []
    for opened in openings:
        prediction = by_key[(opened["causal_group_id"], opened["branch_id"])]
        for horizon_index, valid in enumerate(opened["target_valid"]):
            if not valid: continue
            target = opened["targets"][horizon_index]; state_error = math.sqrt(sum((prediction["predicted_state"][horizon_index][index] - target[index]) ** 2 for index in range(4)) / 4.0); state_squared.append(state_error ** 2); event_squared.extend((prediction["predicted_event_probability"][horizon_index][index] - target[4 + index]) ** 2 for index in range(2)); covered.append(state_error <= factor * prediction["raw_radius"][horizon_index])
    reject(not state_squared, "blind evaluation has no valid targets"); metrics = {"schema": "worldmodel.platform-owned-final-blind-metrics.v1", "selection_id": selection["selection_id"], "calibration_id": calibration["calibration_id"], "prediction_set_id": prediction_set["prediction_set_id"], "opening_id": opening["opening_id"], "test_state_rmse": math.sqrt(sum(state_squared) / len(state_squared)), "test_event_brier": sum(event_squared) / len(event_squared), "test_calibrated_coverage": sum(covered) / len(covered), "valid_horizon_count": len(state_squared), "test_feedback_to_model": False, "model_updates_after_selection": 0, "checkpoint_mutations": 0, "authentic_external_evaluation_accepted": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; metrics["metrics_id"] = hashlib.sha256(canonical(metrics)).hexdigest()
    identities = [selection["selection_id"], calibration["calibration_id"], prediction_set["prediction_set_id"], opening["opening_id"], metrics["metrics_id"]]; events = []; previous = selection["selection_id"]
    for index, (stage, identity) in enumerate(zip(LIFECYCLE, identities)):
        item = {"index": index, "stage": stage, "input_identity": previous, "output_identity": identity, "previous_event_hash": events[-1]["event_hash"] if events else selection["selection_id"], "status": "committed"}; item["event_hash"] = hashlib.sha256(canonical(item)).hexdigest(); events.append(item); previous = identity
    record = {"schema": "worldmodel.platform-owned-frozen-blind-evaluation.v1", "selection_id": selection["selection_id"], "selected_checkpoint_id": selection["selected_checkpoint_id"], "selected_parameter_digest": digest, "lifecycle": LIFECYCLE, "events": events, "calibration": calibration, "prediction_set": prediction_set, "opening": opening, "metrics": metrics, "calibration_metric_reads": len(calibration_errors), "test_prediction_count": len(blind_rows), "test_open_count": 1, "model_updates_after_selection": 0, "checkpoint_mutations": 0, "test_feedback_to_model": False, "authentic_external_evaluation_accepted": False, "external_evaluation_performed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; record["evaluation_id"] = hashlib.sha256(canonical(record)).hexdigest(); return record


def materialize_frozen_evaluation(package: Path, selection: Mapping[str, Any], intake: Mapping[str, Any], dataset: Mapping[str, Any], architecture: Mapping[str, Any], tensorizer: Mapping[str, Any]) -> dict[str, Any]:
    record = compile_frozen_evaluation((package / "validation/selected-model.safetensors").read_bytes(), selection, intake, dataset, architecture, tensorizer)
    directory = package / "evaluation"; directory.mkdir(); (directory / "frozen-blind-evaluation.json").write_bytes(canonical(record)); return record


def inspect_frozen_blind_evaluation_transaction(package: Path, job_path: Path, compiled: Mapping[str, Any], allow_downstream: bool = False) -> dict[str, Any]:
    from .platform_owned_multistep_training_loop import load, runtime_paths
    from .platform_owned_scheduled_validation import inspect_scheduled_validation_transaction
    from .platform_owned_transactional_orchestrator import tree_hashes

    result = inspect_scheduled_validation_transaction(package, job_path, compiled, allow_downstream=True); journal = result["journal"]; manifest = result["package"]
    reject(manifest.get("files") != tree_hashes(package), "frozen evaluation manifest differs")
    completed = journal.get("completed_stages"); reject(not isinstance(completed, list) or completed[:6] != ["authorize", "intake", "sample_and_train", "validate_and_select", "calibrate", "blind_test"] or (not allow_downstream and (len(completed) != 6 or journal.get("next_stage") != "export" or journal.get("status") != "paused_after_frozen_blind_evaluation_gate6")), "frozen evaluation transaction lifecycle differs")
    events = journal.get("events", []); reject(len(events) < 6 or (not allow_downstream and len(events) != 6), "frozen evaluation transaction event count differs")
    evaluation = load(package / "evaluation/frozen-blind-evaluation.json"); selection = result["selection"]
    expected_stages = ("calibrate", "blind_test"); expected_inputs = (selection["selection_id"], evaluation["calibration"]["calibration_id"]); expected_outputs = (evaluation["calibration"]["calibration_id"], evaluation["evaluation_id"])
    previous = events[3]["event_hash"]
    for offset, stage in enumerate(expected_stages, 4):
        item = events[offset]; local = offset - 4; reject(item.get("index") != offset or item.get("stage") != stage or item.get("input_identity") != expected_inputs[local] or item.get("output_identity") != expected_outputs[local] or item.get("previous_event_hash") != previous or item.get("status") != "committed", "frozen evaluation transaction event differs"); reject(item.get("event_hash") != hashlib.sha256(canonical({key: value for key, value in item.items() if key != "event_hash"})).hexdigest(), "frozen evaluation transaction event identity differs"); previous = item["event_hash"]
    bound = load(package / "authorization-request-bound.json"); dataset_path = Path(bound["dataset"]["path"]); reject(hashlib.sha256(dataset_path.read_bytes()).hexdigest() != bound["dataset"]["sha256"], "frozen evaluation dataset binding differs"); dataset = load(dataset_path); architecture = load(package / "training/architecture.json"); tensorizer = load(runtime_paths()[2]); expected = compile_frozen_evaluation((package / "validation/selected-model.safetensors").read_bytes(), selection, result["intake"], dataset, architecture, tensorizer)
    reject(evaluation != expected, "frozen evaluation recomputation differs")
    reject(journal.get("calibration_id") != evaluation["calibration"]["calibration_id"] or journal.get("evaluation_id") != evaluation["evaluation_id"] or journal.get("test_open_count") != 1 or journal.get("model_updates_after_selection") != 0, "frozen evaluation journal counters differ")
    return {**result, "evaluation": evaluation}


__all__ = ["LIFECYCLE", "compile_frozen_evaluation", "inspect_frozen_blind_evaluation_transaction", "materialize_frozen_evaluation", "outputs", "role_tensors", "row_predictions"]

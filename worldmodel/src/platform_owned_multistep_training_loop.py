"""Bounded, accumulated, projected-gradient loop for the single-command runner."""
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
from safetensors.torch import load as safe_load, save as safe_save

from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .canonical_revision_trajectory_tensorizer import compile_tensors
from .contracts import ContractValidationError
from .platform_owned_bounded_optimizer_step import RUNTIME, compute_runtime_losses, learning_rate, parameter_digest
from .platform_owned_role_split_streaming_sampler import advance, build_sampler
from .platform_owned_external_dataset_intake import inspect_intake
from .platform_owned_role_split_streaming_sampler import inspect_sampler
from .platform_owned_training_execution_authorization import inspect_authorization
from .platform_owned_training_engine import OPTIMIZER, PROJECTION, flatten_gradients, project_gradient
from .platform_owned_transactional_orchestrator import build_authorization_intake_transaction, event, load, sha, tree_hashes


class InjectedTrainingJobFailure(RuntimeError):
    """Test-only controlled interruption after a durable recovery boundary."""


def reject(condition: bool, message: str) -> None:
    if condition: raise ContractValidationError(message)


def runtime_paths() -> tuple[Path, Path, Path]:
    source = Path(__file__).resolve().parents[1]
    source_paths = (source / "packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json", source / "packages/round-639-failure-directed-revision-objective/revision_objective.json", source / "examples/round640_canonical_tensorizer/tensorizer.json")
    if all(path.is_file() for path in source_paths): return source_paths
    installed = Path(__file__).resolve().parents[2] / "round642/runtime"
    installed_paths = (installed / "builtin_architecture.json", installed / "revision_objective.json", installed / "tensorizer.json")
    reject(not all(path.is_file() for path in installed_paths), "training runtime configuration is unavailable")
    return installed_paths


def select_tensors(tensors: Mapping[str, Any], group_ids: list[str]) -> dict[str, Any]:
    indices = [list(tensors["group_ids"]).index(group_id) for group_id in group_ids]
    selected = copy.deepcopy(dict(tensors))
    for key in ("body_indices", "history_state", "history_event", "history_mask", "actions", "action_mask", "target_state", "target_event", "target_mask"):
        selected[key] = [copy.deepcopy(tensors[key][index]) for index in indices]
    selected["group_ids"] = list(group_ids); selected["branch_ids"] = [copy.deepcopy(tensors["branch_ids"][index]) for index in indices]; selected["causal_pairs"] = [[[index, 0], [index, 1]] for index in range(len(indices))]
    for value in selected["shapes"].values(): value[0] = len(indices)
    return selected


def perform_accumulated_step(model: BuiltinPhysicalRecurrentModel, optimizer: torch.optim.AdamW | None, architecture: Mapping[str, Any], tensors: Mapping[str, Any], objective: Mapping[str, Any], authorization: Mapping[str, Any], sampler_plan: Mapping[str, Any], sampler_state: Mapping[str, Any], step_index: int) -> tuple[dict[str, Any], torch.optim.AdamW, dict[str, Any]]:
    reject(authorization.get("status") != "authorized_for_bounded_external_execution" or not authorization.get("optimizer_execution_authorized"), "multistep loop lacks authorization")
    reject(step_index < 1 or step_index > int(authorization["maximum_optimizer_steps"]), "multistep index differs")
    parameters = list(model.parameters()); accumulation = int(sampler_plan["gradient_accumulation_steps"]); capacity = min(int(sampler_plan["microbatch_group_capacity"]), len(sampler_plan["partitions"]["train"])); reject(accumulation < 1 or capacity < 1, "multistep batch policy differs")
    primary_parts: list[torch.Tensor] = []; constraint_parts: list[list[torch.Tensor]] = []; losses: list[float] = []; all_draws: list[list[str]] = []; state = dict(sampler_state)
    model.train(); before = parameter_digest(model)
    for _ in range(accumulation):
        draws, state = advance(sampler_plan, state, capacity); batch = select_tensors(tensors, draws); outputs = model(batch); values, diagnostics = compute_runtime_losses(outputs, batch, objective); protected = [values[name] for name in PROJECTION["protected_terms"]]; constraint_parts.append([flatten_gradients(value, parameters, True).detach() for value in protected]); primary_parts.append(flatten_gradients(diagnostics["total"], parameters, False).detach()); losses.append(float(diagnostics["total"].detach())); all_draws.append(draws)
    primary = torch.stack(primary_parts).mean(dim=0); constraints = [torch.stack([part[index] for part in constraint_parts]).mean(dim=0) for index in range(len(PROJECTION["protected_terms"]))]
    reject(not torch.isfinite(primary).all() or any(not torch.isfinite(value).all() for value in constraints), "multistep gradient is nonfinite")
    projected = project_gradient(primary, constraints, PROJECTION["sweeps"], PROJECTION["epsilon"]); dots = [float(projected.dot(value)) for value in constraints]; tolerance = 1e-12 * max(1.0, float(projected.norm())) * max([1.0, *[float(value.norm()) for value in constraints]]); reject(min(dots) < -tolerance, "multistep projection differs")
    rate = learning_rate(step_index, int(authorization["maximum_optimizer_steps"])); optimizer = optimizer or torch.optim.AdamW(parameters, lr=rate, betas=tuple(OPTIMIZER["betas"]), eps=OPTIMIZER["epsilon"], weight_decay=OPTIMIZER["weight_decay"])
    for group in optimizer.param_groups: group["lr"] = rate
    optimizer.zero_grad(set_to_none=True); offset = 0
    for parameter in parameters:
        count = parameter.numel(); parameter.grad = projected[offset:offset + count].reshape_as(parameter).clone(); offset += count
    preclip = float(torch.nn.utils.clip_grad_norm_(parameters, float(OPTIMIZER["gradient_clip_norm"]))); reject(not math.isfinite(preclip), "multistep clipping differs"); optimizer.step(); after = parameter_digest(model); reject(before == after, "multistep optimizer did not mutate parameters")
    record = {"optimizer_step_index": step_index, "accumulation_batches": accumulation, "microbatch_group_capacity": capacity, "drawn_causal_groups_by_accumulation": all_draws, "sampler_state_before": sampler_state["state_id"], "sampler_state_after": state["state_id"], "sampler_draw_count_after": state["draw_count"], "parameter_digest_before": before, "parameter_digest_after": after, "learning_rate": rate, "mean_loss": sum(losses) / len(losses), "primary_gradient_l2": float(primary.norm()), "projected_gradient_l2": float(projected.norm()), "clip_reported_preclip_l2": preclip, "protected_projected_dots": dict(zip(PROJECTION["protected_terms"], dots)), "projection_tolerance": tolerance}
    record["step_id"] = hashlib.sha256(canonical(record)).hexdigest(); return record, optimizer, state


def build_multistep_training_transaction(compiled: Mapping[str, Any], job_path: Path, output: Path, write_periodic_checkpoints: bool = False, resume_checkpoint: Path | None = None, scheduled_validation: bool = False, postfreeze_evaluation: bool = False, signed_export: bool = False, fault_recovery_audit: bool = False, fault_after_checkpoint_sequence: int | None = None, fault_before_commit: bool = False) -> dict[str, Any]:
    reject(scheduled_validation and not write_periodic_checkpoints, "scheduled validation requires periodic checkpoints")
    reject(postfreeze_evaluation and not scheduled_validation, "postfreeze evaluation requires scheduled validation")
    reject(signed_export and not postfreeze_evaluation, "signed export requires postfreeze evaluation")
    reject(fault_recovery_audit and not signed_export, "fault recovery audit requires signed export")
    reject(fault_after_checkpoint_sequence is not None and (not write_periodic_checkpoints or fault_after_checkpoint_sequence < 1), "fault checkpoint injection differs")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".training-") as directory:
        workspace = Path(directory); base = workspace / "base"; base_result = build_authorization_intake_transaction(compiled, job_path, base); final = workspace / "final"; shutil.copytree(base, final); (final / "artifact_manifest.json").unlink()
        authorization, intake = base_result["authorization"], base_result["intake"]; sampler = build_sampler(final / "intake/dataset_intake.json", final / "authorization/authorization.json", final / "sampler")
        architecture_path, objective_path, tensorizer_path = runtime_paths(); architecture, objective, tensorizer = load(architecture_path), load(objective_path), load(tensorizer_path); train_groups = [group for group in intake["public_groups"] if group["lifecycle_role"] == "train"]
        bound_request = load(final / "authorization-request-bound.json"); dataset = load(Path(bound_request["dataset"]["path"])); batch_id = hashlib.sha256(canonical({"intake_id": intake["intake_id"], "groups": [group["causal_group_id"] for group in train_groups]})).hexdigest(); batch = {"revision_batch_id": batch_id, "dataset_id": intake["dataset_id"], "state_components": ["position", "orientation", "linear_velocity", "angular_velocity", "contact_state", "constraint_state"], "horizon_steps": [1, 4, 8], "action_width": 3, "step_seconds": dataset["step_seconds"], "causal_groups": train_groups, "actual_training_executed": False}; tensorizer = copy.deepcopy(tensorizer); tensorizer["lineage"]["revision_batch_id"] = batch_id; tensors = compile_tensors(tensorizer, architecture, batch)
        runtime = final / "training"; runtime.mkdir(); (runtime / "architecture.json").write_bytes(canonical(architecture)); (runtime / "objective.json").write_bytes(canonical(objective)); (runtime / "tensors.json").write_bytes(canonical(tensors)); torch.use_deterministic_algorithms(True); classification = compiled["job"]["evidence_classification"]; context = {"authorization_id": authorization["authorization_id"], "intake_id": intake["intake_id"], "sampler_plan_id": sampler["plan"]["sampler_plan_id"], "evidence_classification": classification}; recovery = output.parent / (output.name + ".recovery"); recovery.mkdir(exist_ok=True)
        if resume_checkpoint is None:
            torch.manual_seed(int(authorization["job_seed"])); model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME); optimizer = None; state = sampler["state"]; steps = []; checkpoint_ids = []; parent_checkpoint_id = None
        else:
            from .platform_owned_job_checkpoint_resume import restore_checkpoint
            checkpoint_path = resume_checkpoint.resolve(); reject(checkpoint_path.parent != recovery.resolve(), "resume checkpoint is outside job recovery directory"); sequence = int(checkpoint_path.name); resume_state = load(recovery / f"resume-{sequence:06d}.json"); reject(resume_state.get("resume_id") != hashlib.sha256(canonical({key: value for key, value in resume_state.items() if key != "resume_id"})).hexdigest() or resume_state.get("preflight_id") != compiled["preflight"]["preflight_id"] or resume_state.get("checkpoint_id") != load(checkpoint_path / "checkpoint.json").get("checkpoint_id"), "resume state differs"); restored = restore_checkpoint(checkpoint_path, architecture, context, sequence); model, optimizer, state = restored["model"], restored["optimizer"], restored["sampler_state"]; steps = resume_state["step_records"]; checkpoint_ids = resume_state["checkpoint_ids"]; parent_checkpoint_id = restored["metadata"]["checkpoint_id"]
            for prior in range(1, sequence + 1): shutil.copytree(recovery / f"{prior:06d}", final / "checkpoints" / f"{prior:06d}")
        validation = None; validation_rows: list[dict[str, Any]] = []
        if scheduled_validation:
            from .platform_owned_job_checkpoint_resume import INITIAL_PARENT
            from .platform_owned_scheduled_validation import evaluate, select, validation_tensors
            validation = validation_tensors(intake, dataset, architecture, load(tensorizer_path)); validation_ids = list(validation["group_ids"]); validation_dir = final / "validation"; validation_dir.mkdir(); (validation_dir / "tensors.json").write_bytes(canonical(validation))
            torch.manual_seed(int(authorization["job_seed"])); initial_model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME)
            validation_rows.append({"checkpoint_id": INITIAL_PARENT, "checkpoint_sequence": 0, "optimizer_step": 0, "parameter_digest": parameter_digest(initial_model), "lifecycle_role": "validation", "causal_group_ids": validation_ids, "metric": "seven_term_total_loss", "value": evaluate(initial_model, validation, objective), "finite": True, "checkpoint_frozen_for_evaluation": True})
            for prior in range(1, len(steps) + 1):
                prior_model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME); prior_model.load_state_dict(safe_load((final / "checkpoints" / f"{prior:06d}" / "model.safetensors").read_bytes()), strict=True)
                validation_rows.append({"checkpoint_id": checkpoint_ids[prior - 1], "checkpoint_sequence": prior, "optimizer_step": prior, "parameter_digest": parameter_digest(prior_model), "lifecycle_role": "validation", "causal_group_ids": validation_ids, "metric": "seven_term_total_loss", "value": evaluate(prior_model, validation, objective), "finite": True, "checkpoint_frozen_for_evaluation": True})
        for index in range(len(steps) + 1, int(authorization["maximum_optimizer_steps"]) + 1):
            record, optimizer, state = perform_accumulated_step(model, optimizer, architecture, tensors, objective, authorization, sampler["plan"], state, index); steps.append(record)
            if write_periodic_checkpoints:
                from .platform_owned_job_checkpoint_resume import INITIAL_PARENT, write_checkpoint
                checkpoint = write_checkpoint(model, optimizer, state, context, record, final / "checkpoints" / f"{index:06d}", parent_checkpoint_id or INITIAL_PARENT); parent_checkpoint_id = checkpoint["metadata"]["checkpoint_id"]; checkpoint_ids.append(parent_checkpoint_id); recovery_checkpoint = recovery / f"{index:06d}"; write_checkpoint(model, optimizer, state, context, record, recovery_checkpoint, checkpoint["metadata"]["parent_checkpoint_id"]); resume_state = {"schema": "worldmodel.platform-owned-job-resume-state.v1", "preflight_id": compiled["preflight"]["preflight_id"], "checkpoint_id": parent_checkpoint_id, "checkpoint_sequence": index, "step_records": steps, "checkpoint_ids": checkpoint_ids, "authentic_external_training_accepted": False}; resume_state["resume_id"] = hashlib.sha256(canonical(resume_state)).hexdigest(); temporary_resume = recovery / f"resume-{index:06d}.json.tmp"; temporary_resume.write_bytes(canonical(resume_state)); temporary_resume.replace(recovery / f"resume-{index:06d}.json")
                if fault_after_checkpoint_sequence == index: raise InjectedTrainingJobFailure(f"injected failure after durable checkpoint {index}")
            if scheduled_validation:
                row = {"checkpoint_id": checkpoint_ids[-1], "checkpoint_sequence": index, "optimizer_step": index, "parameter_digest": parameter_digest(model), "lifecycle_role": "validation", "causal_group_ids": validation_ids, "metric": "seven_term_total_loss", "value": evaluate(model, validation, objective), "finite": True, "checkpoint_frozen_for_evaluation": True}; validation_rows.append(row)
                if select(validation_rows, authorization["authorization_id"], intake["intake_id"], classification, validation_ids)["early_stop_triggered"]: break
        selection = select(validation_rows, authorization["authorization_id"], intake["intake_id"], classification, validation_ids) if scheduled_validation else None
        loop = {"schema": "worldmodel.platform-owned-bounded-multistep-training-loop.v1", **context, "optimizer_steps_target": authorization["maximum_optimizer_steps"], "optimizer_steps_completed": len(steps), "gradient_accumulation_steps": authorization["gradient_accumulation_steps"], "total_microbatches": sum(item["accumulation_batches"] for item in steps), "step_records": steps, "final_sampler_state": state, "initial_parameter_digest": steps[0]["parameter_digest_before"], "final_parameter_digest": steps[-1]["parameter_digest_after"], "validation_evaluations": len(validation_rows), "early_stop_triggered": selection["early_stop_triggered"] if selection else False, "contract_probe_optimizer_steps": len(steps) if classification == "contract_probe" else 0, "external_candidate_optimizer_steps": len(steps) if classification == "external_candidate" else 0, "authentic_external_optimizer_steps": 0, "authentic_external_training_accepted": False, "checkpoint_writes": len(checkpoint_ids), "checkpoint_ids": checkpoint_ids, "recovery_directory": recovery.name if write_periodic_checkpoints else None, "resumed_from_checkpoint_id": load(resume_checkpoint / "checkpoint.json")["checkpoint_id"] if resume_checkpoint is not None else None, "contract_probe_checkpoint_writes": len(checkpoint_ids) if classification == "contract_probe" else 0, "external_candidate_checkpoint_writes": len(checkpoint_ids) if classification == "external_candidate" else 0, "authentic_external_checkpoint_writes": 0, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; loop["loop_id"] = hashlib.sha256(canonical(loop)).hexdigest(); (runtime / "loop.json").write_bytes(canonical(loop)); (runtime / "model.safetensors").write_bytes(safe_save({name: value.detach().cpu().contiguous() for name, value in model.state_dict().items()})); (runtime / "sampler-state.json").write_bytes(canonical(state))
        if selection:
            (final / "validation" / "selection.json").write_bytes(canonical(selection)); selected_sequence = int(selection["selected_checkpoint_sequence"])
            if selected_sequence == 0: selected_bytes = safe_save({name: value.detach().cpu().contiguous() for name, value in initial_model.state_dict().items()})
            else: selected_bytes = (final / "checkpoints" / f"{selected_sequence:06d}" / "model.safetensors").read_bytes()
            (final / "validation" / "selected-model.safetensors").write_bytes(selected_bytes)
        evaluation = None
        if postfreeze_evaluation:
            from .platform_owned_frozen_blind_evaluation import materialize_frozen_evaluation
            evaluation = materialize_frozen_evaluation(final, selection, intake, dataset, architecture, load(tensorizer_path))
        export_record = terminal_status = None
        if signed_export:
            from .platform_owned_orchestrated_signed_export import materialize_export
            export_result = {"preflight": compiled["preflight"], "authorization": authorization, "intake": intake, "sampler": sampler, "loop": loop, "selection": selection, "evaluation": evaluation}
            export_record, terminal_status = materialize_export(final, export_result)
        journal = load(final / "journal.json"); third = event(2, "sample_and_train", intake["intake_id"], loop["loop_id"], journal["events"][-1]["event_hash"]); journal["events"].append(third); journal["completed_stages"].append("sample_and_train"); journal.update({"next_stage": "validate_and_select", "status": "paused_after_checkpoint_resume_gate4" if write_periodic_checkpoints else "paused_after_training_gate3", "optimizer_steps": len(steps), "checkpoint_writes": len(checkpoint_ids), "actual_training_executed": True})
        if selection:
            fourth = event(3, "validate_and_select", loop["loop_id"], selection["selection_id"], journal["events"][-1]["event_hash"]); journal["events"].append(fourth); journal["completed_stages"].append("validate_and_select"); journal.update({"next_stage": "calibrate", "status": "paused_after_scheduled_validation_gate5", "validation_evaluations": len(validation_rows), "selected_checkpoint_id": selection["selected_checkpoint_id"], "early_stop_triggered": selection["early_stop_triggered"]})
        if evaluation:
            fifth = event(4, "calibrate", selection["selection_id"], evaluation["calibration"]["calibration_id"], journal["events"][-1]["event_hash"]); sixth = event(5, "blind_test", evaluation["calibration"]["calibration_id"], evaluation["evaluation_id"], fifth["event_hash"]); journal["events"].extend((fifth, sixth)); journal["completed_stages"].extend(("calibrate", "blind_test")); journal.update({"next_stage": "export", "status": "paused_after_frozen_blind_evaluation_gate6", "calibration_id": evaluation["calibration"]["calibration_id"], "evaluation_id": evaluation["evaluation_id"], "test_open_count": 1, "model_updates_after_selection": 0})
        if export_record:
            seventh = event(6, "export", evaluation["evaluation_id"], export_record["export_id"], journal["events"][-1]["event_hash"]); eighth = event(7, "finalize", export_record["export_id"], terminal_status["terminal_status_id"], seventh["event_hash"]); journal["events"].extend((seventh, eighth)); journal["completed_stages"].extend(("export", "finalize")); journal.update({"next_stage": None, "status": "completed_contract_probe_not_deployable", "export_id": export_record["export_id"], "terminal_status_id": terminal_status["terminal_status_id"], "deployment_approved": False, "physical_execution_authorized": False})
        journal["journal_id"] = hashlib.sha256(canonical({key: value for key, value in journal.items() if key != "journal_id"})).hexdigest(); (final / "journal.json").write_bytes(canonical(journal)); manifest = {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(final)}; (final / "artifact_manifest.json").write_bytes(canonical(manifest))
        if fault_recovery_audit:
            from .platform_owned_fault_recovery_audit import materialize_audit
            (final / "artifact_manifest.json").unlink(); audit_result = {"preflight": compiled["preflight"], "authorization": authorization, "intake": intake, "sampler": sampler, "loop": loop, "selection": selection, "evaluation": evaluation, "checkpoints": [{"metadata": load(final / "checkpoints" / f"{index:06d}" / "checkpoint.json")} for index in range(1, len(checkpoint_ids) + 1)]}; materialize_audit(final, journal, audit_result); manifest = {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal["journal_id"], "files": tree_hashes(final)}; (final / "artifact_manifest.json").write_bytes(canonical(manifest))
        if fault_before_commit: raise InjectedTrainingJobFailure("injected failure before output commit")
        if output.exists():
            reject(not output.is_dir(), "multistep output target differs")
            if tree_hashes(output) != tree_hashes(final):
                backup = Path(tempfile.mkdtemp(dir=output.parent, prefix=output.name + ".previous-")); backup.rmdir(); output.replace(backup)
                try: final.replace(output)
                except Exception:
                    if not output.exists(): backup.replace(output)
                    raise
                else: shutil.rmtree(backup)
        else: final.replace(output)
    if fault_recovery_audit:
        from .platform_owned_fault_recovery_audit import inspect_fault_recovery_transaction
        return inspect_fault_recovery_transaction(output, job_path, compiled)
    if signed_export:
        from .platform_owned_orchestrated_signed_export import inspect_signed_export_transaction
        return inspect_signed_export_transaction(output, job_path, compiled)
    if postfreeze_evaluation:
        from .platform_owned_frozen_blind_evaluation import inspect_frozen_blind_evaluation_transaction
        return inspect_frozen_blind_evaluation_transaction(output, job_path, compiled)
    if scheduled_validation:
        from .platform_owned_scheduled_validation import inspect_scheduled_validation_transaction
        return inspect_scheduled_validation_transaction(output, job_path, compiled)
    return inspect_multistep_training_transaction(output, job_path, compiled)


def inspect_multistep_training_transaction(package: Path, job_path: Path, compiled: Mapping[str, Any], allow_downstream: bool = False) -> dict[str, Any]:
    manifest, journal, loop = load(package / "artifact_manifest.json"), load(package / "journal.json"), load(package / "training/loop.json"); reject(manifest != {"schema": "worldmodel.platform-owned-training-transaction-package.v1", "journal_id": journal.get("journal_id"), "files": tree_hashes(package)}, "multistep manifest differs"); reject(journal.get("journal_id") != hashlib.sha256(canonical({key: value for key, value in journal.items() if key != "journal_id"})).hexdigest(), "multistep journal identity differs"); checkpointing = int(loop.get("checkpoint_writes", 0)) > 0; expected_status = "paused_after_checkpoint_resume_gate4" if checkpointing else "paused_after_training_gate3"; completed = journal.get("completed_stages"); reject(not isinstance(completed, list) or completed[:3] != ["authorize", "intake", "sample_and_train"] or (not allow_downstream and (len(completed) != 3 or journal.get("next_stage") != "validate_and_select" or journal.get("status") != expected_status)), "multistep lifecycle differs")
    events = journal.get("events"); reject(not isinstance(events, list) or len(events) < 3 or (not allow_downstream and len(events) != 3), "multistep event count differs"); previous = compiled["preflight"]["preflight_id"]
    for index, stage in enumerate(("authorize", "intake", "sample_and_train")):
        entry = events[index]; reject(entry.get("index") != index or entry.get("stage") != stage or entry.get("previous_event_hash") != previous or entry.get("status") != "committed", "multistep event order differs"); reject(entry.get("event_hash") != hashlib.sha256(canonical({key: value for key, value in entry.items() if key != "event_hash"})).hexdigest(), "multistep event identity differs"); previous = entry["event_hash"]
    request_path = package / "authorization-request-bound.json"; request = load(request_path); dataset_path = Path(request["dataset"]["path"]); authorization = inspect_authorization(package / "authorization", request_path)["authorization"]; intake = inspect_intake(package / "intake", dataset_path, package / "authorization", request_path)["intake"]; sampler = inspect_sampler(package / "sampler", package / "intake/dataset_intake.json", package / "authorization/authorization.json")
    reject(events[0].get("input_identity") != compiled["preflight"]["preflight_id"] or events[0].get("output_identity") != authorization["authorization_id"] or events[1].get("input_identity") != authorization["authorization_id"] or events[1].get("output_identity") != intake["intake_id"] or events[2].get("input_identity") != intake["intake_id"] or events[2].get("output_identity") != loop.get("loop_id"), "multistep receipt differs"); reject(loop.get("loop_id") != hashlib.sha256(canonical({key: value for key, value in loop.items() if key != "loop_id"})).hexdigest(), "multistep loop identity differs")
    steps = loop.get("step_records"); target_steps = compiled["authorization"]["maximum_optimizer_steps"]; early_stopped = allow_downstream and loop.get("early_stop_triggered") is True; reject(not isinstance(steps, list) or not steps or len(steps) > target_steps or (len(steps) != target_steps and not early_stopped), "multistep count differs"); expected_before = loop.get("initial_parameter_digest")
    for index, step in enumerate(steps, 1):
        reject(step.get("optimizer_step_index") != index or step.get("parameter_digest_before") != expected_before or step.get("step_id") != hashlib.sha256(canonical({key: value for key, value in step.items() if key != "step_id"})).hexdigest(), "multistep record differs"); reject(step.get("learning_rate") != learning_rate(index, target_steps) or min(step.get("protected_projected_dots", {}).values()) < -float(step.get("projection_tolerance", 0)), "multistep scheduler or projection differs"); expected_before = step["parameter_digest_after"]
    plan = sampler["plan"]; expected_draws = loop["total_microbatches"] * min(compiled["authorization"]["microbatch_size"], len(plan["partitions"]["train"])); reject(loop.get("final_sampler_state", {}).get("draw_count") != expected_draws or load(package / "training/sampler-state.json") != loop["final_sampler_state"], "multistep sampler count differs"); reject(loop.get("evidence_classification") != compiled["job"]["evidence_classification"] or loop.get("contract_probe_optimizer_steps") != (len(steps) if loop["evidence_classification"] == "contract_probe" else 0) or loop.get("external_candidate_optimizer_steps") != (len(steps) if loop["evidence_classification"] == "external_candidate" else 0) or loop.get("authentic_external_optimizer_steps") != 0 or loop.get("authentic_external_training_accepted") is not False, "multistep evidence claim differs")
    architecture = load(runtime_paths()[0]); model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME)
    try: model.load_state_dict(safe_load((package / "training/model.safetensors").read_bytes()), strict=True)
    except Exception as exc: raise ContractValidationError("multistep model payload differs") from exc
    reject(parameter_digest(model) != loop.get("final_parameter_digest") or expected_before != loop.get("final_parameter_digest"), "multistep final model differs"); reject(journal.get("optimizer_steps") != len(steps) or journal.get("checkpoint_writes") != loop.get("checkpoint_writes") or journal.get("actual_training_executed") is not True, "multistep journal counters differ")
    checkpoints = []
    if checkpointing:
        from .platform_owned_job_checkpoint_resume import INITIAL_PARENT, inspect_checkpoint
        context = {key: loop[key] for key in ("authorization_id", "intake_id", "sampler_plan_id", "evidence_classification")}; parent = INITIAL_PARENT
        for index, checkpoint_id in enumerate(loop.get("checkpoint_ids", []), 1):
            checkpoint = inspect_checkpoint(package / "checkpoints" / f"{index:06d}", context, architecture, index); reject(checkpoint["metadata"]["checkpoint_id"] != checkpoint_id or checkpoint["metadata"]["parent_checkpoint_id"] != parent, "multistep checkpoint chain differs"); parent = checkpoint_id; checkpoints.append(checkpoint)
        reject(len(checkpoints) != len(steps) or loop.get("authentic_external_checkpoint_writes") != 0 or checkpoints[-1]["metadata"]["parameter_digest"] != loop["final_parameter_digest"], "multistep checkpoint accounting differs")
    else: reject(loop.get("checkpoint_ids") != [] or loop.get("checkpoint_writes") != 0, "multistep unexpected checkpoint differs")
    return {"package": manifest, "journal": journal, "loop": loop, "authorization": authorization, "intake": intake, "sampler": sampler, "checkpoints": checkpoints, "preflight": compiled["preflight"]}


__all__ = ["InjectedTrainingJobFailure", "build_multistep_training_transaction", "inspect_multistep_training_transaction", "perform_accumulated_step", "runtime_paths", "select_tensors"]

"""Round 673 authorized training execution using the functional rollout composer."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import torch

from .round672_development_training_execution import (
    CHECKPOINT_INTERVAL,
    GRADIENT_CLIP,
    INITIAL_LR,
    WEIGHT_DECAY,
    Round672TrainingExecutionError,
    learning_rate,
    parameter_digest,
    restore_checkpoint,
    write_checkpoint,
)
from .round672_development_training_runner import (
    deterministic_batch,
    initialized_model,
    schedule_entry,
)
from .round673_functional_rollout import load_tasks, rollout_loss
from .variable_scene_reasoning_contract import canonical


class Round673TrainingExecutionError(Round672TrainingExecutionError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _validate_authorization(root: Path, authorization_path: Path, run_id: str, run_spec: dict[str, Any]) -> dict[str, Any]:
    authorization = json.loads(authorization_path.read_text())
    if authorization.get("schema") != "worldmodel.round673.development-training-authorization.v1" or authorization.get("status") != "authorized-one-use-before-step-one":
        raise Round673TrainingExecutionError("Round 673 training authorization differs")
    required = ("functional_rollout", "execution_source", "execution_preflight_evidence", "gate5_policy")
    if any(_sha(root / authorization[key]["path"]) != authorization[key]["sha256"] for key in required):
        raise Round673TrainingExecutionError("authorized Round 673 source custody differs")
    if run_id not in authorization["runs"] or authorization["runs"][run_id] != run_spec:
        raise Round673TrainingExecutionError("authorized Round 673 run differs")
    if sum(item["steps"] for item in authorization["runs"].values()) != authorization.get("maximum_total_steps") or authorization.get("maximum_total_steps") != 38000:
        raise Round673TrainingExecutionError("Round 673 campaign budget differs")
    if authorization.get("external_seed_committed") or authorization.get("targets_opened") or authorization.get("round672_state_import_allowed"):
        raise Round673TrainingExecutionError("Round 673 campaign boundary differs")
    return authorization


def execute_run(root: Path, authorization_path: Path, run_id: str, output: Path, stop_after_step: int | None = None, resume: Path | None = None) -> dict[str, Any]:
    authorization_raw = json.loads(authorization_path.read_text())
    run_spec = authorization_raw.get("runs", {}).get(run_id)
    if not isinstance(run_spec, dict):
        raise Round673TrainingExecutionError("unknown Round 673 run")
    authorization = _validate_authorization(root, authorization_path, run_id, run_spec)
    expected_output = (root / run_spec["output"]).resolve()
    if output.resolve() != expected_output:
        raise Round673TrainingExecutionError("Round 673 output path differs")
    maximum_steps = int(run_spec["steps"])
    if stop_after_step is not None and (stop_after_step <= 0 or stop_after_step > maximum_steps or stop_after_step % CHECKPOINT_INTERVAL != 0):
        raise Round673TrainingExecutionError("planned stop must be a checkpoint boundary")
    final_step = stop_after_step or maximum_steps
    if output.exists() and resume is None:
        raise Round673TrainingExecutionError("Round 673 run output already exists")
    output.mkdir(parents=True, exist_ok=True)
    started_path = output / "authorization-consumed.json"
    registry = root / authorization["central_one_use_registry"]
    registry.mkdir(parents=True, exist_ok=True)
    registry_receipt = registry / f"{run_id}.json"
    if resume is None:
        if started_path.exists() or registry_receipt.exists():
            raise Round673TrainingExecutionError("Round 673 authorization already consumed")
        consumed = {"schema":"worldmodel.round673.training-authorization-consumption.v1","authorization_sha256":_sha(authorization_path),"run_id":run_id,"step_before_consumption":0,"retry_count":0,"round672_state_imported":False}
        consumed["consumption_id"] = hashlib.sha256(canonical(consumed)).hexdigest()
        try:
            with registry_receipt.open("xb") as stream:
                stream.write(canonical(consumed))
        except FileExistsError as exc:
            raise Round673TrainingExecutionError("Round 673 authorization already consumed") from exc
        started_path.write_bytes(canonical(consumed))
        model = initialized_model(int(run_spec["seed"]), "cuda:0")
        optimizer = torch.optim.AdamW(model.parameters(), lr=INITIAL_LR, weight_decay=WEIGHT_DECAY)
        start_step = 1
        parent = "0" * 64
    else:
        if resume.parent.resolve() != (output / "checkpoints").resolve() or not started_path.exists() or not registry_receipt.exists() or registry_receipt.read_bytes() != started_path.read_bytes():
            raise Round673TrainingExecutionError("Round 673 resume boundary differs")
        expected = {"authorization_sha256":_sha(authorization_path),"run_id":run_id,"seed":run_spec["seed"],"variant":run_spec["variant"]}
        model, optimizer, checkpoint = restore_checkpoint(resume, int(run_spec["seed"]), "cuda:0", expected)
        if checkpoint["optimizer_step"] % CHECKPOINT_INTERVAL != 0 or checkpoint["planned_boundary"] is not True:
            raise Round673TrainingExecutionError("resume is not a planned atomic boundary")
        start_step = checkpoint["optimizer_step"] + 1
        parent = checkpoint["checkpoint_id"]
    tasks = load_tasks(root, root / authorization["semantics_policy"])
    model.train()
    metrics_path = output / "metrics.jsonl"
    for step in range(start_step, final_step + 1):
        entry = schedule_entry(step - 1)
        source_index = int(run_spec.get("source_index", entry["source_index"]))
        if source_index not in (0, 1, 2):
            raise Round673TrainingExecutionError("Round 673 source index differs")
        task = tasks[source_index]
        horizon = 1 if run_spec["variant"] == "one_step_only" else entry["horizon"]
        sequences = deterministic_batch(task, horizon, int(run_spec["seed"]), step - 1, int(authorization["optimizer"]["batch_size"]))
        optimizer.zero_grad(set_to_none=True)
        loss, diagnostic = rollout_loss(model, task, sequences, horizon, entry["mode"], run_spec["runtime_variant"])
        loss.backward()
        gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), GRADIENT_CLIP)
        if not torch.isfinite(gradient_norm):
            raise Round673TrainingExecutionError("nonfinite gradient; Round 673 run final without retry")
        rate = learning_rate(step, maximum_steps)
        for group in optimizer.param_groups:
            group["lr"] = rate
        optimizer.step()
        row = {"step":step,"task_id":task.task_id,"horizon":horizon,"mode":entry["mode"],"loss":diagnostic["loss"],"gradient_norm":float(gradient_norm),"learning_rate":rate,"parameter_digest":parameter_digest(model)}
        with metrics_path.open("ab") as stream:
            stream.write(canonical(row) + b"\n")
        if step % CHECKPOINT_INTERVAL == 0 or step == maximum_steps:
            checkpoint = write_checkpoint(model, optimizer, output / "checkpoints" / f"{step:06d}", {"authorization_sha256":_sha(authorization_path),"run_id":run_id,"seed":run_spec["seed"],"variant":run_spec["variant"],"optimizer_step":step,"maximum_steps":maximum_steps,"parent_checkpoint_id":parent,"planned_boundary":True,"terminal":step==maximum_steps,"metrics_sha256":_sha(metrics_path),"round":673,"functional_rollout_sha256":authorization["functional_rollout"]["sha256"],"round672_state_imported":False})
            parent = checkpoint["checkpoint_id"]
    result = {"schema":"worldmodel.round673.development-training-run-result.v1","run_id":run_id,"authorization_sha256":_sha(authorization_path),"optimizer_steps_completed":final_step,"maximum_steps":maximum_steps,"terminal":final_step==maximum_steps,"last_checkpoint_id":parent,"metrics_sha256":_sha(metrics_path),"training_executed":True,"round672_state_imported":False,"external_seed_committed":False,"targets_opened":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["run_result_id"] = hashlib.sha256(canonical(result)).hexdigest()
    (output / "result.json").write_bytes(canonical(result))
    return result


__all__ = ["Round673TrainingExecutionError", "execute_run"]

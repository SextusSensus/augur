"""Authorized positive-step execution for Round 672 development training.

Importing and auditing this module performs no optimizer update. ``execute_run`` refuses
unless supplied a one-use authorization binding this exact source and causal core.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any

import torch
from safetensors.torch import load_file, save_file

from .round672_development_training_runner import (
    deterministic_batch,
    initialized_model,
    load_tasks,
    rollout_loss,
    schedule_entry,
)
from .variable_scene_reasoning_contract import canonical


class Round672TrainingExecutionError(ValueError):
    pass


INITIAL_LR = 3e-4
WEIGHT_DECAY = 1e-5
WARMUP_STEPS = 200
GRADIENT_CLIP = 1.0
CHECKPOINT_INTERVAL = 500


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def learning_rate(step: int, maximum_steps: int) -> float:
    if step < 1 or maximum_steps < WARMUP_STEPS or step > maximum_steps:
        raise Round672TrainingExecutionError("scheduler step differs")
    if step <= WARMUP_STEPS:
        return INITIAL_LR * step / WARMUP_STEPS
    progress = (step - WARMUP_STEPS) / (maximum_steps - WARMUP_STEPS)
    return INITIAL_LR * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * progress)))


def parameter_digest(model) -> str:
    digest = hashlib.sha256()
    for name, value in sorted(model.state_dict().items()):
        digest.update(name.encode())
        digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def _optimizer_payload(model, optimizer) -> tuple[dict[str, torch.Tensor], dict[str, Any]]:
    name_by_parameter = {parameter: name for name, parameter in model.named_parameters()}
    tensors: dict[str, torch.Tensor] = {}
    states: dict[str, list[str]] = {}
    for parameter, state in optimizer.state.items():
        name = name_by_parameter[parameter]
        states[name] = []
        for key, value in sorted(state.items()):
            if not torch.is_tensor(value):
                raise Round672TrainingExecutionError("non-tensor optimizer state differs")
            tensor_key = f"{name}::{key}"
            tensors[tensor_key] = value.detach().cpu().contiguous()
            states[name].append(key)
    group = optimizer.param_groups[0]
    metadata = {"schema":"worldmodel.round672.adamw-state.v1","states":states,"parameter_names":sorted(name_by_parameter.values()),"hyperparameters":{"lr":float(group["lr"]),"betas":list(group["betas"]),"eps":float(group["eps"]),"weight_decay":float(group["weight_decay"]),"gradient_clip_norm":GRADIENT_CLIP}}
    return tensors, metadata


def _restore_optimizer(model, directory: Path):
    metadata = json.loads((directory / "optimizer.json").read_text())
    if metadata.get("schema") != "worldmodel.round672.adamw-state.v1":
        raise Round672TrainingExecutionError("optimizer metadata differs")
    hp = metadata["hyperparameters"]
    optimizer = torch.optim.AdamW(model.parameters(), lr=hp["lr"], betas=tuple(hp["betas"]), eps=hp["eps"], weight_decay=hp["weight_decay"])
    named = dict(model.named_parameters())
    if sorted(named) != metadata["parameter_names"]:
        raise Round672TrainingExecutionError("optimizer parameter inventory differs")
    tensors = load_file(str(directory / "optimizer.safetensors"), device=str(next(model.parameters()).device))
    for name, keys in metadata["states"].items():
        optimizer.state[named[name]] = {key: tensors[f"{name}::{key}"] for key in keys}
    return optimizer


def write_checkpoint(model, optimizer, output: Path, metadata: dict[str, Any]) -> dict[str, Any]:
    if output.exists():
        raise Round672TrainingExecutionError("checkpoint destination already exists")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=f".{output.name}-") as td:
        temp = Path(td)
        save_file({name:value.detach().cpu().contiguous() for name,value in model.state_dict().items()}, str(temp / "model.safetensors"))
        tensors, optimizer_metadata = _optimizer_payload(model, optimizer)
        save_file(tensors, str(temp / "optimizer.safetensors"))
        (temp / "optimizer.json").write_bytes(canonical(optimizer_metadata))
        scientific = {"schema":"worldmodel.round672.development-checkpoint.v1",**metadata,"parameter_digest":parameter_digest(model),"payloads":{"model.safetensors":_sha(temp/"model.safetensors"),"optimizer.safetensors":_sha(temp/"optimizer.safetensors"),"optimizer.json":_sha(temp/"optimizer.json")},"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
        scientific["checkpoint_id"] = hashlib.sha256(canonical(scientific)).hexdigest()
        (temp / "checkpoint.json").write_bytes(canonical(scientific))
        files = {path.name:_sha(path) for path in temp.iterdir()}
        (temp / "manifest.json").write_bytes(canonical({"schema":"worldmodel.round672.development-checkpoint-package.v1","checkpoint_id":scientific["checkpoint_id"],"files":files}))
        os.replace(temp, output)
    return json.loads((output / "checkpoint.json").read_text())


def restore_checkpoint(output: Path, seed: int, device: str, expected: dict[str, Any]):
    manifest = json.loads((output / "manifest.json").read_text())
    checkpoint = json.loads((output / "checkpoint.json").read_text())
    files = {path.name:_sha(path) for path in output.iterdir() if path.name != "manifest.json"}
    if manifest != {"schema":"worldmodel.round672.development-checkpoint-package.v1","checkpoint_id":checkpoint.get("checkpoint_id"),"files":files}:
        raise Round672TrainingExecutionError("checkpoint package differs")
    unsigned = dict(checkpoint); identity = unsigned.pop("checkpoint_id", None)
    if identity != hashlib.sha256(canonical(unsigned)).hexdigest() or any(checkpoint.get(key) != value for key,value in expected.items()):
        raise Round672TrainingExecutionError("checkpoint lineage differs")
    model = initialized_model(seed, device)
    model.load_state_dict(load_file(str(output / "model.safetensors"), device=device))
    if parameter_digest(model) != checkpoint["parameter_digest"]:
        raise Round672TrainingExecutionError("checkpoint parameter digest differs")
    optimizer = _restore_optimizer(model, output)
    return model, optimizer, checkpoint


def _validate_authorization(root: Path, authorization_path: Path, run_id: str, run_spec: dict[str, Any]) -> dict[str, Any]:
    authorization = json.loads(authorization_path.read_text())
    if authorization.get("schema") != "worldmodel.round672.development-training-authorization.v1" or authorization.get("status") != "authorized-one-use-before-step-one":
        raise Round672TrainingExecutionError("training authorization differs")
    required = ("training_core", "execution_source", "runner_preflight_evidence", "gate5_policy")
    if any(_sha(root / authorization[key]["path"]) != authorization[key]["sha256"] for key in required):
        raise Round672TrainingExecutionError("authorized source custody differs")
    if run_id not in authorization["runs"] or authorization["runs"][run_id] != run_spec:
        raise Round672TrainingExecutionError("authorized run differs")
    if authorization.get("maximum_total_steps") != 38000 or authorization.get("external_seed_committed") or authorization.get("targets_opened"):
        raise Round672TrainingExecutionError("authorization campaign boundary differs")
    return authorization


def execute_run(root: Path, authorization_path: Path, run_id: str, output: Path, stop_after_step: int | None = None, resume: Path | None = None) -> dict[str, Any]:
    authorization_raw = json.loads(authorization_path.read_text())
    run_spec = authorization_raw.get("runs", {}).get(run_id)
    if not isinstance(run_spec, dict):
        raise Round672TrainingExecutionError("unknown run")
    authorization = _validate_authorization(root, authorization_path, run_id, run_spec)
    expected_output = (root / run_spec["output"]).resolve()
    if output.resolve() != expected_output:
        raise Round672TrainingExecutionError("run output path differs from authorization")
    maximum_steps = int(run_spec["steps"])
    if stop_after_step is not None and (stop_after_step <= 0 or stop_after_step > maximum_steps or stop_after_step % CHECKPOINT_INTERVAL != 0):
        raise Round672TrainingExecutionError("planned stop must be a checkpoint boundary")
    final_step = stop_after_step or maximum_steps
    if output.exists() and resume is None:
        raise Round672TrainingExecutionError("run output already exists")
    output.mkdir(parents=True, exist_ok=True)
    started_path = output / "authorization-consumed.json"
    registry = root / "data/round672-development-training/authorization-consumption"
    registry.mkdir(parents=True, exist_ok=True)
    registry_receipt = registry / f"{run_id}.json"
    if resume is None:
        if started_path.exists() or registry_receipt.exists():
            raise Round672TrainingExecutionError("authorization already consumed")
        consumed = {"schema":"worldmodel.round672.training-authorization-consumption.v1","authorization_sha256":_sha(authorization_path),"run_id":run_id,"step_before_consumption":0,"retry_count":0}
        consumed["consumption_id"] = hashlib.sha256(canonical(consumed)).hexdigest()
        try:
            with registry_receipt.open("xb") as stream:
                stream.write(canonical(consumed))
        except FileExistsError as exc:
            raise Round672TrainingExecutionError("authorization already consumed") from exc
        started_path.write_bytes(canonical(consumed))
        model = initialized_model(int(run_spec["seed"]), "cuda:0")
        optimizer = torch.optim.AdamW(model.parameters(), lr=INITIAL_LR, weight_decay=WEIGHT_DECAY)
        start_step = 1
        parent = "0" * 64
    else:
        if resume.parent.resolve() != (output / "checkpoints").resolve() or not started_path.exists() or not registry_receipt.exists() or registry_receipt.read_bytes() != started_path.read_bytes():
            raise Round672TrainingExecutionError("resume path or consumption receipt differs")
        checkpoint_raw = json.loads((resume / "checkpoint.json").read_text())
        expected = {"authorization_sha256":_sha(authorization_path),"run_id":run_id,"seed":run_spec["seed"],"variant":run_spec["variant"]}
        model, optimizer, checkpoint = restore_checkpoint(resume, int(run_spec["seed"]), "cuda:0", expected)
        if checkpoint["optimizer_step"] % CHECKPOINT_INTERVAL != 0 or checkpoint["planned_boundary"] is not True:
            raise Round672TrainingExecutionError("resume is not a planned atomic boundary")
        start_step = checkpoint["optimizer_step"] + 1
        parent = checkpoint["checkpoint_id"]
    tasks = load_tasks(root, root / authorization["semantics_policy"])
    model.train()
    metrics_path = output / "metrics.jsonl"
    for step in range(start_step, final_step + 1):
        entry = schedule_entry(step - 1)
        source_index = int(run_spec.get("source_index", entry["source_index"]))
        if source_index not in (0, 1, 2):
            raise Round672TrainingExecutionError("run source index differs")
        task = tasks[source_index]
        horizon = 1 if run_spec["variant"] == "one_step_only" else entry["horizon"]
        sequences = deterministic_batch(task, horizon, int(run_spec["seed"]), step - 1, int(authorization["optimizer"]["batch_size"]))
        optimizer.zero_grad(set_to_none=True)
        loss, diagnostic = rollout_loss(model, task, sequences, horizon, entry["mode"], run_spec["runtime_variant"])
        loss.backward()
        gradient_norm = torch.nn.utils.clip_grad_norm_(model.parameters(), GRADIENT_CLIP)
        if not torch.isfinite(gradient_norm):
            raise Round672TrainingExecutionError("nonfinite gradient; run final without retry")
        rate = learning_rate(step, maximum_steps)
        for group in optimizer.param_groups:
            group["lr"] = rate
        optimizer.step()
        row = {"step":step,"task_id":task.task_id,"horizon":horizon,"mode":entry["mode"],"loss":diagnostic["loss"],"gradient_norm":float(gradient_norm),"learning_rate":rate,"parameter_digest":parameter_digest(model)}
        with metrics_path.open("ab") as stream:
            stream.write(canonical(row) + b"\n")
        if step % CHECKPOINT_INTERVAL == 0 or step == maximum_steps:
            checkpoint = write_checkpoint(model, optimizer, output / "checkpoints" / f"{step:06d}", {"authorization_sha256":_sha(authorization_path),"run_id":run_id,"seed":run_spec["seed"],"variant":run_spec["variant"],"optimizer_step":step,"maximum_steps":maximum_steps,"parent_checkpoint_id":parent,"planned_boundary":True,"terminal":step == maximum_steps,"metrics_sha256":_sha(metrics_path)})
            parent = checkpoint["checkpoint_id"]
    result = {"schema":"worldmodel.round672.development-training-run-result.v1","run_id":run_id,"authorization_sha256":_sha(authorization_path),"optimizer_steps_completed":final_step,"maximum_steps":maximum_steps,"terminal":final_step == maximum_steps,"last_checkpoint_id":parent,"metrics_sha256":_sha(metrics_path),"training_executed":True,"external_seed_committed":False,"targets_opened":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["run_result_id"] = hashlib.sha256(canonical(result)).hexdigest()
    (output / "result.json").write_bytes(canonical(result))
    return result


__all__ = ["CHECKPOINT_INTERVAL", "Round672TrainingExecutionError", "execute_run", "learning_rate", "parameter_digest", "restore_checkpoint", "write_checkpoint"]

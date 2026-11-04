"""Periodic atomic checkpoint and exact resume for orchestrated training jobs."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

import torch
from safetensors.torch import load as safe_load, save as safe_save

from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .contracts import ContractValidationError
from .platform_owned_bounded_optimizer_step import RUNTIME, parameter_digest
from .platform_owned_post_step_checkpoint import optimizer_digest, optimizer_tensors

INITIAL_PARENT = "374c9a20f6048a60ba3b70410aff96f9db712eadea8335b373fe073eebcb9f2d"


def reject(condition: bool, message: str) -> None:
    if condition: raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try: value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc: raise ContractValidationError("job checkpoint input is unreadable") from exc
    reject(not isinstance(value, dict), "job checkpoint input root differs"); return value


def sha(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()


def write_checkpoint(model: BuiltinPhysicalRecurrentModel, optimizer: torch.optim.AdamW, sampler_state: Mapping[str, Any], context: Mapping[str, Any], step: Mapping[str, Any], output: Path, parent_checkpoint_id: str = INITIAL_PARENT) -> dict[str, Any]:
    sequence = int(step["optimizer_step_index"]); reject(sequence < 1 or step.get("parameter_digest_after") != parameter_digest(model), "job checkpoint step differs"); reject(sampler_state.get("state_id") != step.get("sampler_state_after"), "job checkpoint sampler differs")
    model_bytes = safe_save({name: value.detach().cpu().contiguous() for name, value in model.state_dict().items()}); optimizer_bytes = safe_save(optimizer_tensors(model, optimizer)); optimizer_meta = {"schema": "worldmodel.platform-owned-job-adamw-state.v1", "step": sequence, "parameter_names": sorted(dict(model.named_parameters())), "param_groups": [{"lr": group["lr"], "betas": list(group["betas"]), "eps": group["eps"], "weight_decay": group["weight_decay"]} for group in optimizer.param_groups]}; rng = {"schema": "worldmodel.platform-owned-job-rng-state.v1", "torch_cpu_rng_state_hex": torch.get_rng_state().numpy().tobytes().hex(), "deterministic_algorithms": torch.are_deterministic_algorithms_enabled()}
    payload = {"model.safetensors": hashlib.sha256(model_bytes).hexdigest(), "optimizer.safetensors": hashlib.sha256(optimizer_bytes).hexdigest(), "optimizer.json": hashlib.sha256(canonical(optimizer_meta)).hexdigest(), "sampler.json": hashlib.sha256(canonical(dict(sampler_state))).hexdigest(), "rng.json": hashlib.sha256(canonical(rng)).hexdigest()}; metadata = {"schema": "worldmodel.platform-owned-periodic-job-checkpoint.v1", "checkpoint_sequence": sequence, "optimizer_step": sequence, "parent_checkpoint_id": parent_checkpoint_id, "authorization_id": context["authorization_id"], "intake_id": context["intake_id"], "sampler_plan_id": context["sampler_plan_id"], "evidence_classification": context["evidence_classification"], "step_id": step["step_id"], "parameter_digest": parameter_digest(model), "optimizer_digest": hashlib.sha256(optimizer_bytes).hexdigest(), "sampler_state_id": sampler_state["state_id"], "payload_sha256": payload, "contract_probe_checkpoint_writes": 1 if context["evidence_classification"] == "contract_probe" else 0, "external_candidate_checkpoint_writes": 1 if context["evidence_classification"] == "external_candidate" else 0, "authentic_external_checkpoint_writes": 0, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}; metadata["checkpoint_id"] = hashlib.sha256(canonical(metadata)).hexdigest(); output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temp = Path(directory); (temp / "model.safetensors").write_bytes(model_bytes); (temp / "optimizer.safetensors").write_bytes(optimizer_bytes); (temp / "optimizer.json").write_bytes(canonical(optimizer_meta)); (temp / "sampler.json").write_bytes(canonical(dict(sampler_state))); (temp / "rng.json").write_bytes(canonical(rng)); (temp / "checkpoint.json").write_bytes(canonical(metadata)); files = {path.name: sha(path) for path in temp.iterdir()}; manifest = {"schema": "worldmodel.platform-owned-periodic-job-checkpoint-package.v1", "checkpoint_id": metadata["checkpoint_id"], "files": files}; (temp / "artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists(): shutil.rmtree(output)
        shutil.copytree(temp, output)
    return inspect_checkpoint(output, context, None, sequence)


def inspect_checkpoint(package: Path, context: Mapping[str, Any], architecture: Mapping[str, Any] | None, minimum_sequence: int = 1) -> dict[str, Any]:
    manifest, metadata = load(package / "artifact_manifest.json"), load(package / "checkpoint.json"); files = {path.name: sha(path) for path in package.iterdir() if path.name != "artifact_manifest.json"}; required = {"model.safetensors", "optimizer.safetensors", "optimizer.json", "sampler.json", "rng.json", "checkpoint.json"}; reject(set(files) != required or manifest != {"schema": "worldmodel.platform-owned-periodic-job-checkpoint-package.v1", "checkpoint_id": metadata.get("checkpoint_id"), "files": files}, "job checkpoint manifest differs"); reject(metadata.get("checkpoint_id") != hashlib.sha256(canonical({key: value for key, value in metadata.items() if key != "checkpoint_id"})).hexdigest(), "job checkpoint identity differs"); reject(metadata.get("checkpoint_sequence", 0) < minimum_sequence or metadata.get("optimizer_step") != metadata.get("checkpoint_sequence"), "job checkpoint sequence differs"); reject(any(metadata.get(key) != context.get(key) for key in ("authorization_id", "intake_id", "sampler_plan_id", "evidence_classification")), "job checkpoint lineage differs"); reject(metadata.get("payload_sha256") != {name: files[name] for name in ("model.safetensors", "optimizer.safetensors", "optimizer.json", "sampler.json", "rng.json")}, "job checkpoint payload differs"); sampler = load(package / "sampler.json"); reject(sampler.get("state_id") != metadata.get("sampler_state_id"), "job checkpoint sampler identity differs")
    return {"package": manifest, "metadata": metadata, "sampler_state": sampler, "architecture": architecture}


def restore_checkpoint(package: Path, architecture: Mapping[str, Any], context: Mapping[str, Any], minimum_sequence: int = 1) -> dict[str, Any]:
    inspected = inspect_checkpoint(package, context, architecture, minimum_sequence); metadata = inspected["metadata"]
    try: model_state = safe_load((package / "model.safetensors").read_bytes()); optimizer_state = safe_load((package / "optimizer.safetensors").read_bytes())
    except Exception as exc: raise ContractValidationError("job checkpoint tensors are unreadable") from exc
    model = BuiltinPhysicalRecurrentModel(architecture, RUNTIME); model.load_state_dict(model_state, strict=True); reject(parameter_digest(model) != metadata["parameter_digest"], "job checkpoint model digest differs"); optimizer_meta = load(package / "optimizer.json"); group = optimizer_meta["param_groups"][0]; optimizer = torch.optim.AdamW(model.parameters(), lr=group["lr"], betas=tuple(group["betas"]), eps=group["eps"], weight_decay=group["weight_decay"]); named = dict(model.named_parameters()); reject(optimizer_meta["parameter_names"] != sorted(named), "job checkpoint parameter names differ")
    for name, parameter in named.items(): optimizer.state[parameter] = {key: optimizer_state[name + "." + key].to(parameter.device) for key in ("step", "exp_avg", "exp_avg_sq")}
    reject(optimizer_digest(model, optimizer) != metadata["optimizer_digest"], "job checkpoint optimizer digest differs"); rng = load(package / "rng.json"); torch.set_rng_state(torch.frombuffer(bytearray.fromhex(rng["torch_cpu_rng_state_hex"]), dtype=torch.uint8).clone()); return {**inspected, "model": model, "optimizer": optimizer, "resume_exact": True}


__all__ = ["INITIAL_PARENT", "inspect_checkpoint", "restore_checkpoint", "write_checkpoint"]

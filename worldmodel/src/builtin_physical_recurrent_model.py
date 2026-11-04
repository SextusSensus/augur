"""Platform-owned recurrent physical-state ensemble used by the no-code trainer."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

import torch
from torch import Tensor, nn

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

FIELDS = {"schema", "model_id", "lineage", "runtime", "analytic_proposal", "authority"}
RUNTIME = {
    "dtype": "float64", "device": "cpu", "job_seed": 640003,
    "residual_component_scales": [0.01, 0.02, 0.05, 0.05],
    "aleatoric_log_scale_bounds": [-9.0, 3.0], "event_logits_clamp": 20.0,
    "deterministic_algorithms": True,
}
PROPOSAL = {
    "position_update": "position+dt*linear_velocity",
    "orientation_update": "orientation+dt*angular_velocity",
    "linear_velocity_update": "linear_velocity+dt*action_0",
    "angular_velocity_update": "angular_velocity+dt*action_1",
    "unused_action_policy": "action_2-enters-learned-core-only",
}
AUTHORITY = {
    "platform_owned": True, "forward_only_fixture": True, "backward_permitted": False,
    "training_execution_permitted": False, "optimizer_steps_permitted": False,
    "checkpoint_writes_permitted": False, "hardware_dispatch_permitted": False,
    "deployment_approved": False, "physical_execution_authorized": False,
}


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("model input is unreadable") from exc
    reject(not isinstance(value, dict), "model input root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_model(raw: Mapping[str, Any], architecture: Mapping[str, Any], tensors: Mapping[str, Any]) -> dict[str, Any]:
    reject(not isinstance(raw, Mapping) or set(raw) != FIELDS, "model fields differ")
    reject(raw.get("schema") != "worldmodel.builtin-physical-recurrent-model.v1" or raw.get("model_id") != "builtin-physical-recurrent-model-small-v1", "model identity differs")
    lineage = raw.get("lineage")
    reject(not isinstance(lineage, Mapping) or set(lineage) != {"builtin_architecture_id", "canonical_tensor_bundle_id"}, "model lineage fields differ")
    reject(lineage.get("builtin_architecture_id") != architecture.get("builtin_architecture_id"), "model architecture lineage differs")
    reject(lineage.get("canonical_tensor_bundle_id") != tensors.get("canonical_tensor_bundle_id"), "model tensor lineage differs")
    reject(raw.get("runtime") != RUNTIME or raw.get("analytic_proposal") != PROPOSAL or raw.get("authority") != AUTHORITY, "model contract differs")
    reject(architecture.get("actual_training_executed") is not False or tensors.get("actual_training_executed") is not False, "model upstream training state differs")
    reject(architecture.get("parameter_inventory", {}).get("total_trainable_parameters") != 539698, "model parameter contract differs")
    return dict(raw)


def member_seed(job_seed: int, member: int) -> int:
    digest = hashlib.sha256(f"{job_seed}:{member}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % (2**63 - 1)


def initialize_module(module: nn.Module, seed: int) -> None:
    generator = torch.Generator(device="cpu"); generator.manual_seed(seed)
    for child in module.modules():
        if isinstance(child, nn.Linear):
            nn.init.xavier_uniform_(child.weight, generator=generator); nn.init.zeros_(child.bias)
        elif isinstance(child, nn.Embedding):
            nn.init.xavier_uniform_(child.weight, generator=generator)
        elif isinstance(child, nn.LayerNorm):
            nn.init.ones_(child.weight); nn.init.zeros_(child.bias)
        elif isinstance(child, nn.GRUCell):
            nn.init.xavier_uniform_(child.weight_ih, generator=generator)
            nn.init.xavier_uniform_(child.weight_hh, generator=generator)
            nn.init.zeros_(child.bias_ih); nn.init.zeros_(child.bias_hh)


class EnsembleMember(nn.Module):
    def __init__(self, hidden: int, state: int, event: int) -> None:
        super().__init__()
        self.core = nn.GRUCell(hidden, hidden)
        self.state_head = nn.Linear(hidden, state)
        self.event_head = nn.Linear(hidden, event)
        self.aleatoric_head = nn.Linear(hidden, state)


class BuiltinPhysicalRecurrentModel(nn.Module):
    def __init__(self, architecture: Mapping[str, Any], runtime: Mapping[str, Any]) -> None:
        super().__init__()
        dimensions = architecture["dimensions"]
        state, event, action = int(dimensions["state_width"]), int(dimensions["event_width"]), int(dimensions["action_width"])
        hidden, embed = int(dimensions["hidden_width"]), int(dimensions["body_embedding_width"])
        self.history_linear = nn.Linear(state + event, hidden)
        self.history_norm = nn.LayerNorm(hidden)
        self.action_linear = nn.Linear(action, hidden)
        self.action_norm = nn.LayerNorm(hidden)
        self.body_embedding = nn.Embedding(int(dimensions["maximum_body_count"]), embed)
        self.context_projection = nn.Linear(hidden + hidden + embed, hidden)
        self.members = nn.ModuleList([EnsembleMember(hidden, state, event) for _ in range(int(dimensions["ensemble_members"]))])
        self.register_buffer("residual_scales", torch.tensor(runtime["residual_component_scales"], dtype=torch.float64), persistent=False)
        self.log_scale_bounds = tuple(float(item) for item in runtime["aleatoric_log_scale_bounds"])
        self.event_logits_clamp = float(runtime["event_logits_clamp"])
        initialize_module(nn.ModuleList([self.history_linear, self.history_norm, self.action_linear, self.action_norm, self.body_embedding, self.context_projection]), int(runtime["job_seed"]))
        for index, member in enumerate(self.members): initialize_module(member, member_seed(int(runtime["job_seed"]), index))
        self.to(dtype=torch.float64, device="cpu")

    @staticmethod
    def analytic_step(state: Tensor, action: Tensor, dt: float) -> Tensor:
        proposal = state.clone()
        proposal[..., 0] = state[..., 0] + dt * state[..., 2]
        proposal[..., 1] = state[..., 1] + dt * state[..., 3]
        proposal[..., 2] = state[..., 2] + dt * action[..., 0]
        proposal[..., 3] = state[..., 3] + dt * action[..., 1]
        return proposal

    def forward(self, tensors: Mapping[str, Any]) -> dict[str, Tensor]:
        history_state = torch.as_tensor(tensors["history_state"], dtype=torch.float64)
        history_event = torch.as_tensor(tensors["history_event"], dtype=torch.float64)
        history_mask = torch.as_tensor(tensors["history_mask"], dtype=torch.bool)
        actions = torch.as_tensor(tensors["actions"], dtype=torch.float64)
        action_mask = torch.as_tensor(tensors["action_mask"], dtype=torch.bool)
        body_indices = torch.as_tensor(tensors["body_indices"], dtype=torch.long)
        reject(history_state.ndim != 3 or history_event.ndim != 3 or actions.ndim != 4, "model tensor ranks differ")
        encoded_history = torch.nn.functional.silu(self.history_norm(self.history_linear(torch.cat([history_state, history_event], dim=-1))))
        weights = history_mask.to(torch.float64).unsqueeze(-1)
        history_context = (encoded_history * weights).sum(dim=1) / weights.sum(dim=1).clamp_min(1.0)
        last_indices = history_mask.to(torch.int64).sum(dim=1).clamp_min(1) - 1
        initial_state = history_state[torch.arange(history_state.shape[0]), last_indices]
        groups, branches, steps, _ = actions.shape
        history_context = history_context[:, None, :].expand(groups, branches, -1).reshape(groups * branches, -1)
        body = self.body_embedding(body_indices)[:, None, :].expand(groups, branches, -1).reshape(groups * branches, -1)
        current_initial = initial_state[:, None, :].expand(groups, branches, -1).reshape(groups * branches, -1)
        flat_actions = actions.reshape(groups * branches, steps, -1)
        flat_masks = action_mask.reshape(groups * branches, steps)
        horizons = [int(item) for item in tensors["horizons"]]
        member_states, member_events, member_scales = [], [], []
        for member in self.members:
            hidden = torch.zeros((groups * branches, self.context_projection.out_features), dtype=torch.float64)
            current = current_initial.clone(); states=[]; events=[]; scales=[]
            for step in range(steps):
                encoded_action = torch.nn.functional.silu(self.action_norm(self.action_linear(flat_actions[:, step])))
                recurrent_input = torch.nn.functional.silu(self.context_projection(torch.cat([history_context, encoded_action, body], dim=-1)))
                proposed_hidden = member.core(recurrent_input, hidden)
                valid = flat_masks[:, step].unsqueeze(-1)
                hidden = torch.where(valid, proposed_hidden, hidden)
                proposal = self.analytic_step(current, flat_actions[:, step], float(tensors["step_seconds"]))
                residual = torch.tanh(member.state_head(hidden)) * self.residual_scales
                proposed_state = proposal + residual
                current = torch.where(valid, proposed_state, current)
                if step + 1 in horizons:
                    states.append(current)
                    events.append(member.event_head(hidden).clamp(-self.event_logits_clamp, self.event_logits_clamp))
                    scales.append(member.aleatoric_head(hidden).clamp(*self.log_scale_bounds))
            reject(len(states) != len(horizons), "model horizon materialization differs")
            member_states.append(torch.stack(states, dim=1).reshape(groups, branches, len(horizons), -1))
            member_events.append(torch.stack(events, dim=1).reshape(groups, branches, len(horizons), -1))
            member_scales.append(torch.stack(scales, dim=1).reshape(groups, branches, len(horizons), -1))
        ensemble_state = torch.stack(member_states)
        ensemble_event_logits = torch.stack(member_events)
        ensemble_log_scale = torch.stack(member_scales)
        state_mean = ensemble_state.mean(dim=0)
        epistemic_std = ensemble_state.std(dim=0, correction=0)
        return {
            "ensemble_state": ensemble_state, "ensemble_event_logits": ensemble_event_logits,
            "ensemble_aleatoric_log_scale": ensemble_log_scale, "state_mean": state_mean,
            "event_logits_mean": ensemble_event_logits.mean(dim=0),
            "aleatoric_log_scale_mean": ensemble_log_scale.mean(dim=0),
            "epistemic_state_std": epistemic_std,
            "epistemic_radius": torch.sqrt(torch.mean(epistemic_std.square(), dim=-1)),
        }


def parameter_digest(model: nn.Module) -> str:
    digest = hashlib.sha256()
    for name, parameter in model.named_parameters():
        digest.update(name.encode()); digest.update(str(tuple(parameter.shape)).encode())
        digest.update(parameter.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


def compile_forward_report(raw: Mapping[str, Any], architecture: Mapping[str, Any], tensors: Mapping[str, Any]) -> dict[str, Any]:
    model_config = validate_model(raw, architecture, tensors)
    torch.use_deterministic_algorithms(True)
    model = BuiltinPhysicalRecurrentModel(architecture, model_config["runtime"]); model.eval()
    count = sum(parameter.numel() for parameter in model.parameters())
    reject(count != architecture["parameter_inventory"]["total_trainable_parameters"], "implemented parameter count differs")
    with torch.no_grad(): outputs = model(tensors)
    reject(any(not torch.isfinite(value).all() for value in outputs.values()), "model output is nonfinite")
    report = {
        "schema": "worldmodel.builtin-physical-recurrent-forward-report.v1",
        "model_id": model_config["model_id"], "builtin_architecture_id": architecture["builtin_architecture_id"],
        "canonical_tensor_bundle_id": tensors["canonical_tensor_bundle_id"],
        "parameter_count": count, "parameter_digest": parameter_digest(model),
        "output_shapes": {key: list(value.shape) for key, value in outputs.items()},
        "state_mean_digest": hashlib.sha256(outputs["state_mean"].numpy().tobytes()).hexdigest(),
        "event_logits_mean_digest": hashlib.sha256(outputs["event_logits_mean"].numpy().tobytes()).hexdigest(),
        "mean_epistemic_radius": float(outputs["epistemic_radius"].mean()),
        "maximum_absolute_state": float(outputs["ensemble_state"].abs().max()),
        "causal_branch_mean_separation": float(torch.linalg.vector_norm(outputs["state_mean"][:, 0] - outputs["state_mean"][:, 1], dim=-1).mean()),
        "platform_model_implemented": True, "user_callback_count": 0, "backward_calls": 0,
        "training_calls": 0, "optimizer_steps": 0, "checkpoint_writes": 0,
        "actual_training_executed": False, "hardware_dispatch_performed": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    report["forward_report_id"] = hashlib.sha256(canonical(report)).hexdigest()
    return report


def build_forward_report(source: Path, architecture_path: Path, tensors_path: Path, output: Path) -> dict[str, Any]:
    report = compile_forward_report(load(source), load(architecture_path), load(tensors_path))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temporary=Path(directory); artifact=temporary/"forward_report.json"; artifact.write_bytes(canonical(report))
        manifest={"schema":"worldmodel.builtin-physical-recurrent-forward-package.v1","forward_report_id":report["forward_report_id"],"files":{"forward_report.json":sha(artifact)}};(temporary/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temporary,output)
    return inspect_forward_report(output,source,architecture_path,tensors_path)


def inspect_forward_report(package:Path,source:Path,architecture_path:Path,tensors_path:Path)->dict[str,Any]:
    manifest,report=load(package/"artifact_manifest.json"),load(package/"forward_report.json")
    reject(manifest.get("schema")!="worldmodel.builtin-physical-recurrent-forward-package.v1" or set(manifest.get("files",{}))!={"forward_report.json"} or manifest["files"]["forward_report.json"]!=sha(package/"forward_report.json"),"model package differs")
    expected=compile_forward_report(load(source),load(architecture_path),load(tensors_path));reject(report!=expected or manifest.get("forward_report_id")!=expected["forward_report_id"],"model report identity differs");return {"package":manifest,"report":report}


__all__=["BuiltinPhysicalRecurrentModel","build_forward_report","compile_forward_report","inspect_forward_report","member_seed","parameter_digest","validate_model"]

"""Compile the platform-owned recurrent physical-state architecture contract."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping

from .body_conditioned_causal_episode_manifest import canonical
from .contracts import ContractValidationError

FIELDS = {
    "schema", "architecture_id", "lineage", "dimensions", "architecture",
    "physics", "outputs", "initialization", "authority",
}
DIMENSIONS = {
    "state_width": 4, "event_width": 2, "action_width": 3,
    "hidden_width": 128, "body_embedding_width": 16,
    "maximum_body_count": 64, "ensemble_members": 5, "horizons": [1, 4, 8],
}
ARCHITECTURE = {
    "history_encoder": "masked-state-event-linear-layernorm-silu",
    "action_encoder": "linear-layernorm-silu",
    "recurrent_core": "gru-cell",
    "body_conditioning": "learned-embedding",
    "state_prediction": "analytic-proposal-plus-bounded-residual",
    "rollout": "shared-weight-autoregressive",
    "ensemble": "independent-seeded-members",
}
PHYSICS = {
    "analytic_proposal_required": True,
    "residual_bound": "tanh-times-component-scale",
    "state_update": "proposal-plus-residual",
    "time_step_seconds_from_data": True,
    "si_units_required": True,
}
OUTPUTS = [
    "state_delta_residual", "contact_logit", "constraint_logit",
    "aleatoric_log_scale", "epistemic_ensemble_state",
]
INITIALIZATION = {
    "algorithm": "xavier-uniform-and-zero-bias",
    "seed_source": "job-configuration",
    "member_seed_derivation": "sha256-job-seed-and-member-index",
}
AUTHORITY = {
    "platform_owned": True, "user_written_callbacks": 0,
    "source_edits_required": False, "compile_only": True,
    "training_execution_permitted": False, "optimizer_steps_permitted": False,
    "checkpoint_writes_permitted": False, "deployment_approved": False,
    "hardware_dispatch_permitted": False, "physical_execution_authorized": False,
}


def reject(condition: bool, message: str) -> None:
    if condition:
        raise ContractValidationError(message)


def load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractValidationError("architecture input is unreadable") from exc
    reject(not isinstance(value, dict), "architecture input root differs")
    return value


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evidence_identity(value: Mapping[str, Any]) -> str:
    payload = {key: item for key, item in value.items() if key != "evidence_identity"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()


def parameter_inventory(dimensions: Mapping[str, Any]) -> dict[str, int]:
    state = int(dimensions["state_width"])
    event = int(dimensions["event_width"])
    action = int(dimensions["action_width"])
    hidden = int(dimensions["hidden_width"])
    embed = int(dimensions["body_embedding_width"])
    bodies = int(dimensions["maximum_body_count"])
    members = int(dimensions["ensemble_members"])
    # Linear weights+bias, LayerNorm scale+bias, and PyTorch-style GRUCell matrices+biases.
    history_encoder = (state + event) * hidden + hidden + 2 * hidden
    action_encoder = action * hidden + hidden + 2 * hidden
    body_embedding = bodies * embed
    context_projection = (hidden + hidden + embed) * hidden + hidden
    gru_member = 3 * hidden * hidden + 3 * hidden * hidden + 6 * hidden
    heads_member = hidden * (state + event + state) + (state + event + state)
    shared = history_encoder + action_encoder + body_embedding + context_projection
    per_member = gru_member + heads_member
    return {
        "shared_parameters": shared,
        "parameters_per_ensemble_member": per_member,
        "ensemble_parameters": members * per_member,
        "total_trainable_parameters": shared + members * per_member,
    }


def validate_architecture(
    raw: Mapping[str, Any], seal: Mapping[str, Any], objective: Mapping[str, Any], adapter: Mapping[str, Any]
) -> dict[str, Any]:
    reject(not isinstance(raw, Mapping) or set(raw) != FIELDS, "architecture fields differ")
    reject(raw.get("schema") != "worldmodel.builtin-physical-recurrent-architecture.v1", "architecture schema differs")
    reject(raw.get("architecture_id") != "physical-recurrent-residual-small-v1", "architecture id differs")
    lineage = raw.get("lineage")
    reject(not isinstance(lineage, Mapping) or set(lineage) != {
        "round639_seal_evidence_identity", "round639_revision_objective_id", "round639_backend_adapter_id"
    }, "architecture lineage fields differ")
    reject(seal.get("status") != "pass" or seal.get("seal_gate") != 10 or not seal.get("seal_gate_closed"), "Round 639 seal is not closed")
    reject(evidence_identity(seal) != seal.get("evidence_identity"), "Round 639 seal identity is invalid")
    reject(lineage.get("round639_seal_evidence_identity") != seal.get("evidence_identity"), "Round 639 seal lineage differs")
    reject(lineage.get("round639_revision_objective_id") != objective.get("revision_objective_id"), "revision objective lineage differs")
    reject(lineage.get("round639_backend_adapter_id") != adapter.get("revision_backend_adapter_id"), "backend adapter lineage differs")
    reject(objective.get("actual_training_executed") is not False or adapter.get("actual_training_executed") is not False, "upstream training state differs")
    reject(raw.get("dimensions") != DIMENSIONS, "architecture dimensions differ")
    reject(raw.get("architecture") != ARCHITECTURE, "architecture topology differs")
    reject(raw.get("physics") != PHYSICS, "architecture physics differs")
    reject(raw.get("outputs") != OUTPUTS, "architecture outputs differ")
    reject(raw.get("initialization") != INITIALIZATION, "architecture initialization differs")
    reject(raw.get("authority") != AUTHORITY, "architecture authority differs")
    return dict(raw)


def compile_architecture(
    raw: Mapping[str, Any], seal: Mapping[str, Any], objective: Mapping[str, Any], adapter: Mapping[str, Any]
) -> dict[str, Any]:
    architecture = validate_architecture(raw, seal, objective, adapter)
    compiled = {
        **architecture,
        "schema": "worldmodel.compiled-builtin-physical-recurrent-architecture.v1",
        "parameter_inventory": parameter_inventory(DIMENSIONS),
        "platform_callbacks_implemented": [
            "predict_recurrent_trajectories", "compute_revision_loss",
            "backward_revision_loss", "project_conflicting_gradients", "emit_revision_metrics",
        ],
        "user_callback_count": 0,
        "user_source_edits_required": False,
        "training_calls": 0, "optimizer_steps": 0, "checkpoint_writes": 0,
        "actual_training_executed": False, "hardware_dispatch_performed": False,
        "deployment_approved": False, "physical_execution_authorized": False,
    }
    compiled["builtin_architecture_id"] = hashlib.sha256(canonical(compiled)).hexdigest()
    return compiled


def build_architecture(source: Path, seal_path: Path, objective_path: Path, adapter_path: Path, output: Path) -> dict[str, Any]:
    compiled = compile_architecture(load(source), load(seal_path), load(objective_path), load(adapter_path))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=output.name + ".tmp-") as directory:
        temporary = Path(directory)
        artifact = temporary / "builtin_architecture.json"
        artifact.write_bytes(canonical(compiled))
        manifest = {
            "schema": "worldmodel.builtin-physical-recurrent-architecture-package.v1",
            "builtin_architecture_id": compiled["builtin_architecture_id"],
            "files": {"builtin_architecture.json": sha(artifact)},
        }
        (temporary / "artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(temporary, output)
    return inspect_architecture(output, source, seal_path, objective_path, adapter_path)


def inspect_architecture(package: Path, source: Path, seal_path: Path, objective_path: Path, adapter_path: Path) -> dict[str, Any]:
    manifest = load(package / "artifact_manifest.json")
    artifact = load(package / "builtin_architecture.json")
    reject(manifest.get("schema") != "worldmodel.builtin-physical-recurrent-architecture-package.v1", "architecture manifest schema differs")
    reject(set(manifest.get("files", {})) != {"builtin_architecture.json"}, "architecture manifest inventory differs")
    reject(manifest["files"]["builtin_architecture.json"] != sha(package / "builtin_architecture.json"), "architecture artifact hash differs")
    expected = compile_architecture(load(source), load(seal_path), load(objective_path), load(adapter_path))
    reject(artifact != expected or manifest.get("builtin_architecture_id") != expected["builtin_architecture_id"], "architecture package identity differs")
    return {"package": manifest, "architecture": artifact}


__all__ = ["build_architecture", "compile_architecture", "inspect_architecture", "parameter_inventory", "validate_architecture"]

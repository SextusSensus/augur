"""Causal sequence compiler for Round 672 multi-horizon training."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from .variable_scene_reasoning_contract import canonical


class Round672RolloutSemanticsError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_and_validate(root: Path, policy_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    policy = json.loads(policy_path.read_text())
    if policy.get("schema") != "worldmodel.round672.rollout-training-semantics-policy.v1" or policy.get("status") != "frozen-before-runner-implementation-or-training":
        raise Round672RolloutSemanticsError("rollout policy differs")
    if policy.get("horizons") != [1, 2, 5, 10, 25] or policy.get("horizon_weights") != {"1": 0.35, "2": 0.25, "5": 0.20, "10": 0.12, "25": 0.08} or policy.get("rollout_modes") != {"teacher_forced": 0.60, "closed_loop": 0.40}:
        raise Round672RolloutSemanticsError("rollout weighting differs")
    sequence = policy.get("sequence_contract", {})
    teacher = policy.get("teacher_forced", {})
    closed = policy.get("closed_loop", {})
    proposal = policy.get("physics_proposals", {})
    if not sequence.get("same_episode_required") or not sequence.get("contiguous_frame_required") or not sequence.get("future_action_outside_declared_sequence_forbidden") or not sequence.get("future_state_as_goal_forbidden"):
        raise Round672RolloutSemanticsError("sequence causality differs")
    if teacher.get("predicted_state_may_enter_later_input") is not False or teacher.get("state_input_after_step_zero") != "observed state at the corresponding intermediate transition":
        raise Round672RolloutSemanticsError("teacher-forced provenance differs")
    if closed.get("state_input_after_step_zero") != "previous predicted state with current declared action" or closed.get("true_intermediate_state_may_enter_input") is not False or closed.get("true_intermediate_state_may_enter_physics_proposal") is not False or closed.get("targets_may_enter_only_loss") is not True:
        raise Round672RolloutSemanticsError("closed-loop provenance differs")
    if proposal.get("stored_proposal_for_closed_loop_after_step_zero_forbidden") is not True:
        raise Round672RolloutSemanticsError("closed-loop proposal provenance differs")
    evidence_path = root / policy["predecessor"]["path"]
    manifest_path = root / policy["tensor_manifest"]["path"]
    if _sha(evidence_path) != policy["predecessor"]["sha256"] or _sha(manifest_path) != policy["tensor_manifest"]["sha256"]:
        raise Round672RolloutSemanticsError("rollout lineage differs")
    evidence = json.loads(evidence_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    if evidence.get("evidence_identity") != policy["predecessor"]["evidence_identity"] or evidence.get("status") != "pass":
        raise Round672RolloutSemanticsError("preflight evidence differs")
    if manifest.get("development_tensor_preflight_receipt_id") != policy["tensor_manifest"]["receipt_id"] or manifest.get("training_executed"):
        raise Round672RolloutSemanticsError("tensor manifest state differs")
    forbidden = (policy["training_allowed"], policy["optimizer_steps_completed"], policy["external_seed_committed"], policy["targets_created"], policy["targets_opened"])
    if forbidden != (False, 0, False, False, False):
        raise Round672RolloutSemanticsError("premature training state differs")
    return policy, manifest


def compile_sequences(tensor_dir: Path, task: dict[str, Any], horizons: list[int]) -> dict[int, np.ndarray]:
    prefix = task["task_id"].replace("-", "_")
    if task["task_id"] == "droid-instruction-conditioned":
        prefix = "droid_instruction_conditioned"
    elif task["task_id"] == "panda-contact-push":
        prefix = "panda_contact_push"
    metadata = np.load(tensor_dir / f"{prefix}-metadata.npy", allow_pickle=False)
    result: dict[int, np.ndarray] = {}
    for horizon in horizons:
        pairs = np.load(tensor_dir / f"{prefix}-horizon-{horizon}-indices.npy", allow_pickle=False)
        offsets = np.arange(horizon, dtype=np.int32)
        sequences = pairs[:, :1] + offsets[None, :]
        if not np.array_equal(sequences[:, -1], pairs[:, 1]):
            raise Round672RolloutSemanticsError("inclusive horizon endpoints differ")
        episode = metadata[sequences, 0]
        frame = metadata[sequences, 1]
        if not np.all(episode == episode[:, :1]) or not np.all(np.diff(frame, axis=1) == 1):
            raise Round672RolloutSemanticsError("sequence crosses terminal or frame gap")
        result[horizon] = sequences
    return result


def provenance_trace(mode: str, sequence: np.ndarray) -> list[dict[str, Any]]:
    if mode not in {"teacher_forced", "closed_loop"} or sequence.ndim != 1:
        raise Round672RolloutSemanticsError("rollout trace request differs")
    trace = []
    for step, transition in enumerate(sequence.tolist()):
        state_source = f"observed_transition:{transition}" if mode == "teacher_forced" or step == 0 else f"predicted_step:{step-1}"
        trace.append({"step": step, "state_input": state_source, "action_input": f"observed_transition:{transition}", "target_use": f"loss_only_transition:{transition}", "physics_state": state_source})
    return trace


def audit(root: Path, policy_path: Path) -> dict[str, Any]:
    policy, manifest = load_and_validate(root, policy_path)
    tensor_dir = root / "data/round672-development-tensors"
    counts: dict[str, dict[str, int]] = {}
    sequence_count = 0
    transition_uses = 0
    for task in manifest["tasks"]:
        compiled = compile_sequences(tensor_dir, task, policy["horizons"])
        counts[task["task_id"]] = {str(h): len(value) for h, value in compiled.items()}
        for horizon, sequences in compiled.items():
            if len(sequences) != task["horizon_counts"][str(horizon)]:
                raise Round672RolloutSemanticsError("compiled sequence count differs")
            sequence_count += len(sequences)
            transition_uses += int(sequences.size)
            for mode in policy["rollout_modes"]:
                trace = provenance_trace(mode, sequences[0])
                if mode == "closed_loop" and any("observed_transition" in row["state_input"] for row in trace[1:]):
                    raise Round672RolloutSemanticsError("closed-loop future-state leakage")
                if any(row["target_use"].split(":", 1)[0] != "loss_only_transition" for row in trace):
                    raise Round672RolloutSemanticsError("target provenance differs")
    result = {
        "schema": "worldmodel.round672.rollout-training-semantics-certificate.v1",
        "round": 672,
        "gate": 6,
        "status": "pass",
        "preflight_evidence_identity": policy["predecessor"]["evidence_identity"],
        "manifest_receipt_id": policy["tensor_manifest"]["receipt_id"],
        "task_count": manifest["task_count"],
        "horizons": policy["horizons"],
        "modes": list(policy["rollout_modes"]),
        "sequence_counts": counts,
        "total_sequences": sequence_count,
        "total_transition_uses_per_mode": transition_uses,
        "teacher_forced_true_intermediate_states": True,
        "closed_loop_predicted_intermediate_states": True,
        "closed_loop_true_intermediate_state_inputs": 0,
        "targets_used_for_loss_only": True,
        "dynamic_physics_proposal_required": True,
        "optimizer_steps_completed": 0,
        "training_executed": False,
        "protected_roles_opened": [],
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["rollout_semantics_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["Round672RolloutSemanticsError", "audit", "compile_sequences", "load_and_validate", "provenance_trace"]

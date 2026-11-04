"""Zero-optimizer-step audit of the Round 672 executable training core."""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
import torch
from safetensors.torch import load_file, save_file

from src.hierarchical_relational_dynamics_v1 import parameter_inventory
from src.round672_development_training_runner import (
    HORIZONS,
    _dynamic_proposal,
    deterministic_batch,
    initialized_model,
    load_tasks,
    rollout_loss,
    schedule_entry,
)
from src.variable_scene_reasoning_contract import canonical


class Round672TrainingRunnerPreflightError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(root: Path, policy_path: Path) -> dict:
    policy = json.loads(policy_path.read_text())
    if policy.get("schema") != "worldmodel.round672.training-runner-zero-step-preflight-policy.v1" or policy.get("status") != "frozen-for-zero-step-runner-preflight":
        raise Round672TrainingRunnerPreflightError("runner preflight policy differs")
    for binding in ("predecessor", "runner_source", "architecture_source"):
        if _sha(root / policy[binding]["path"]) != policy[binding]["sha256"]:
            raise Round672TrainingRunnerPreflightError(f"{binding} custody differs")
    predecessor = json.loads((root / policy["predecessor"]["path"]).read_text())
    if predecessor.get("status") != "pass" or predecessor.get("evidence_identity") != policy["predecessor"]["evidence_identity"]:
        raise Round672TrainingRunnerPreflightError("rollout evidence differs")
    if policy["training_allowed"] or policy["optimizer_constructed"] or policy["optimizer_steps_completed"] or policy["checkpoints_persisted"]:
        raise Round672TrainingRunnerPreflightError("premature optimizer state differs")
    tasks = load_tasks(root, root / policy["semantics_policy"])
    checks: list[dict] = []

    def check(name: str, passed: bool, detail) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    schedule = [schedule_entry(i) for i in range(300)]
    source_counts = [sum(row["source_index"] == i for row in schedule) for i in range(3)]
    horizon_ok = all({h: sum(row["source_index"] == source and row["horizon"] == h for row in schedule) for h in HORIZONS} == {1:35,2:25,5:20,10:12,25:8} for source in range(3))
    mode_ok = all({m: sum(row["source_index"] == source and row["mode"] == m for row in schedule) for m in ("teacher_forced","closed_loop")} == {"teacher_forced":60,"closed_loop":40} for source in range(3))
    check("equal_source_schedule", source_counts == [100, 100, 100], source_counts)
    check("exact_horizon_schedule", horizon_ok, "35/25/20/12/8 per source")
    check("exact_mode_schedule", mode_ok, "60/40 per source")
    sampler_ok = True
    for task in tasks:
        a = deterministic_batch(task, 25, 672501, 7, 16)
        b = deterministic_batch(task, 25, 672501, 7, 16)
        sampler_ok &= np.array_equal(a, b) and a.shape == (16, 25)
        sampler_ok &= bool(np.all(np.diff(task.metadata[a, 1], axis=1) == 1))
        sampler_ok &= bool(np.all(task.metadata[a, 0] == task.metadata[a, 0][:, :1]))
    check("deterministic_terminal_safe_sampler", sampler_ok, len(tasks))
    first = initialized_model(672501)
    same = initialized_model(672501)
    other = initialized_model(672502)
    state_first = first.state_dict()
    check("parameter_inventory", parameter_inventory(first)["total"] == policy["expected"]["parameters_per_model"], parameter_inventory(first)["total"])
    check("same_seed_initialization", all(torch.equal(value, same.state_dict()[name]) for name, value in state_first.items()), 672501)
    check("different_seed_initialization", any(not torch.equal(value, other.state_dict()[name]) for name, value in state_first.items()), [672501, 672502])
    before = {name: value.detach().clone() for name, value in state_first.items()}
    finite_losses = []
    h1_equal = True
    for task in tasks:
        batch = deterministic_batch(task, 1, 672501, 0, 2)
        teacher, teacher_diag = rollout_loss(first, task, batch, 1, "teacher_forced")
        closed, closed_diag = rollout_loss(first, task, batch, 1, "closed_loop")
        finite_losses.extend((teacher_diag["loss"], closed_diag["loss"]))
        h1_equal &= torch.equal(teacher.detach(), closed.detach())
    check("all_tasks_both_modes_finite", all(np.isfinite(finite_losses)), finite_losses)
    check("horizon_one_mode_reduction", h1_equal, "teacher_forced == closed_loop")
    longest = []
    for task in tasks:
        batch = deterministic_batch(task, 25, 672501, 0, 1)
        loss, diag = rollout_loss(first, task, batch, 25, "closed_loop")
        longest.append(diag["loss"])
    check("closed_loop_horizon_25_finite", all(np.isfinite(longest)), longest)
    variant_losses = {}
    variant_map = {"primary":"primary","state_only":"state_only","one_step_only":"primary","no_body_adapter":"no_body_adapter","no_task_adapter":"no_task_adapter","no_relations":"no_relations","specialist":"primary"}
    for name, runtime_variant in variant_map.items():
        horizon = 1 if name == "one_step_only" else 2
        batch = deterministic_batch(tasks[0], horizon, 672511, 0, 1)
        loss, diag = rollout_loss(first, tasks[0], batch, horizon, "closed_loop", runtime_variant)
        variant_losses[name] = diag["loss"]
    check("all_neural_variants_finite", all(np.isfinite(list(variant_losses.values()))), variant_losses)
    gradient_batch = deterministic_batch(tasks[2], 2, 672501, 1, 2)
    gradient_loss, _ = rollout_loss(first, tasks[2], gradient_batch, 2, "closed_loop")
    gradient_loss.backward()
    gradients = [parameter.grad for parameter in first.parameters() if parameter.grad is not None]
    check("finite_backward", len(gradients) == policy["expected"]["gradient_parameter_tensors"] and all(torch.isfinite(item).all() for item in gradients), len(gradients))
    check("weights_immutable_after_backward", all(torch.equal(value, first.state_dict()[name]) for name, value in before.items()), "no optimizer")
    panda = tasks[2]
    rows = panda.sequences[1][:4, 0]
    state = torch.as_tensor(np.asarray(panda.carrier[rows, :panda.state_dim]))
    action = torch.as_tensor(np.asarray(panda.carrier[rows, panda.state_dim:panda.state_dim+panda.action_dim]))
    proposal = _dynamic_proposal(panda, state, action)
    stored = torch.as_tensor(np.asarray(np.load(root / "data/round672-development-tensors/panda_contact_push-physics_proposal_next.npy", mmap_mode="r")[rows, :panda.state_dim]))
    check("panda_teacher_proposal_matches_stored", torch.allclose(proposal, stored, atol=1e-7, rtol=0), float(torch.max(torch.abs(proposal-stored))))
    changed = state.clone(); changed[:, 6] += 0.1
    changed_proposal = _dynamic_proposal(panda, changed, action)
    check("panda_dynamic_proposal_depends_on_rollout_state", not torch.equal(proposal, changed_proposal), float(torch.max(torch.abs(proposal-changed_proposal))))
    droid = tasks[1]
    wrapped = torch.tensor([[0.,0.,0.,4*torch.pi, -4*torch.pi, 3*torch.pi,0.]])
    wrapped_proposal = _dynamic_proposal(droid, wrapped, torch.zeros((1,7)))
    check("droid_proposal_wraps_orientation", bool(torch.all(torch.abs(wrapped_proposal[:,3:6]) <= torch.pi)), wrapped_proposal[:,3:6].tolist())
    with tempfile.TemporaryDirectory(prefix="round672-runner-checkpoint-") as td:
        path = Path(td) / "model.safetensors"
        save_file({name:value.detach().contiguous() for name,value in first.state_dict().items()}, str(path))
        clone = initialized_model(1)
        clone.load_state_dict(load_file(str(path)))
        exact = all(torch.equal(value, clone.state_dict()[name]) for name, value in first.state_dict().items())
        checkpoint_sha = _sha(path)
    check("safetensors_round_trip", exact, checkpoint_sha)
    check("zero_optimizer_boundary", policy["expected"]["optimizer_objects_allowed"] == policy["expected"]["optimizer_steps_allowed"] == 0, 0)
    check("protected_and_authority_boundary", not any(policy[key] for key in ("external_seed_committed","targets_created","targets_opened","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")), "closed")
    passed = sum(item["passed"] for item in checks)
    result = {"schema":"worldmodel.round672.training-runner-zero-step-certificate.v1","round":672,"gate":6,"status":"pass" if passed == len(checks) else "fail","policy_sha256":_sha(policy_path),"runner_source_sha256":policy["runner_source"]["sha256"],"rollout_evidence_identity":policy["predecessor"]["evidence_identity"],"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_constructed":False,"optimizer_steps_completed":0,"checkpoint_probe_persisted":False,"training_executed":False,"progress_change_allowed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["runner_preflight_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


"""Independent audit for Round 672 causal rollout semantics."""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.round672_rollout_training_semantics import (
    Round672RolloutSemanticsError,
    audit,
    compile_sequences,
    load_and_validate,
    provenance_trace,
)
from src.variable_scene_reasoning_contract import canonical


def verify(root: Path) -> dict:
    policy_path = root / "specs/round672_gate6_rollout_training_semantics.json"
    certificate_path = root / "data/round-672-rollout-training-semantics.json"
    policy, manifest = load_and_validate(root, policy_path)
    certificate = json.loads(certificate_path.read_text())
    unsigned = dict(certificate)
    receipt = unsigned.pop("rollout_semantics_receipt_id")
    checks: list[dict] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("certificate_receipt", receipt == hashlib.sha256(canonical(unsigned)).hexdigest(), receipt)
    check("preflight_lineage", certificate["preflight_evidence_identity"] == policy["predecessor"]["evidence_identity"], certificate["preflight_evidence_identity"])
    check("manifest_lineage", certificate["manifest_receipt_id"] == manifest["development_tensor_preflight_receipt_id"], certificate["manifest_receipt_id"])
    check("horizon_weights", abs(sum(policy["horizon_weights"].values()) - 1.0) < 1e-12, policy["horizon_weights"])
    check("mode_weights", abs(sum(policy["rollout_modes"].values()) - 1.0) < 1e-12, policy["rollout_modes"])
    check("sequence_total", certificate["total_sequences"] == 170768, certificate["total_sequences"])
    check("transition_use_total", certificate["total_transition_uses_per_mode"] == 1370764, certificate["total_transition_uses_per_mode"])
    tensor_dir = root / "data/round672-development-tensors"
    count_ok = endpoint_ok = True
    for task in manifest["tasks"]:
        sequences = compile_sequences(tensor_dir, task, policy["horizons"])
        for horizon, values in sequences.items():
            count_ok &= len(values) == task["horizon_counts"][str(horizon)]
            endpoint_ok &= values.shape[1] == horizon and bool(np.all(np.diff(values, axis=1) == 1))
    check("all_declared_counts", count_ok, 15)
    check("inclusive_contiguous_sequences", endpoint_ok, 15)
    sample = np.arange(25, dtype=np.int32)
    teacher = provenance_trace("teacher_forced", sample)
    closed = provenance_trace("closed_loop", sample)
    check("teacher_state_provenance", all(row["state_input"].startswith("observed_transition:") for row in teacher), len(teacher))
    check("closed_loop_state_provenance", closed[0]["state_input"] == "observed_transition:0" and all(row["state_input"].startswith("predicted_step:") for row in closed[1:]), len(closed))
    check("declared_action_provenance", all(row["action_input"] == f"observed_transition:{i}" for i, row in enumerate(closed)), len(closed))
    check("targets_loss_only", all(row["target_use"].startswith("loss_only_transition:") for row in teacher + closed), 50)
    check("dynamic_closed_loop_proposal", all(row["physics_state"] == row["state_input"] for row in closed), len(closed))
    check("zero_step_boundary", certificate["optimizer_steps_completed"] == 0 and not certificate["training_executed"] and not certificate["protected_roles_opened"], 0)
    check("authority_closed", not certificate["hardware_dispatch_performed"] and not certificate["deployment_approved"] and not certificate["physical_execution_authorized"], "closed")
    mutation = copy.deepcopy(policy)
    mutation["closed_loop"]["true_intermediate_state_may_enter_input"] = True
    with tempfile.TemporaryDirectory(prefix="round672-rollout-mutation-") as td:
        mutation_path = Path(td) / "policy.json"
        mutation_path.write_bytes(canonical(mutation))
        try:
            load_and_validate(root, mutation_path)
            rejected = False
        except Round672RolloutSemanticsError:
            rejected = True
    check("future_state_mutation_rejected", rejected, "closed-loop true-state injection")
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema":"worldmodel.round672.rollout-training-semantics-evidence.v1","round":672,"gate":6,"status":"pass" if passed == len(checks) else "fail","policy_path":"specs/round672_gate6_rollout_training_semantics.json","policy_sha256":hashlib.sha256(policy_path.read_bytes()).hexdigest(),"certificate_path":"data/round-672-rollout-training-semantics.json","certificate_sha256":hashlib.sha256(certificate_path.read_bytes()).hexdigest(),"certificate_receipt_id":receipt,"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    return evidence

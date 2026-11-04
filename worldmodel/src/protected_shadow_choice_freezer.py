"""Freeze protected Round 670 shadow choices before custodian outcome release."""
from __future__ import annotations

import hashlib
import json
import math
import tempfile
from pathlib import Path
from typing import Any

from .hardware_shadow_proposal import execute as propose
from .hardware_telemetry_contract import canonicalize
from .independent_shadow_supervisor import supervise
from .variable_scene_reasoning_contract import canonical


class ProtectedShadowChoiceFreezerError(ValueError):
    pass


def _receipt(row: dict[str, Any], key: str) -> bool:
    body = dict(row)
    stored = body.pop(key, None)
    return stored == hashlib.sha256(canonical(body)).hexdigest()


def freeze(
    roles: dict[str, Any],
    input_batches_path: Path,
    telemetry_policy: dict[str, Any],
    gate2_path: Path,
    proposal_policy_path: Path,
    calibration_path: Path,
    preregistration_path: Path,
    constraints_path: Path,
    checkpoint_dir: Path,
    gate3_evidence: dict[str, Any],
    supervisor_policy: dict[str, Any],
    choice_output_path: Path,
    *,
    generated_at_utc: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not _receipt(roles, "protected_role_commitment_id") or roles.get("protected_roles_assigned") is not True or roles.get("outcomes_opened") is not False:
        raise ProtectedShadowChoiceFreezerError("protected roles differ or outcomes are open")
    expected_counts = {"calibration":64,"nominal_protected":96,"shift_protected":64,"stress_protected":32}
    if roles.get("role_counts") != expected_counts or any(len(roles.get("roles",{}).get(role,[])) != count for role,count in expected_counts.items()):
        raise ProtectedShadowChoiceFreezerError("protected role population differs")
    if not _receipt(gate3_evidence, "evidence_identity") or gate3_evidence.get("status") != "pass" or gate3_evidence.get("evidence_identity") != supervisor_policy.get("gate3_evidence_identity"):
        raise ProtectedShadowChoiceFreezerError("supervisor evidence differs")
    if not isinstance(generated_at_utc, str) or not generated_at_utc.endswith("Z"):
        raise ProtectedShadowChoiceFreezerError("freeze time must be explicit UTC")

    inputs: dict[str, dict[str, Any]] = {}
    for line in input_batches_path.read_text().splitlines():
        if not line.strip():
            raise ProtectedShadowChoiceFreezerError("empty input batch row")
        shared = canonicalize(json.loads(line), telemetry_policy)
        receipt = shared["shadow_input_receipt_id"]
        if receipt in inputs:
            raise ProtectedShadowChoiceFreezerError("duplicate input receipt")
        inputs[receipt] = shared
    role_of = {receipt: role for role, values in roles["roles"].items() for receipt in values}
    if len(role_of) != 256 or set(inputs) != set(role_of):
        raise ProtectedShadowChoiceFreezerError("input and protected-role populations differ")

    rows = []
    with tempfile.TemporaryDirectory(prefix="worldmodel-round670-freeze-") as directory:
        temporary = Path(directory)
        for role in expected_counts:
            for receipt in roles["roles"][role]:
                shared = inputs[receipt]
                input_path = temporary / "input.json"
                proposal_path = temporary / "proposal.json"
                input_path.write_bytes(canonical(shared))
                proposal = propose(gate2_path, proposal_policy_path, input_path, calibration_path, preregistration_path, constraints_path, checkpoint_dir, proposal_path)
                verdict = supervise(shared, proposal, supervisor_policy)
                if verdict["verdict"] == "shadow_accept":
                    planning_mode = "learned" if proposal["decision_mode"] == "learned_shadow_proposal" else "analytic"
                    hybrid_index = proposal["selected_candidate_index"]
                else:
                    planning_mode = "hold"
                    hybrid_index = -1
                current_distance = math.dist(shared["decision_state"][3:6], shared["goal"])
                rows.append({
                    "schema":"worldmodel.hil-frozen-shadow-choice.v1",
                    "scene_receipt":receipt,
                    "role":role,
                    "current_goal_distance":current_distance,
                    "learned_candidate_index":proposal["learned_candidate_index"],
                    "analytic_candidate_index":proposal["analytic_candidate_index"],
                    "hybrid_candidate_index":hybrid_index,
                    "planning_mode":planning_mode,
                    "supervisor_verdict":verdict["verdict"],
                    "input_receipt_id":receipt,
                    "proposal_receipt_id":proposal["hardware_shadow_proposal_receipt_id"],
                    "supervisor_receipt_id":verdict["independent_supervisor_verdict_receipt_id"],
                    "frozen_before_outcome_release":True,
                })
    choice_output_path.parent.mkdir(parents=True, exist_ok=True)
    choice_output_path.write_bytes(b"".join(canonical(row)+b"\n" for row in rows))
    manifest = {
        "schema":"worldmodel.hil-frozen-shadow-choice-manifest.v1",
        "artifact_path":choice_output_path.name,
        "artifact_bytes":choice_output_path.stat().st_size,
        "artifact_sha256":hashlib.sha256(choice_output_path.read_bytes()).hexdigest(),
        "row_count":len(rows),
        "protected_role_commitment_id":roles["protected_role_commitment_id"],
        "choices_frozen":True,
        "outcomes_released":False,
        "generated_at_utc":generated_at_utc,
    }
    manifest["frozen_choices_receipt_id"] = hashlib.sha256(canonical(manifest)).hexdigest()
    return manifest, rows


__all__ = ["ProtectedShadowChoiceFreezerError", "freeze"]

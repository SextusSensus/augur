"""Fail-closed one-session quarantine around source-only topology selection."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Mapping, Sequence

from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .support_stability import select_parameters


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _parameters(selection: Mapping) -> dict:
    values = dict(selection["coordinate_scales"])
    values["connectivity_radius"] = selection["connectivity_radius"]
    values["support_radius"] = selection["support_radius"]
    return values


def _agreement(selection: Mapping, reference: Mapping, tolerance: float) -> tuple[bool, dict, float]:
    selected = _parameters(selection)
    frozen = _parameters(reference)
    reference_equivalent_support_radius = selected["support_radius"] * (selection["source_records"] / reference["source_records"]) ** 0.25
    selected["support_radius"] = reference_equivalent_support_radius
    changes = {name: abs(selected[name] - frozen[name]) / frozen[name] for name in frozen}
    topology_equal = selection["selected_plateau"]["components"] == reference["selected_plateau"]["components"]
    return topology_equal and max(changes.values()) <= tolerance, changes, reference_equivalent_support_radius


def select_with_consensus(
    reference_selection: Mapping,
    current_source_rows: Sequence[Mapping],
    current_source_sha256: str,
    radius_grid: Sequence[float],
    *,
    relative_parameter_tolerance: float = 0.25,
) -> dict:
    if not isinstance(reference_selection, Mapping) or reference_selection.get("schema_version") != "worldmodel-source-only-topology-stability/1.0" or reference_selection.get("selection_id") != _identity(reference_selection, "selection_id"):
        raise ContractValidationError("consensus reference selection is invalid")
    if not _hex(current_source_sha256, 64) or hashlib.sha256(canonical(current_source_rows)).hexdigest() != current_source_sha256:
        raise ContractValidationError("consensus current source identity differs")
    if not isinstance(relative_parameter_tolerance, (int, float)) or isinstance(relative_parameter_tolerance, bool) or not 0.0 < relative_parameter_tolerance < 1.0:
        raise ContractValidationError("consensus tolerance is invalid")
    sessions = defaultdict(list)
    for row in current_source_rows:
        sessions[row["session_id"]].append(row)
    if len(sessions) != 4:
        raise ContractValidationError("consensus selector requires exactly four source sessions")

    attempts = []
    full_selection = None
    try:
        full_selection = select_parameters(
            current_source_rows, current_source_sha256, radius_grid,
            minimum_neighbors=reference_selection["minimum_neighbors"], minimum_sessions=4,
        )
        agrees, changes, equivalent_radius = _agreement(full_selection, reference_selection, relative_parameter_tolerance)
        attempts.append({"excluded_session": None, "selection_succeeded": True, "reference_agreement": agrees, "relative_parameter_changes": changes, "reference_equivalent_support_radius": equivalent_radius, "failure_reason": None})
    except ContractValidationError as exc:
        attempts.append({"excluded_session": None, "selection_succeeded": False, "reference_agreement": False, "relative_parameter_changes": None, "reference_equivalent_support_radius": None, "failure_reason": str(exc)})

    exclusion_candidates = []
    for excluded in sorted(sessions):
        retained = [row for session, members in sessions.items() if session != excluded for row in members]
        retained_sha = hashlib.sha256(canonical(retained)).hexdigest()
        try:
            selection = select_parameters(
                retained, retained_sha, radius_grid,
                minimum_neighbors=reference_selection["minimum_neighbors"], minimum_sessions=3,
            )
            agrees, changes, equivalent_radius = _agreement(selection, reference_selection, relative_parameter_tolerance)
            attempts.append({"excluded_session": excluded, "selection_succeeded": True, "reference_agreement": agrees, "relative_parameter_changes": changes, "reference_equivalent_support_radius": equivalent_radius, "failure_reason": None})
            if agrees:
                exclusion_candidates.append((excluded, selection, retained, retained_sha, equivalent_radius))
        except ContractValidationError as exc:
            attempts.append({"excluded_session": excluded, "selection_succeeded": False, "reference_agreement": False, "relative_parameter_changes": None, "reference_equivalent_support_radius": None, "failure_reason": str(exc)})

    full_agrees = attempts[0]["reference_agreement"]
    if full_agrees:
        quarantined = None
        selected = full_selection
        retained_rows = list(current_source_rows)
        retained_sha = current_source_sha256
        reference_equivalent_radius = selected["support_radius"]
        decision = "retain_all_reference_agreement"
    elif len(exclusion_candidates) == 1:
        quarantined, selected, retained_rows, retained_sha, reference_equivalent_radius = exclusion_candidates[0]
        decision = "quarantine_unique_restoring_session"
    else:
        raise ContractValidationError("session consensus is ambiguous; fail closed")

    result = {
        "schema_version": "worldmodel-session-consensus-topology-selection/1.0",
        "reference_selection_id": reference_selection["selection_id"],
        "current_source_sha256": current_source_sha256,
        "relative_parameter_tolerance": float(relative_parameter_tolerance),
        "attempts": attempts,
        "decision": decision,
        "quarantined_session": quarantined,
        "quarantined_sessions": 0 if quarantined is None else 1,
        "retained_source_sha256": retained_sha,
        "retained_records": len(retained_rows),
        "selected_parameters": {
            "coordinate_scales": selected["coordinate_scales"],
            "connectivity_radius": selected["connectivity_radius"],
            "support_radius": reference_equivalent_radius,
            "operational_support_radius": selected["support_radius"],
            "support_radius_comparison": "four_dimensional_reference_sample_equivalent",
            "minimum_neighbors": selected["minimum_neighbors"],
            "components": selected["selected_plateau"]["components"],
            "selection_id": selected["selection_id"],
        },
        "query_records_read": 0,
        "target_labels_read": 0,
        "authority": {"runtime_active": False, "activation_authorized": False, "command_executed": False, "hardware_approved": False},
    }
    result["consensus_id"] = _identity(result, "consensus_id")
    return result


def activate(*_):
    raise ContractValidationError("session consensus cannot authorize activation")


__all__ = ["activate", "select_with_consensus"]

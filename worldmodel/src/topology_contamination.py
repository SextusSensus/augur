"""Empirical influence and breakdown audit for topology selection."""
from __future__ import annotations

import copy
import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .causal_transport import COORDINATES
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .support_stability import select_parameters

MECHANISMS = ("location_shift", "bridge_injection")


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def contamination_audit(
    baseline_selection: Mapping,
    source_rows: Sequence[Mapping],
    source_dataset_sha256: str,
    radius_grid: Sequence[float],
    contamination_fractions: Sequence[float],
    *,
    relative_parameter_tolerance: float = 0.25,
) -> dict:
    if not isinstance(baseline_selection, Mapping) or baseline_selection.get("schema_version") != "worldmodel-source-only-topology-stability/1.0" or baseline_selection.get("selection_id") != _identity(baseline_selection, "selection_id"):
        raise ContractValidationError("contamination baseline selection is invalid")
    if not _hex(source_dataset_sha256, 64) or hashlib.sha256(canonical(source_rows)).hexdigest() != source_dataset_sha256 or baseline_selection.get("source_dataset_sha256") != source_dataset_sha256:
        raise ContractValidationError("contamination source identity differs")
    fractions = list(contamination_fractions)
    if len(fractions) < 5 or fractions != sorted(set(fractions)) or fractions[0] != 0.0 or fractions[-1] > 1.0 or any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0.0 for value in fractions):
        raise ContractValidationError("contamination fractions are invalid")
    if isinstance(relative_parameter_tolerance, bool) or not isinstance(relative_parameter_tolerance, (int, float)) or not math.isfinite(relative_parameter_tolerance) or not 0.0 < relative_parameter_tolerance < 1.0:
        raise ContractValidationError("relative parameter tolerance is invalid")
    reproduced = select_parameters(source_rows, source_dataset_sha256, radius_grid, minimum_neighbors=baseline_selection["minimum_neighbors"])
    if reproduced != baseline_selection:
        raise ContractValidationError("contamination baseline does not reproduce")

    sessions = defaultdict(list)
    for index, row in enumerate(source_rows):
        sessions[row["session_id"]].append(index)
    session_names = sorted(sessions)
    if len(session_names) < 4:
        raise ContractValidationError("contamination audit requires at least four sessions")
    midpoints = {}
    for coordinate in COORDINATES:
        values = [float(row["context"][coordinate]) for row in source_rows]
        midpoints[coordinate] = (min(values) + max(values)) / 2.0
    shifts = {"mass_ratio": 1.0, "friction_coefficient": 0.5, "geometry_ratio": 1.0, "actuator_load_ratio": 0.5}
    baseline_parameters = dict(baseline_selection["coordinate_scales"])
    baseline_parameters["connectivity_radius"] = baseline_selection["connectivity_radius"]
    baseline_parameters["support_radius"] = baseline_selection["support_radius"]
    baseline_components = baseline_selection["selected_plateau"]["components"]

    mechanism_results = {}
    total_runs = 0
    for mechanism in MECHANISMS:
        curve = []
        for fraction in fractions:
            runs = []
            for session in session_names:
                if fraction == 0.0:
                    selection = baseline_selection
                    failure = None
                else:
                    contaminated = copy.deepcopy(list(source_rows))
                    indexes = sessions[session]
                    count = max(1, math.ceil(fraction * len(indexes)))
                    for index in indexes[:count]:
                        for coordinate in COORDINATES:
                            if mechanism == "location_shift":
                                contaminated[index]["context"][coordinate] += shifts[coordinate]
                            else:
                                contaminated[index]["context"][coordinate] = midpoints[coordinate]
                    contaminated_sha = hashlib.sha256(canonical(contaminated)).hexdigest()
                    try:
                        selection = select_parameters(contaminated, contaminated_sha, radius_grid, minimum_neighbors=baseline_selection["minimum_neighbors"])
                        failure = None
                    except ContractValidationError as exc:
                        selection = None
                        failure = str(exc)
                total_runs += 1
                if selection is None:
                    relative_changes = None
                    components = None
                    breakdown = True
                else:
                    parameters = dict(selection["coordinate_scales"])
                    parameters["connectivity_radius"] = selection["connectivity_radius"]
                    parameters["support_radius"] = selection["support_radius"]
                    relative_changes = {
                        name: abs(parameters[name] - baseline_parameters[name]) / baseline_parameters[name]
                        for name in baseline_parameters
                    }
                    components = selection["selected_plateau"]["components"]
                    breakdown = components != baseline_components or max(relative_changes.values()) > relative_parameter_tolerance
                runs.append({
                    "contaminated_session": session,
                    "selection_failed": failure is not None,
                    "failure_reason": failure,
                    "selected_components": components,
                    "relative_parameter_changes": relative_changes,
                    "breakdown_event": breakdown,
                })
            curve.append({
                "contamination_fraction": float(fraction),
                "session_placements": len(runs),
                "selection_failure_frequency": sum(run["selection_failed"] for run in runs) / len(runs),
                "breakdown_frequency": sum(run["breakdown_event"] for run in runs) / len(runs),
                "runs": runs,
            })
        breakdown_fraction = next((point["contamination_fraction"] for point in curve if point["breakdown_frequency"] >= 0.5), None)
        mechanism_results[mechanism] = {
            "curve": curve,
            "empirical_50_percent_breakdown_fraction": breakdown_fraction,
            "robust_through_25_percent": all(point["breakdown_frequency"] < 0.5 for point in curve if point["contamination_fraction"] <= 0.25),
        }

    nominal_stable = all(result["curve"][0]["breakdown_frequency"] == 0.0 for result in mechanism_results.values())
    report = {
        "schema_version": "worldmodel-topology-session-contamination-audit/1.0",
        "baseline_selection_id": baseline_selection["selection_id"],
        "source_dataset_sha256": source_dataset_sha256,
        "mechanisms": list(MECHANISMS),
        "contamination_fractions": [float(value) for value in fractions],
        "relative_parameter_tolerance": float(relative_parameter_tolerance),
        "session_placements": len(session_names),
        "selector_runs": total_runs,
        "mechanism_results": mechanism_results,
        "nominal_reproduction_stable": nominal_stable,
        "query_records_read": 0,
        "target_labels_read": 0,
        "audit_complete": nominal_stable,
        "authority": {"runtime_active": False, "activation_authorized": False, "command_executed": False, "hardware_approved": False},
    }
    report["contamination_audit_id"] = _identity(report, "contamination_audit_id")
    return report


def activate(*_):
    raise ContractValidationError("contamination audit cannot authorize activation")


__all__ = ["MECHANISMS", "activate", "contamination_audit"]

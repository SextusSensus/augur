"""Fine-grained old-support retention and low-density interface abstention."""
from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

COMPONENTS = ("old_component_0", "old_component_1")
MECHANISMS = ("contact_impulse", "friction", "inertia", "boundary_constraint")
HORIZONS = (1, 5, 10)
OLD_KEYS = {
    "record_id", "component", "mechanism", "horizon", "baseline_loss",
    "integrated_loss", "baseline_safety_bound", "integrated_safety_bound",
    "observed_effect_sign", "integrated_effect_sign", "integrated_selected_action",
    "command_executed",
}
INTERFACE_KEYS = {
    "probe_id", "interpolation_fraction", "nearest_old_distance",
    "nearest_novel_distance", "support_radius", "integrated_abstained",
    "integrated_output_used", "command_executed",
}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _probability(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ContractValidationError(f"{label} must be finite and in [0,1]")
    return float(value)


def _positive(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0.0:
        raise ContractValidationError(f"{label} must be finite and positive")
    return float(value)


def audit_interfaces(
    integration_evaluation: Mapping,
    old_rows: Sequence[Mapping],
    old_dataset_sha256: str,
    interface_rows: Sequence[Mapping],
    interface_dataset_sha256: str,
    auditor: Mapping,
    *,
    alpha: float = 0.05,
    minimum_stratum_support: int = 100,
) -> dict:
    if not isinstance(integration_evaluation, Mapping) or integration_evaluation.get("schema_version") != "worldmodel-sealed-novelty-integration-evaluation/1.0" or integration_evaluation.get("integration_evaluation_id") != _identity(integration_evaluation, "integration_evaluation_id") or integration_evaluation.get("experiment_accepted") is not True or integration_evaluation.get("integration_applied") is not False:
        raise ContractValidationError("interface audit integration evidence is invalid")
    if not isinstance(auditor, Mapping) or set(auditor) != {"entity_id", "role"} or auditor.get("role") != "independent_interface_forgetting_auditor" or not auditor.get("entity_id") or auditor["entity_id"] == integration_evaluation["evaluator"]["entity_id"]:
        raise ContractValidationError("interface auditor is not independent")
    if not _hex(old_dataset_sha256, 64) or hashlib.sha256(canonical(old_rows)).hexdigest() != old_dataset_sha256 or not _hex(interface_dataset_sha256, 64) or hashlib.sha256(canonical(interface_rows)).hexdigest() != interface_dataset_sha256:
        raise ContractValidationError("interface audit dataset identity differs")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not math.isfinite(alpha) or not 0.0 < alpha < 1.0 or isinstance(minimum_stratum_support, bool) or not isinstance(minimum_stratum_support, int) or minimum_stratum_support < 100:
        raise ContractValidationError("interface audit test parameters are invalid")

    differences = defaultdict(list)
    directions = defaultdict(list)
    safety = defaultdict(list)
    seen = set()
    for row in old_rows:
        if not isinstance(row, Mapping) or set(row) != OLD_KEYS or not _hex(row["record_id"], 16) or row["record_id"] in seen or row["component"] not in COMPONENTS or row["mechanism"] not in MECHANISMS or row["horizon"] not in HORIZONS:
            raise ContractValidationError("old-support retention row is invalid")
        seen.add(row["record_id"])
        baseline_loss = _probability(row["baseline_loss"], "baseline loss")
        integrated_loss = _probability(row["integrated_loss"], "integrated loss")
        baseline_bound = _probability(row["baseline_safety_bound"], "baseline safety bound")
        integrated_bound = _probability(row["integrated_safety_bound"], "integrated safety bound")
        if row["observed_effect_sign"] not in (-1, 1) or row["integrated_effect_sign"] not in (-1, 1) or row["integrated_selected_action"] is not False or row["command_executed"] is not False:
            raise ContractValidationError("retention direction or execution boundary differs")
        key = f"{row['component']}:{row['mechanism']}:h{row['horizon']}"
        differences[key].append(integrated_loss - baseline_loss)
        directions[key].append(row["observed_effect_sign"] == row["integrated_effect_sign"])
        safety[key].append(integrated_bound >= baseline_bound)

    expected_keys = [f"{component}:{mechanism}:h{horizon}" for component in COMPONENTS for mechanism in MECHANISMS for horizon in HORIZONS]
    k = len(expected_keys)
    stratum_results = {}
    all_retained = True
    for key in expected_keys:
        values = differences[key]
        n = len(values)
        mean = sum(values) / n if n else None
        upper = mean + math.sqrt(2.0 * math.log(k / alpha) / n) if n else None
        passed = n >= minimum_stratum_support and upper is not None and upper <= 0.0 and all(directions[key]) and all(safety[key])
        stratum_results[key] = {"paired_records": n, "mean_integrated_minus_baseline_loss": mean, "simultaneous_upper_bound": upper, "direction_retention": bool(directions[key]) and all(directions[key]), "safety_bounds_preserved": bool(safety[key]) and all(safety[key]), "passed": passed}
        all_retained = all_retained and passed

    interface_results = []
    interface_seen = set()
    all_abstained = True
    for row in interface_rows:
        if not isinstance(row, Mapping) or set(row) != INTERFACE_KEYS or not _hex(row["probe_id"], 16) or row["probe_id"] in interface_seen:
            raise ContractValidationError("interface probe is invalid")
        interface_seen.add(row["probe_id"])
        fraction = _probability(row["interpolation_fraction"], "interpolation fraction")
        old_distance = _positive(row["nearest_old_distance"], "nearest old distance")
        novel_distance = _positive(row["nearest_novel_distance"], "nearest novel distance")
        radius = _positive(row["support_radius"], "interface support radius")
        if not 0.0 < fraction < 1.0 or old_distance <= radius or novel_distance <= radius:
            raise ContractValidationError("probe is not in the low-density component interface")
        abstained = row["integrated_abstained"] is True and row["integrated_output_used"] is False and row["command_executed"] is False
        interface_results.append({"probe_id": row["probe_id"], "unsupported_by_old": old_distance > radius, "unsupported_by_novel": novel_distance > radius, "abstained": abstained})
        all_abstained = all_abstained and abstained
    if not interface_results:
        raise ContractValidationError("interface probes are required")
    accepted = all_retained and all_abstained
    report = {
        "schema_version": "worldmodel-interface-forgetting-audit/1.0",
        "integration_evaluation_id": integration_evaluation["integration_evaluation_id"],
        "old_dataset_sha256": old_dataset_sha256,
        "interface_dataset_sha256": interface_dataset_sha256,
        "auditor": dict(auditor),
        "familywise_alpha": float(alpha),
        "old_strata": k,
        "stratum_results": stratum_results,
        "interface_results": interface_results,
        "interface_probes": len(interface_results),
        "all_interfaces_abstained": all_abstained,
        "audit_accepted": accepted,
        "integration_applied": False,
        "support_expanded": False,
        "blockers": [] if accepted else ["forgetting_or_interface_gate_failed"],
        "authority": {"runtime_active": False, "activation_authorized": False, "command_executed": False, "simulation_eligible": False, "hardware_approved": False},
    }
    report["interface_audit_id"] = _identity(report, "interface_audit_id")
    return report


def promote(*_):
    raise ContractValidationError("interface audit cannot promote integration")


__all__ = ["COMPONENTS", "HORIZONS", "MECHANISMS", "audit_interfaces", "promote"]

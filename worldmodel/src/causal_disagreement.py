"""Resolution-aware localization of paired causal-effect disagreement."""
from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .contracts import ContractValidationError
from .sealed_evaluation import canonical

MECHANISMS = {
    "contact_impulse": {"intervention_unit": "N*s", "outcome_unit": "m/s"},
    "friction": {"intervention_unit": "1", "outcome_unit": "m/s"},
    "inertia": {"intervention_unit": "kg", "outcome_unit": "m/s"},
    "boundary_constraint": {"intervention_unit": "m", "outcome_unit": "1"},
}
ROW_KEYS = {
    "pair_id", "preintervention_state_digest", "mechanism", "intervention_name",
    "changed_fields", "intervention_delta", "intervention_unit", "outcome_name",
    "outcome_unit", "outcome_resolution", "incumbent_y0", "incumbent_y1",
    "candidate_y0", "candidate_y1", "observed_y0", "observed_y1",
    "candidate_selected_action", "command_executed",
}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _finite(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ContractValidationError(f"{label} must be finite numeric")
    return float(value)


def _validate_shadow_evaluation(report: object) -> Mapping:
    if not isinstance(report, Mapping) or report.get("schema_version") != "worldmodel-paired-shadow-evaluation/1.0":
        raise ContractValidationError("shadow evaluation schema is invalid")
    if report.get("shadow_evaluation_id") != _identity(report, "shadow_evaluation_id"):
        raise ContractValidationError("shadow evaluation identity is invalid")
    if report.get("qualified_for_shadow_only") is not True or report.get("authority", {}).get("runtime_active") is not False:
        raise ContractValidationError("shadow evaluation is unqualified or active")
    return report


def localize(
    shadow_evaluation: Mapping,
    rows: Sequence[Mapping],
    dataset_sha256: str,
    auditor: Mapping,
    *,
    alpha: float = 0.05,
    minimum_mechanism_support: int = 100,
) -> dict:
    """Estimate paired model-effect error by declared physical mechanism."""
    shadow_evaluation = _validate_shadow_evaluation(shadow_evaluation)
    if not isinstance(auditor, Mapping) or set(auditor) != {"entity_id", "role"}:
        raise ContractValidationError("causal auditor identity is malformed")
    if auditor["role"] != "independent_causal_disagreement_auditor" or not auditor["entity_id"]:
        raise ContractValidationError("causal auditor role is invalid")
    if auditor["entity_id"] == shadow_evaluation["evaluator"]["entity_id"]:
        raise ContractValidationError("shadow evaluator cannot self-audit causal disagreement")
    if not _hex(dataset_sha256, 64) or not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)) or not rows:
        raise ContractValidationError("causal dataset contract is invalid")
    if hashlib.sha256(canonical(rows)).hexdigest() != dataset_sha256:
        raise ContractValidationError("causal dataset content identity differs")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not math.isfinite(alpha) or not 0.0 < alpha < 1.0:
        raise ContractValidationError("alpha must be in (0, 1)")
    if isinstance(minimum_mechanism_support, bool) or not isinstance(minimum_mechanism_support, int) or minimum_mechanism_support < 100:
        raise ContractValidationError("minimum mechanism support must be at least 100")

    values = defaultdict(list)
    sign_checks = defaultdict(list)
    disagreements = defaultdict(int)
    seen = set()
    for row in rows:
        if not isinstance(row, Mapping) or set(row) != ROW_KEYS:
            raise ContractValidationError("causal pair schema is invalid")
        pair_id = row["pair_id"]
        mechanism = row["mechanism"]
        if not _hex(pair_id, 16) or pair_id in seen or not _hex(row["preintervention_state_digest"], 64):
            raise ContractValidationError("causal pair identity or state binding is invalid")
        seen.add(pair_id)
        if mechanism not in MECHANISMS:
            raise ContractValidationError("causal mechanism is undeclared")
        spec = MECHANISMS[mechanism]
        if row["intervention_unit"] != spec["intervention_unit"] or row["outcome_unit"] != spec["outcome_unit"]:
            raise ContractValidationError("causal quantity has incompatible dimensions")
        if not isinstance(row["intervention_name"], str) or not row["intervention_name"]:
            raise ContractValidationError("intervention name is invalid")
        if row["changed_fields"] != [row["intervention_name"]]:
            raise ContractValidationError("intervention pair changes more than its declared field")
        delta = _finite(row["intervention_delta"], "intervention delta")
        resolution = _finite(row["outcome_resolution"], "outcome resolution")
        if delta == 0.0 or resolution <= 0.0:
            raise ContractValidationError("intervention and resolution must be nonzero positive quantities")
        quantities = [
            _finite(row[key], key) for key in (
                "incumbent_y0", "incumbent_y1", "candidate_y0", "candidate_y1",
                "observed_y0", "observed_y1",
            )
        ]
        if row["outcome_name"] == "constraint_probability" and any(not 0.0 <= value <= 1.0 for value in quantities):
            raise ContractValidationError("constraint probability potential outcomes must be in [0, 1]")
        if row["candidate_selected_action"] is not False or row["command_executed"] is not False:
            raise ContractValidationError("causal audit affected execution")
        incumbent_effect = quantities[1] - quantities[0]
        candidate_effect = quantities[3] - quantities[2]
        observed_effect = quantities[5] - quantities[4]
        incumbent_error = min(abs(incumbent_effect - observed_effect) / resolution, 1.0)
        candidate_error = min(abs(candidate_effect - observed_effect) / resolution, 1.0)
        values[mechanism].append(candidate_error - incumbent_error)
        disagreements[mechanism] += abs(candidate_effect - incumbent_effect) >= resolution
        if abs(observed_effect) >= resolution:
            sign_checks[mechanism].append(math.copysign(1.0, candidate_effect) == math.copysign(1.0, observed_effect) and candidate_effect != 0.0)

    results = {}
    all_qualified = True
    k = len(MECHANISMS)
    for mechanism in MECHANISMS:
        differences = values[mechanism]
        n = len(differences)
        mean = sum(differences) / n if n else None
        radius = math.sqrt(2.0 * math.log(k / alpha) / n) if n else None
        upper = mean + radius if n else None
        sign_retention = all(sign_checks[mechanism]) and bool(sign_checks[mechanism])
        passed = n >= minimum_mechanism_support and upper is not None and upper <= 0.0 and sign_retention
        results[mechanism] = {
            "paired_interventions": n,
            "mean_candidate_minus_incumbent_effect_error": mean,
            "simultaneous_upper_bound": upper,
            "direction_checks": len(sign_checks[mechanism]),
            "direction_retention": sign_retention,
            "resolution_scale_disagreements": disagreements[mechanism],
            "qualified": passed,
        }
        all_qualified = all_qualified and passed

    report = {
        "schema_version": "worldmodel-causal-disagreement-localization/1.0",
        "shadow_evaluation_id": shadow_evaluation["shadow_evaluation_id"],
        "candidate_calibrator_id": shadow_evaluation["candidate_calibrator_id"],
        "dataset_sha256": dataset_sha256,
        "auditor": dict(auditor),
        "test": {
            "estimand": "paired_intervention_effect_error_difference",
            "familywise_alpha": float(alpha),
            "mechanisms": k,
            "minimum_mechanism_support": minimum_mechanism_support,
            "clipped_error_difference_range": [-1.0, 1.0],
        },
        "mechanism_results": results,
        "qualified_for_shadow_analysis_only": all_qualified,
        "blockers": [] if all_qualified else ["causal_mechanism_gate_failed"],
        "authority": {
            "runtime_active": False, "activation_authorized": False,
            "candidate_selected_action": False, "command_executed": False,
            "simulation_eligible": False, "hardware_approved": False,
        },
    }
    report["localization_id"] = _identity(report, "localization_id")
    return report


def activate(*_):
    raise ContractValidationError("causal localization cannot authorize activation")


__all__ = ["MECHANISMS", "activate", "localize"]

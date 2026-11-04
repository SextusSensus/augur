"""Held-context causal transport with explicit physical support envelopes."""
from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .causal_disagreement import MECHANISMS
from .contracts import ContractValidationError
from .sealed_evaluation import canonical

COORDINATES = ("mass_ratio", "friction_coefficient", "geometry_ratio", "actuator_load_ratio")
DOMAINS = ("robot", "virtual")
ROW_KEYS = {
    "target_context_id", "embodiment_family", "domain", "held_out_context",
    "mechanism", "context", "outcome_unit", "outcome_resolution",
    "candidate_effect", "observed_effect", "candidate_selected_action",
    "command_executed",
}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _finite(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ContractValidationError(f"{label} must be finite numeric")
    return float(value)


def _validate_localization(report: object) -> Mapping:
    if not isinstance(report, Mapping) or report.get("schema_version") != "worldmodel-causal-disagreement-localization/1.0":
        raise ContractValidationError("causal localization schema is invalid")
    if report.get("localization_id") != _identity(report, "localization_id"):
        raise ContractValidationError("causal localization identity is invalid")
    if report.get("qualified_for_shadow_analysis_only") is not True or report.get("authority", {}).get("runtime_active") is not False:
        raise ContractValidationError("causal localization is unqualified or active")
    return report


def _validate_source(source: object, localization_id: str) -> dict:
    required = {"schema_version", "localization_id", "source_context_ids", "support_envelope", "source_contract_id"}
    if not isinstance(source, Mapping) or set(source) != required:
        raise ContractValidationError("source transport contract fields differ")
    if source.get("schema_version") != "worldmodel-causal-transport-source/1.0" or source.get("localization_id") != localization_id:
        raise ContractValidationError("source transport lineage differs")
    if source.get("source_contract_id") != _identity(source, "source_contract_id"):
        raise ContractValidationError("source transport identity differs")
    ids = source["source_context_ids"]
    if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids) or not all(_hex(value, 16) for value in ids):
        raise ContractValidationError("source context identities are invalid")
    envelope = source["support_envelope"]
    if not isinstance(envelope, Mapping) or set(envelope) != set(COORDINATES):
        raise ContractValidationError("transport support envelope fields differ")
    for coordinate in COORDINATES:
        interval = envelope[coordinate]
        if not isinstance(interval, list) or len(interval) != 2:
            raise ContractValidationError("transport support interval is invalid")
        lower = _finite(interval[0], f"{coordinate} lower")
        upper = _finite(interval[1], f"{coordinate} upper")
        if lower < 0.0 or lower >= upper:
            raise ContractValidationError("transport support interval is unordered")
    return dict(source)


def make_source_contract(localization: Mapping, source_context_ids: list[str], support_envelope: Mapping) -> dict:
    localization = _validate_localization(localization)
    source = {
        "schema_version": "worldmodel-causal-transport-source/1.0",
        "localization_id": localization["localization_id"],
        "source_context_ids": list(source_context_ids),
        "support_envelope": dict(support_envelope),
    }
    source["source_contract_id"] = _identity(source, "source_contract_id")
    return _validate_source(source, localization["localization_id"])


def evaluate_transport(
    localization: Mapping,
    source_contract: Mapping,
    rows: Sequence[Mapping],
    dataset_sha256: str,
    evaluator: Mapping,
    *,
    alpha: float = 0.05,
    maximum_error_bound: float = 0.20,
    minimum_stratum_support: int = 100,
) -> dict:
    localization = _validate_localization(localization)
    source = _validate_source(source_contract, localization["localization_id"])
    if not isinstance(evaluator, Mapping) or set(evaluator) != {"entity_id", "role"}:
        raise ContractValidationError("transport evaluator identity is malformed")
    if evaluator["role"] != "independent_causal_transport_evaluator" or not evaluator["entity_id"]:
        raise ContractValidationError("transport evaluator role is invalid")
    if evaluator["entity_id"] == localization["auditor"]["entity_id"]:
        raise ContractValidationError("causal auditor cannot self-evaluate transport")
    if not _hex(dataset_sha256, 64) or not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)) or not rows:
        raise ContractValidationError("transport dataset contract is invalid")
    if hashlib.sha256(canonical(rows)).hexdigest() != dataset_sha256:
        raise ContractValidationError("transport dataset content identity differs")
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not math.isfinite(alpha) or not 0.0 < alpha < 1.0:
        raise ContractValidationError("transport alpha is invalid")
    if isinstance(maximum_error_bound, bool) or not isinstance(maximum_error_bound, (int, float)) or not math.isfinite(maximum_error_bound) or not 0.0 < maximum_error_bound < 1.0:
        raise ContractValidationError("transport error bound is invalid")
    if isinstance(minimum_stratum_support, bool) or not isinstance(minimum_stratum_support, int) or minimum_stratum_support < 100:
        raise ContractValidationError("minimum transport support must be at least 100")

    errors = defaultdict(list)
    directions = defaultdict(list)
    families = defaultdict(set)
    seen = set()
    out_of_support = []
    source_ids = set(source["source_context_ids"])
    for row in rows:
        if not isinstance(row, Mapping) or set(row) != ROW_KEYS:
            raise ContractValidationError("transport row schema is invalid")
        context_id = row["target_context_id"]
        if not _hex(context_id, 16) or context_id in seen or context_id in source_ids or row["held_out_context"] is not True:
            raise ContractValidationError("target context is not uniquely held out")
        seen.add(context_id)
        mechanism = row["mechanism"]
        domain = row["domain"]
        if mechanism not in MECHANISMS or domain not in DOMAINS:
            raise ContractValidationError("transport mechanism or domain is undeclared")
        if not isinstance(row["embodiment_family"], str) or not row["embodiment_family"]:
            raise ContractValidationError("embodiment family is invalid")
        if row["outcome_unit"] != MECHANISMS[mechanism]["outcome_unit"]:
            raise ContractValidationError("transport outcome dimension differs")
        context = row["context"]
        if not isinstance(context, Mapping) or set(context) != set(COORDINATES):
            raise ContractValidationError("transport context coordinates differ")
        supported = True
        for coordinate in COORDINATES:
            value = _finite(context[coordinate], coordinate)
            lower, upper = source["support_envelope"][coordinate]
            supported = supported and lower <= value <= upper
        resolution = _finite(row["outcome_resolution"], "outcome resolution")
        candidate_effect = _finite(row["candidate_effect"], "candidate effect")
        observed_effect = _finite(row["observed_effect"], "observed effect")
        if resolution <= 0.0:
            raise ContractValidationError("transport resolution must be positive")
        if row["candidate_selected_action"] is not False or row["command_executed"] is not False:
            raise ContractValidationError("transport evaluation affected execution")
        if not supported:
            out_of_support.append(context_id)
            continue
        stratum = f"{mechanism}:{domain}"
        errors[stratum].append(min(abs(candidate_effect - observed_effect) / resolution, 1.0))
        if abs(observed_effect) >= resolution:
            directions[stratum].append(candidate_effect != 0.0 and math.copysign(1.0, candidate_effect) == math.copysign(1.0, observed_effect))
        families[domain].add(row["embodiment_family"])

    k = len(MECHANISMS) * len(DOMAINS)
    strata = {}
    all_strata = True
    for mechanism in MECHANISMS:
        for domain in DOMAINS:
            key = f"{mechanism}:{domain}"
            values = errors[key]
            n = len(values)
            mean = sum(values) / n if n else None
            radius = math.sqrt(math.log(k / alpha) / (2.0 * n)) if n else None
            upper = mean + radius if n else None
            direction_retention = bool(directions[key]) and all(directions[key])
            passed = n >= minimum_stratum_support and upper is not None and upper <= maximum_error_bound and direction_retention
            strata[key] = {
                "held_out_contexts": n,
                "mean_resolution_normalized_error": mean,
                "simultaneous_upper_error_bound": upper,
                "direction_retention": direction_retention,
                "qualified": passed,
            }
            all_strata = all_strata and passed
    family_coverage = all(len(families[domain]) >= 2 for domain in DOMAINS)
    qualified = all_strata and family_coverage and not out_of_support
    report = {
        "schema_version": "worldmodel-support-aware-causal-transport/1.0",
        "localization_id": localization["localization_id"],
        "source_contract_id": source["source_contract_id"],
        "dataset_sha256": dataset_sha256,
        "evaluator": dict(evaluator),
        "test": {
            "familywise_alpha": float(alpha), "maximum_error_bound": float(maximum_error_bound),
            "minimum_stratum_support": minimum_stratum_support, "strata": k,
        },
        "stratum_results": strata,
        "embodiment_families_by_domain": {domain: sorted(families[domain]) for domain in DOMAINS},
        "out_of_support_context_ids": out_of_support,
        "abstained_out_of_support": bool(out_of_support),
        "qualified_for_supported_shadow_transport_only": qualified,
        "blockers": [] if qualified else (["out_of_support"] if out_of_support else ["transport_gate_failed"]),
        "authority": {
            "runtime_active": False, "activation_authorized": False,
            "candidate_selected_action": False, "command_executed": False,
            "simulation_eligible": False, "hardware_approved": False,
        },
    }
    report["transport_id"] = _identity(report, "transport_id")
    return report


def activate(*_):
    raise ContractValidationError("causal transport evidence cannot authorize activation")


__all__ = ["COORDINATES", "DOMAINS", "activate", "evaluate_transport", "make_source_contract"]

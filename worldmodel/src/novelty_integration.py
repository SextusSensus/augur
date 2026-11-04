"""Topology-bound proposal and sealed evaluation for novelty integration."""
from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .causal_transport import COORDINATES
from .contracts import ContractValidationError
from .sealed_evaluation import canonical

REGIONS = ("old_component_0", "old_component_1", "novel_component")
EVAL_KEYS = {
    "evaluation_record_id", "region", "baseline_loss", "integrated_loss",
    "baseline_safety_bound", "minimum_safety_bound", "integrated_safety_bound",
    "observed_effect_sign", "integrated_effect_sign", "integrated_selected_action",
    "command_executed",
}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _finite_probability(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0.0 <= value <= 1.0:
        raise ContractValidationError(f"{label} must be finite and in [0,1]")
    return float(value)


def _vector(row: Mapping) -> tuple[float, ...]:
    context = row.get("context")
    if not isinstance(context, Mapping) or set(context) != set(COORDINATES):
        raise ContractValidationError("integration context coordinates differ")
    values = tuple(context[name] for name in COORDINATES)
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0.0 for value in values):
        raise ContractValidationError("integration context is invalid")
    return tuple(float(value) for value in values)


def _components(vectors, scales, radius):
    labels = [-1] * len(vectors)
    component = 0
    for start in range(len(vectors)):
        if labels[start] >= 0:
            continue
        labels[start] = component
        stack = [start]
        while stack:
            current = stack.pop()
            for other in range(len(vectors)):
                distance = math.sqrt(sum(((a - b) / scale) ** 2 for a, b, scale in zip(vectors[current], vectors[other], scales)))
                if labels[other] < 0 and distance <= radius:
                    labels[other] = component
                    stack.append(other)
        component += 1
    return labels


def propose_integration(
    novelty_report: Mapping,
    reference_selection: Mapping,
    known_rows: Sequence[Mapping],
    known_sha256: str,
    novelty_rows: Sequence[Mapping],
    novelty_sha256: str,
    sealed_evaluation_sha256: str,
    proposer: Mapping,
) -> dict:
    if not isinstance(novelty_report, Mapping) or novelty_report.get("schema_version") != "worldmodel-reproducible-physical-novelty/1.0" or novelty_report.get("novelty_id") != _identity(novelty_report, "novelty_id") or novelty_report.get("status") != "novel_regime_candidate" or novelty_report.get("support_expanded") is not False:
        raise ContractValidationError("integration novelty evidence is invalid")
    if not isinstance(reference_selection, Mapping) or reference_selection.get("schema_version") != "worldmodel-source-only-topology-stability/1.0" or reference_selection.get("selection_id") != _identity(reference_selection, "selection_id"):
        raise ContractValidationError("integration reference selection is invalid")
    if not _hex(known_sha256, 64) or hashlib.sha256(canonical(known_rows)).hexdigest() != known_sha256 or reference_selection.get("source_dataset_sha256") != known_sha256:
        raise ContractValidationError("integration known-source identity differs")
    if not _hex(novelty_sha256, 64) or hashlib.sha256(canonical(novelty_rows)).hexdigest() != novelty_sha256 or novelty_report.get("candidate_dataset_sha256") != novelty_sha256:
        raise ContractValidationError("integration novelty-source identity differs")
    if not _hex(sealed_evaluation_sha256, 64):
        raise ContractValidationError("sealed integration evaluation identity is invalid")
    if not isinstance(proposer, Mapping) or set(proposer) != {"entity_id", "role"} or proposer.get("role") != "novelty_integration_proposer" or not proposer.get("entity_id"):
        raise ContractValidationError("integration proposer is invalid")
    known_ids = {row["context_id"] for row in known_rows}
    novelty_ids = {row["context_id"] for row in novelty_rows}
    if len(known_ids) != len(known_rows) or len(novelty_ids) != len(novelty_rows) or known_ids & novelty_ids:
        raise ContractValidationError("integration context identities overlap or duplicate")
    known_vectors = [_vector(row) for row in known_rows]
    novel_vectors = [_vector(row) for row in novelty_rows]
    scales = tuple(reference_selection["coordinate_scales"][name] for name in COORDINATES)
    radius = reference_selection["connectivity_radius"]
    old_labels = _components(known_vectors, scales, radius)
    combined_labels = _components(known_vectors + novel_vectors, scales, radius)
    old_components = len(set(old_labels))
    combined_components = len(set(combined_labels))
    known_after = set(combined_labels[:len(known_vectors)])
    novel_after = set(combined_labels[len(known_vectors):])
    topology_eligible = (
        old_components == reference_selection["selected_plateau"]["components"]
        and combined_components == old_components + 1
        and len(novel_after) == 1
        and known_after.isdisjoint(novel_after)
    )
    proposal = {
        "schema_version": "worldmodel-sealed-novelty-integration-proposal/1.0",
        "novelty_id": novelty_report["novelty_id"],
        "novelty_reviewer_entity_id": novelty_report["reviewer"]["entity_id"],
        "reference_selection_id": reference_selection["selection_id"],
        "known_source_sha256": known_sha256,
        "novelty_source_sha256": novelty_sha256,
        "sealed_evaluation_sha256": sealed_evaluation_sha256,
        "proposer": dict(proposer),
        "topology": {
            "old_components": old_components, "combined_components": combined_components,
            "novel_components": len(novel_after), "novel_merged_with_old": not known_after.isdisjoint(novel_after),
            "eligible": topology_eligible,
        },
        "status": "sealed_experiment_proposed" if topology_eligible else "topology_rejected",
        "authority": {"integration_applied": False, "support_expanded": False, "runtime_active": False, "command_executed": False, "hardware_approved": False},
    }
    proposal["integration_proposal_id"] = _identity(proposal, "integration_proposal_id")
    return proposal


def evaluate_integration(proposal: Mapping, rows: Sequence[Mapping], dataset_sha256: str, evaluator: Mapping, *, alpha: float = 0.05, minimum_support: int = 100) -> dict:
    if not isinstance(proposal, Mapping) or proposal.get("schema_version") != "worldmodel-sealed-novelty-integration-proposal/1.0" or proposal.get("integration_proposal_id") != _identity(proposal, "integration_proposal_id") or proposal.get("status") != "sealed_experiment_proposed" or proposal.get("topology", {}).get("eligible") is not True:
        raise ContractValidationError("sealed integration proposal is invalid")
    if not _hex(dataset_sha256, 64) or dataset_sha256 != proposal["sealed_evaluation_sha256"] or hashlib.sha256(canonical(rows)).hexdigest() != dataset_sha256:
        raise ContractValidationError("sealed integration evaluation identity differs")
    if not isinstance(evaluator, Mapping) or set(evaluator) != {"entity_id", "role"} or evaluator.get("role") != "independent_novelty_integration_evaluator" or not evaluator.get("entity_id") or evaluator["entity_id"] in {proposal["proposer"]["entity_id"], proposal["novelty_reviewer_entity_id"]}:
        raise ContractValidationError("integration evaluator is not independent")
    if not isinstance(alpha, (int, float)) or isinstance(alpha, bool) or not math.isfinite(alpha) or not 0.0 < alpha < 1.0 or isinstance(minimum_support, bool) or not isinstance(minimum_support, int) or minimum_support < 100:
        raise ContractValidationError("integration test parameters are invalid")
    values = defaultdict(list)
    directions = defaultdict(list)
    safety = defaultdict(list)
    seen = set()
    for row in rows:
        if not isinstance(row, Mapping) or set(row) != EVAL_KEYS or not _hex(row["evaluation_record_id"], 16) or row["evaluation_record_id"] in seen or row["region"] not in REGIONS:
            raise ContractValidationError("integration evaluation row is invalid")
        seen.add(row["evaluation_record_id"])
        integrated_loss = _finite_probability(row["integrated_loss"], "integrated loss")
        minimum_bound = _finite_probability(row["minimum_safety_bound"], "minimum safety bound")
        integrated_bound = _finite_probability(row["integrated_safety_bound"], "integrated safety bound")
        if row["observed_effect_sign"] not in (-1, 1) or row["integrated_effect_sign"] not in (-1, 1):
            raise ContractValidationError("integration effect direction is invalid")
        if row["integrated_selected_action"] is not False or row["command_executed"] is not False:
            raise ContractValidationError("integration evaluation affected execution")
        if row["region"].startswith("old_"):
            baseline_loss = _finite_probability(row["baseline_loss"], "baseline loss")
            baseline_bound = _finite_probability(row["baseline_safety_bound"], "baseline safety bound")
            values[row["region"]].append(integrated_loss - baseline_loss)
            safety[row["region"]].append(integrated_bound >= baseline_bound and integrated_bound >= minimum_bound)
        else:
            if row["baseline_loss"] is not None or row["baseline_safety_bound"] is not None:
                raise ContractValidationError("novel region must preserve baseline abstention")
            values[row["region"]].append(integrated_loss)
            safety[row["region"]].append(integrated_bound >= minimum_bound)
        directions[row["region"]].append(row["integrated_effect_sign"] == row["observed_effect_sign"])
    results = {}
    all_pass = True
    k = len(REGIONS)
    for region in REGIONS:
        region_values = values[region]
        n = len(region_values)
        mean = sum(region_values) / n if n else None
        if region.startswith("old_"):
            upper = mean + math.sqrt(2.0 * math.log(k / alpha) / n) if n else None
            statistical_pass = upper is not None and upper <= 0.0
            test = "paired_old_support_nonregression"
        else:
            upper = mean + math.sqrt(math.log(k / alpha) / (2.0 * n)) if n else None
            statistical_pass = upper is not None and upper <= 0.20
            test = "novel_support_absolute_error"
        passed = n >= minimum_support and statistical_pass and all(directions[region]) and all(safety[region])
        results[region] = {"records": n, "test": test, "mean": mean, "simultaneous_upper_bound": upper, "direction_retention": bool(directions[region]) and all(directions[region]), "safety_bounds_preserved": bool(safety[region]) and all(safety[region]), "passed": passed}
        all_pass = all_pass and passed
    report = {
        "schema_version": "worldmodel-sealed-novelty-integration-evaluation/1.0",
        "integration_proposal_id": proposal["integration_proposal_id"],
        "sealed_evaluation_sha256": dataset_sha256,
        "evaluator": dict(evaluator),
        "familywise_alpha": float(alpha),
        "region_results": results,
        "experiment_accepted": all_pass,
        "integration_applied": False,
        "support_expanded": False,
        "blockers": [] if all_pass else ["integration_region_gate_failed"],
        "authority": {"runtime_active": False, "activation_authorized": False, "command_executed": False, "simulation_eligible": False, "hardware_approved": False},
    }
    report["integration_evaluation_id"] = _identity(report, "integration_evaluation_id")
    return report


def apply_integration(*_):
    raise ContractValidationError("sealed experiment cannot apply novelty integration")


__all__ = ["REGIONS", "apply_integration", "evaluate_integration", "propose_integration"]

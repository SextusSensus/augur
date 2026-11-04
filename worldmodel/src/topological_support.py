"""Local-density and connected-component support in physical context space."""
from __future__ import annotations

import hashlib
import math
from typing import Mapping, Sequence

from .causal_transport import COORDINATES
from .contracts import ContractValidationError
from .sealed_evaluation import canonical

POINT_KEYS = {"context_id", "context"}
QUERY_KEYS = {"target_context_id", "context", "candidate_selected_action", "command_executed"}


def _identity(value: Mapping, key: str) -> str:
    return hashlib.sha256(canonical({k: v for k, v in value.items() if k != key})).hexdigest()[:16]


def _hex(value: object, length: int) -> bool:
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def _finite(value: object, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ContractValidationError(f"{label} must be finite numeric")
    return float(value)


def _vector(context: object) -> tuple[float, ...]:
    if not isinstance(context, Mapping) or set(context) != set(COORDINATES):
        raise ContractValidationError("physical context coordinates differ")
    vector = tuple(_finite(context[name], name) for name in COORDINATES)
    if any(value < 0.0 for value in vector):
        raise ContractValidationError("physical context coordinates must be nonnegative")
    return vector


def _distance(left: tuple[float, ...], right: tuple[float, ...], scales: tuple[float, ...]) -> float:
    return math.sqrt(sum(((a - b) / scale) ** 2 for a, b, scale in zip(left, right, scales)))


def _validate_transport(report: object) -> Mapping:
    if not isinstance(report, Mapping) or report.get("schema_version") != "worldmodel-support-aware-causal-transport/1.0":
        raise ContractValidationError("transport report schema is invalid")
    if report.get("transport_id") != _identity(report, "transport_id"):
        raise ContractValidationError("transport report identity is invalid")
    if report.get("qualified_for_supported_shadow_transport_only") is not True or report.get("authority", {}).get("runtime_active") is not False:
        raise ContractValidationError("transport report is unqualified or active")
    return report


def _components(vectors: list[tuple[float, ...]], scales: tuple[float, ...], radius: float) -> list[int]:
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
                if labels[other] < 0 and _distance(vectors[current], vectors[other], scales) <= radius:
                    labels[other] = component
                    stack.append(other)
        component += 1
    return labels


def fit_support(
    transport_report: Mapping,
    source_points: Sequence[Mapping],
    source_dataset_sha256: str,
    coordinate_scales: Mapping,
    *,
    connectivity_radius: float = 0.25,
    support_radius: float = 0.15,
    minimum_neighbors: int = 4,
) -> dict:
    transport = _validate_transport(transport_report)
    if not _hex(source_dataset_sha256, 64) or not isinstance(source_points, Sequence) or isinstance(source_points, (str, bytes)) or len(source_points) < 100:
        raise ContractValidationError("topological source dataset is invalid")
    if hashlib.sha256(canonical(source_points)).hexdigest() != source_dataset_sha256:
        raise ContractValidationError("topological source dataset identity differs")
    if not isinstance(coordinate_scales, Mapping) or set(coordinate_scales) != set(COORDINATES):
        raise ContractValidationError("coordinate scales differ")
    scales = tuple(_finite(coordinate_scales[name], f"{name} scale") for name in COORDINATES)
    if any(value <= 0.0 for value in scales):
        raise ContractValidationError("coordinate scales must be positive")
    connectivity_radius = _finite(connectivity_radius, "connectivity radius")
    support_radius = _finite(support_radius, "support radius")
    if connectivity_radius <= 0.0 or support_radius <= 0.0:
        raise ContractValidationError("support radii must be positive")
    if isinstance(minimum_neighbors, bool) or not isinstance(minimum_neighbors, int) or minimum_neighbors < 4:
        raise ContractValidationError("minimum neighbors must be at least four")
    ids = []
    vectors = []
    serialized = []
    for point in source_points:
        if not isinstance(point, Mapping) or set(point) != POINT_KEYS or not _hex(point["context_id"], 16) or point["context_id"] in ids:
            raise ContractValidationError("source support point is invalid or duplicated")
        ids.append(point["context_id"])
        vectors.append(_vector(point["context"]))
        serialized.append({"context_id": point["context_id"], "context": dict(point["context"])})
    labels = _components(vectors, scales, connectivity_radius)
    neighbor_counts = [
        sum(index != other and _distance(vectors[index], vectors[other], scales) <= support_radius for other in range(len(vectors)))
        for index in range(len(vectors))
    ]
    if min(neighbor_counts) < minimum_neighbors:
        raise ContractValidationError("source support contains an under-dense anchor")
    marginals = {
        name: [min(vector[index] for vector in vectors), max(vector[index] for vector in vectors)]
        for index, name in enumerate(COORDINATES)
    }
    contract = {
        "schema_version": "worldmodel-topological-physical-support/1.0",
        "transport_id": transport["transport_id"],
        "transport_evaluator_entity_id": transport["evaluator"]["entity_id"],
        "source_dataset_sha256": source_dataset_sha256,
        "source_points": serialized,
        "coordinate_scales": dict(coordinate_scales),
        "connectivity_radius": connectivity_radius,
        "support_radius": support_radius,
        "minimum_neighbors": minimum_neighbors,
        "component_labels": labels,
        "components": len(set(labels)),
        "source_neighbor_counts": neighbor_counts,
        "marginal_ranges": marginals,
        "authority": {"runtime_active": False, "command_executed": False, "hardware_approved": False},
    }
    contract["support_contract_id"] = _identity(contract, "support_contract_id")
    return contract


def classify(contract: Mapping, queries: Sequence[Mapping], query_dataset_sha256: str, evaluator: Mapping) -> dict:
    if not isinstance(contract, Mapping) or contract.get("schema_version") != "worldmodel-topological-physical-support/1.0":
        raise ContractValidationError("topological support contract schema is invalid")
    if contract.get("support_contract_id") != _identity(contract, "support_contract_id"):
        raise ContractValidationError("topological support contract identity differs")
    if not isinstance(evaluator, Mapping) or set(evaluator) != {"entity_id", "role"} or evaluator.get("role") != "independent_topological_support_evaluator" or not evaluator.get("entity_id"):
        raise ContractValidationError("topological support evaluator is invalid")
    if evaluator["entity_id"] == contract.get("transport_evaluator_entity_id"):
        raise ContractValidationError("transport evaluator cannot self-evaluate topology")
    if not _hex(query_dataset_sha256, 64) or not isinstance(queries, Sequence) or isinstance(queries, (str, bytes)) or not queries:
        raise ContractValidationError("support query dataset is invalid")
    if hashlib.sha256(canonical(queries)).hexdigest() != query_dataset_sha256:
        raise ContractValidationError("support query dataset identity differs")
    source_ids = {point["context_id"] for point in contract["source_points"]}
    vectors = [_vector(point["context"]) for point in contract["source_points"]]
    scales = tuple(_finite(contract["coordinate_scales"][name], f"{name} scale") for name in COORDINATES)
    labels = contract["component_labels"]
    results = []
    seen = set()
    for query in queries:
        if not isinstance(query, Mapping) or set(query) != QUERY_KEYS:
            raise ContractValidationError("support query schema is invalid")
        query_id = query["target_context_id"]
        if not _hex(query_id, 16) or query_id in seen or query_id in source_ids:
            raise ContractValidationError("support query identity leaks or duplicates source")
        seen.add(query_id)
        if query["candidate_selected_action"] is not False or query["command_executed"] is not False:
            raise ContractValidationError("support query affected execution")
        vector = _vector(query["context"])
        neighbor_indexes = [
            index for index, source in enumerate(vectors)
            if _distance(vector, source, scales) <= contract["support_radius"]
        ]
        components = sorted({labels[index] for index in neighbor_indexes})
        marginally_inside = all(
            contract["marginal_ranges"][name][0] <= vector[index] <= contract["marginal_ranges"][name][1]
            for index, name in enumerate(COORDINATES)
        )
        supported = len(neighbor_indexes) >= contract["minimum_neighbors"] and len(components) == 1
        results.append({
            "target_context_id": query_id,
            "marginally_inside": marginally_inside,
            "local_neighbors": len(neighbor_indexes),
            "neighbor_components": components,
            "jointly_supported": supported,
            "component_id": components[0] if supported else None,
            "abstained": not supported,
        })
    report = {
        "schema_version": "worldmodel-topological-support-classification/1.0",
        "support_contract_id": contract["support_contract_id"],
        "query_dataset_sha256": query_dataset_sha256,
        "evaluator": dict(evaluator),
        "results": results,
        "supported": sum(item["jointly_supported"] for item in results),
        "abstained": sum(item["abstained"] for item in results),
        "authority": {
            "runtime_active": False, "activation_authorized": False,
            "candidate_selected_action": False, "command_executed": False,
            "simulation_eligible": False, "hardware_approved": False,
        },
    }
    report["classification_id"] = _identity(report, "classification_id")
    return report


def activate(*_):
    raise ContractValidationError("support classification cannot authorize activation")


__all__ = ["activate", "classify", "fit_support"]

"""Cross-session reproducibility and physics gates for support novelty."""
from __future__ import annotations

import hashlib
import math
from collections import defaultdict
from typing import Mapping, Sequence

from .causal_transport import COORDINATES
from .contracts import ContractValidationError
from .sealed_evaluation import canonical

ROW_KEYS = {
    "context_id", "session_id", "session_artifact_sha256", "context",
    "momentum_residual_sigma", "integration_residual_sigma",
    "energy_residual_sigma", "causal_direction_retained",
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


def _vector(context: object) -> tuple[float, ...]:
    if not isinstance(context, Mapping) or set(context) != set(COORDINATES):
        raise ContractValidationError("novelty context coordinates differ")
    result = tuple(_finite(context[name], name) for name in COORDINATES)
    if any(value < 0.0 for value in result):
        raise ContractValidationError("novelty context coordinates must be nonnegative")
    return result


def _distance(left, right, scales):
    return math.sqrt(sum(((a - b) / scale) ** 2 for a, b, scale in zip(left, right, scales)))


def adjudicate_novelty(
    reference_selection: Mapping,
    known_source_rows: Sequence[Mapping],
    known_source_sha256: str,
    candidate_rows: Sequence[Mapping],
    candidate_dataset_sha256: str,
    reviewer: Mapping,
) -> dict:
    if not isinstance(reference_selection, Mapping) or reference_selection.get("schema_version") != "worldmodel-source-only-topology-stability/1.0" or reference_selection.get("selection_id") != _identity(reference_selection, "selection_id"):
        raise ContractValidationError("novelty reference selection is invalid")
    if not _hex(known_source_sha256, 64) or hashlib.sha256(canonical(known_source_rows)).hexdigest() != known_source_sha256 or reference_selection.get("source_dataset_sha256") != known_source_sha256:
        raise ContractValidationError("known novelty source identity differs")
    if not _hex(candidate_dataset_sha256, 64) or hashlib.sha256(canonical(candidate_rows)).hexdigest() != candidate_dataset_sha256:
        raise ContractValidationError("novelty candidate identity differs")
    if not isinstance(reviewer, Mapping) or set(reviewer) != {"entity_id", "role"} or reviewer.get("role") != "independent_physical_novelty_reviewer" or not reviewer.get("entity_id"):
        raise ContractValidationError("novelty reviewer identity is invalid")
    known_vectors = [_vector(row["context"]) for row in known_source_rows]
    scales = tuple(reference_selection["coordinate_scales"][name] for name in COORDINATES)
    density_radius = 2.0 * reference_selection["support_radius"]
    separation_radius = reference_selection["connectivity_radius"]

    sessions = defaultdict(list)
    seen = set()
    artifact_by_session = {}
    physics_valid = True
    for row in candidate_rows:
        if not isinstance(row, Mapping) or set(row) != ROW_KEYS or not _hex(row["context_id"], 16) or row["context_id"] in seen:
            raise ContractValidationError("novelty candidate row is invalid or duplicated")
        seen.add(row["context_id"])
        if not isinstance(row["session_id"], str) or not row["session_id"] or not _hex(row["session_artifact_sha256"], 64):
            raise ContractValidationError("novelty session provenance is invalid")
        previous = artifact_by_session.setdefault(row["session_id"], row["session_artifact_sha256"])
        if previous != row["session_artifact_sha256"]:
            raise ContractValidationError("one novelty session has conflicting artifacts")
        vector = _vector(row["context"])
        residuals = [_finite(row[name], name) for name in ("momentum_residual_sigma", "integration_residual_sigma", "energy_residual_sigma")]
        if any(value < 0.0 for value in residuals):
            raise ContractValidationError("physical residual magnitude is negative")
        physics_valid = physics_valid and all(value <= 1.0 for value in residuals) and row["causal_direction_retained"] is True
        if row["candidate_selected_action"] is not False or row["command_executed"] is not False:
            raise ContractValidationError("novelty adjudication affected execution")
        sessions[row["session_id"]].append((row, vector))
    if len(sessions) != 2 or min(map(len, sessions.values())) < 40 or len(set(artifact_by_session.values())) != 2:
        raise ContractValidationError("novelty requires two independent populated sessions")

    session_names = sorted(sessions)
    internal_dense = True
    cross_reproducible = True
    separated = True
    diagnostics = {}
    for session in session_names:
        other = session_names[1] if session == session_names[0] else session_names[0]
        same_vectors = [vector for _, vector in sessions[session]]
        other_vectors = [vector for _, vector in sessions[other]]
        same_counts = []
        cross_counts = []
        known_distances = []
        for _, vector in sessions[session]:
            same_counts.append(sum(_distance(vector, candidate, scales) <= density_radius for candidate in same_vectors if candidate is not vector))
            cross_counts.append(sum(_distance(vector, candidate, scales) <= density_radius for candidate in other_vectors))
            known_distances.append(min(_distance(vector, known, scales) for known in known_vectors))
        internal_dense = internal_dense and min(same_counts) >= 4
        cross_reproducible = cross_reproducible and min(cross_counts) >= 4
        separated = separated and min(known_distances) > separation_radius
        diagnostics[session] = {
            "records": len(sessions[session]),
            "minimum_same_session_neighbors": min(same_counts),
            "minimum_cross_session_neighbors": min(cross_counts),
            "minimum_known_support_distance": min(known_distances),
        }

    if internal_dense and cross_reproducible and physics_valid and separated:
        status = "novel_regime_candidate"
    elif internal_dense and cross_reproducible and physics_valid and not separated:
        status = "known_support"
    else:
        status = "corruption_or_unreproduced_anomaly"
    report = {
        "schema_version": "worldmodel-reproducible-physical-novelty/1.0",
        "reference_selection_id": reference_selection["selection_id"],
        "known_source_sha256": known_source_sha256,
        "candidate_dataset_sha256": candidate_dataset_sha256,
        "reviewer": dict(reviewer),
        "sessions": session_names,
        "session_artifact_sha256": {name: artifact_by_session[name] for name in session_names},
        "density_radius": density_radius,
        "separation_radius": separation_radius,
        "diagnostics": diagnostics,
        "internal_density_pass": internal_dense,
        "cross_session_reproducibility_pass": cross_reproducible,
        "physics_contract_pass": physics_valid,
        "separated_from_known_support": separated,
        "status": status,
        "support_expanded": False,
        "requires_independent_review": True,
        "authority": {"runtime_active": False, "activation_authorized": False, "command_executed": False, "simulation_eligible": False, "hardware_approved": False},
    }
    report["novelty_id"] = _identity(report, "novelty_id")
    return report


def expand_support(*_):
    raise ContractValidationError("novelty evidence cannot automatically expand support")


__all__ = ["adjudicate_novelty", "expand_support"]

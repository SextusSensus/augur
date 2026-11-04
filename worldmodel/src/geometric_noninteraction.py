"""Conservative pre-execution planar contact reachability certificate."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError


@dataclass(frozen=True, slots=True)
class GeometricNoninteractionCertificate:
    action_vectors: Mapping[str, tuple[float, float]]
    duration_s: float
    tolerance_m: float

    def __post_init__(self) -> None:
        if not self.action_vectors or not math.isfinite(self.duration_s) or self.duration_s <= 0 or not math.isfinite(self.tolerance_m) or self.tolerance_m < 0:
            raise ContractValidationError("geometric noninteraction certificate differs")
        for name, vector in self.action_vectors.items():
            values = np.asarray(vector, dtype=float)
            if not isinstance(name, str) or not name or values.shape != (2,) or not np.isfinite(values).all():
                raise ContractValidationError("geometric noninteraction action schema differs")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-geometric-noninteraction-certificate/1.0", "action_vectors": {name: list(vector) for name, vector in self.action_vectors.items()}, "duration_s": self.duration_s, "tolerance_m": self.tolerance_m, "rule": "maximum_forward_prefix_displacement_vs_initial_gap"}


def certify(certificate: GeometricNoninteractionCertificate, gap_m: float, actions: Sequence[str]) -> tuple[str, float]:
    if not math.isfinite(gap_m) or gap_m < 0 or not actions or any(action not in certificate.action_vectors for action in actions):
        raise ContractValidationError("geometric noninteraction inputs differ")
    prefix = 0.0
    maximum = 0.0
    for action in actions:
        prefix += certificate.action_vectors[action][0] * certificate.duration_s
        maximum = max(maximum, prefix)
    margin = gap_m - maximum
    if margin > certificate.tolerance_m:
        decision = "certified_noninteraction"
    elif margin < -certificate.tolerance_m:
        decision = "possible_contact"
    else:
        decision = "indeterminate"
    return decision, float(margin)


def from_dict(value: Mapping[str, Any]) -> GeometricNoninteractionCertificate:
    fields = {"schema_version", "action_vectors", "duration_s", "tolerance_m", "rule"}
    if not isinstance(value, Mapping) or set(value) != fields or value.get("schema_version") != "worldmodel-geometric-noninteraction-certificate/1.0" or value.get("rule") != "maximum_forward_prefix_displacement_vs_initial_gap" or not isinstance(value.get("action_vectors"), Mapping):
        raise ContractValidationError("geometric noninteraction schema differs")
    return GeometricNoninteractionCertificate({str(name): tuple(float(x) for x in vector) for name, vector in value["action_vectors"].items()}, float(value["duration_s"]), float(value["tolerance_m"]))


__all__ = ["GeometricNoninteractionCertificate", "certify", "from_dict"]

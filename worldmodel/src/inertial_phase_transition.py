"""Phase-aware physical corrections around an exact inertial baseline."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence
import numpy as np

from .contracts import ContractValidationError
from .nonlinear_contact_geometry import feature as contact_feature
from .phase_aware_physical_transition import core_payload


def inertial_baseline(payloads: Sequence[Mapping[str, Any]], duration_s: float) -> np.ndarray:
    if not payloads or not math.isfinite(duration_s) or duration_s <= 0:
        raise ContractValidationError("inertial transition baseline differs")
    values = []
    for payload in payloads:
        core_payload(payload)
        velocity = np.asarray(payload["object_velocity_m_s"], float)
        elapsed = int(payload["valid_chunk_length"]) * duration_s
        values.append([*(velocity * elapsed), *velocity, 0.0])
    result = np.asarray(values, float)
    if result.shape != (len(payloads), 5) or not np.isfinite(result).all():
        raise ContractValidationError("inertial transition baseline is invalid")
    return result


def feature(
    payload: Mapping[str, Any], action_vectors: Sequence[Sequence[float]],
    duration_s: float, contact_radius_m: float, maximum_ttc_s: float,
) -> np.ndarray:
    core = core_payload(payload)
    physical = contact_feature(
        core, "contact_time", True, True, action_vectors, duration_s,
        contact_radius_m, maximum_ttc_s,
    )
    progress = float(payload["progress"])
    length = float(payload["valid_chunk_length"]) / 4.0
    phase = np.asarray([progress, progress * progress, length, progress * length])
    result = np.concatenate((physical, np.outer(phase, physical).ravel(), phase))
    if not np.isfinite(result).all():
        raise ContractValidationError("inertial phase feature is invalid")
    return result


@dataclass(frozen=True, slots=True)
class InertialPhaseTransition:
    ridge: float
    absolute_weight: float
    duration_s: float
    contact_radius_m: float
    maximum_ttc_s: float
    action_vectors: tuple[tuple[float, float], ...]
    mean: tuple[float, ...]
    scale: tuple[float, ...]
    coef: tuple[tuple[float, ...], ...]
    upstream_identity: str

    def __post_init__(self) -> None:
        actions = np.asarray(self.action_vectors, float); mean = np.asarray(self.mean, float)
        scale = np.asarray(self.scale, float); coef = np.asarray(self.coef, float)
        if (
            not math.isfinite(self.ridge) or self.ridge <= 0
            or not math.isfinite(self.absolute_weight) or self.absolute_weight <= 0
            or not math.isfinite(self.duration_s) or self.duration_s <= 0
            or not math.isfinite(self.contact_radius_m) or self.contact_radius_m <= 0
            or not math.isfinite(self.maximum_ttc_s) or self.maximum_ttc_s <= 0
            or actions.shape != (7, 2) or mean.ndim != 1 or scale.shape != mean.shape
            or coef.shape != (len(mean) + 1, 5) or np.any(scale <= 0)
            or not np.isfinite(np.r_[actions.ravel(), mean, scale, coef.ravel()]).all()
            or not isinstance(self.upstream_identity, str) or len(self.upstream_identity) != 64
        ):
            raise ContractValidationError("inertial phase checkpoint differs")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-inertial-phase-transition/1.0",
            "ridge": self.ridge, "absolute_weight": self.absolute_weight,
            "duration_s": self.duration_s, "contact_radius_m": self.contact_radius_m,
            "maximum_ttc_s": self.maximum_ttc_s,
            "action_vectors": [list(row) for row in self.action_vectors],
            "mean": list(self.mean), "scale": list(self.scale),
            "coef": [list(row) for row in self.coef],
            "upstream_identity": self.upstream_identity,
        }


def fit(
    payloads: Sequence[Mapping[str, Any]], targets: Sequence[Sequence[float]],
    group_ids: Sequence[str], *, ridge: float, absolute_weight: float,
    action_vectors: Sequence[Sequence[float]], duration_s: float,
    contact_radius_m: float, maximum_ttc_s: float, upstream_identity: str,
) -> InertialPhaseTransition:
    if not payloads:
        raise ContractValidationError("inertial phase population is empty")
    x = np.stack([feature(payload, action_vectors, duration_s, contact_radius_m, maximum_ttc_s) for payload in payloads])
    y = np.asarray(targets, float); groups = np.asarray(group_ids, object)
    if y.shape != (len(x), 5) or groups.shape != (len(x),) or not np.isfinite(y).all():
        raise ContractValidationError("inertial phase targets differ")
    target = y - inertial_baseline(payloads, duration_s)
    mean = x.mean(0); scale = x.std(0); scale[scale < 1e-9] = 1.0
    design = np.column_stack((np.ones(len(x)), (x - mean) / scale))
    gram = np.zeros((design.shape[1], design.shape[1])); cross = np.zeros((design.shape[1], 5))
    for group in sorted(set(groups.tolist())):
        indices = np.flatnonzero(groups == group)
        if len(indices) < 2:
            raise ContractValidationError("inertial phase group is too small")
        gd = design[indices] - design[indices].mean(0); gt = target[indices] - target[indices].mean(0)
        gram += len(indices) * (gd.T @ gd); cross += len(indices) * (gd.T @ gt)
    penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0
    coef = np.linalg.solve(gram + absolute_weight * (design.T @ design) + penalty, cross + absolute_weight * (design.T @ target))
    return InertialPhaseTransition(
        float(ridge), float(absolute_weight), float(duration_s),
        float(contact_radius_m), float(maximum_ttc_s),
        tuple(tuple(float(value) for value in row) for row in action_vectors),
        tuple(mean), tuple(scale), tuple(tuple(float(value) for value in row) for row in coef), upstream_identity,
    )


def predict(model: InertialPhaseTransition, payloads: Sequence[Mapping[str, Any]]) -> np.ndarray:
    if not payloads:
        raise ContractValidationError("inertial phase inference is empty")
    x = np.stack([feature(payload, model.action_vectors, model.duration_s, model.contact_radius_m, model.maximum_ttc_s) for payload in payloads])
    design = np.column_stack((np.ones(len(x)), (x - np.asarray(model.mean)) / np.asarray(model.scale)))
    values = inertial_baseline(payloads, model.duration_s) + design @ np.asarray(model.coef)
    values[:, 4] = np.maximum(0.0, values[:, 4])
    if not np.isfinite(values).all():
        raise ContractValidationError("inertial phase prediction is invalid")
    return values


def from_dict(value: Mapping[str, Any]) -> InertialPhaseTransition:
    fields = {"schema_version", "ridge", "absolute_weight", "duration_s", "contact_radius_m", "maximum_ttc_s", "action_vectors", "mean", "scale", "coef", "upstream_identity"}
    if not isinstance(value, Mapping) or set(value) != fields or value.get("schema_version") != "worldmodel-inertial-phase-transition/1.0":
        raise ContractValidationError("inertial phase schema differs")
    return InertialPhaseTransition(
        float(value["ridge"]), float(value["absolute_weight"]), float(value["duration_s"]),
        float(value["contact_radius_m"]), float(value["maximum_ttc_s"]),
        tuple(tuple(row) for row in value["action_vectors"]), tuple(value["mean"]),
        tuple(value["scale"]), tuple(tuple(row) for row in value["coef"]), str(value["upstream_identity"]),
    )


__all__ = ["InertialPhaseTransition", "feature", "fit", "from_dict", "inertial_baseline", "predict"]

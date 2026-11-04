"""Depth-balanced phase-aware physical transition correction."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence
import numpy as np

from .contracts import ContractValidationError
from .nonlinear_contact_geometry import feature as contact_feature
from .residual_gain_calibration import (
    ResidualGainCalibration,
    from_dict as base_from_dict,
    predict as base_predict,
)

FIELDS = {
    "robot_object_relative_m", "object_velocity_m_s", "progress",
    "ordered_actions", "episode_latent", "valid_chunk_length",
}


def core_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping) or set(payload) != FIELDS:
        raise ContractValidationError("phase-aware transition input schema differs")
    length = payload["valid_chunk_length"]
    progress = payload["progress"]
    if (
        isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= 4
        or isinstance(progress, bool) or not isinstance(progress, (int, float))
        or not math.isfinite(float(progress)) or not 0 <= float(progress) <= 1
    ):
        raise ContractValidationError("phase-aware transition phase differs")
    return {key: payload[key] for key in FIELDS if key != "valid_chunk_length"}


def feature(base_model: ResidualGainCalibration, payload: Mapping[str, Any]) -> np.ndarray:
    core = core_payload(payload)
    inner = base_model.model
    physical = contact_feature(
        core, inner.basis, True, True, inner.action_vectors, inner.duration_s,
        inner.contact_radius_m, inner.maximum_ttc_s,
    )
    progress = float(payload["progress"])
    length = float(payload["valid_chunk_length"]) / 4.0
    phase = np.asarray([progress, progress * progress, length, progress * length])
    result = np.concatenate((physical, np.outer(phase, physical).ravel(), phase))
    if not np.isfinite(result).all():
        raise ContractValidationError("phase-aware transition feature is invalid")
    return result


@dataclass(frozen=True, slots=True)
class PhaseAwarePhysicalTransition:
    ridge: float
    absolute_weight: float
    mean: tuple[float, ...]
    scale: tuple[float, ...]
    coef: tuple[tuple[float, ...], ...]
    base_model: ResidualGainCalibration
    upstream_identity: str

    def __post_init__(self) -> None:
        mean = np.asarray(self.mean, float); scale = np.asarray(self.scale, float)
        coef = np.asarray(self.coef, float)
        if (
            not math.isfinite(self.ridge) or self.ridge <= 0
            or not math.isfinite(self.absolute_weight) or self.absolute_weight <= 0
            or mean.ndim != 1 or scale.shape != mean.shape
            or coef.shape != (len(mean) + 1, 5) or np.any(scale <= 0)
            or not np.isfinite(np.r_[mean, scale, coef.ravel()]).all()
            or not isinstance(self.base_model, ResidualGainCalibration)
            or not isinstance(self.upstream_identity, str) or len(self.upstream_identity) != 64
        ):
            raise ContractValidationError("phase-aware transition checkpoint differs")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-phase-aware-physical-transition/1.0",
            "ridge": self.ridge, "absolute_weight": self.absolute_weight,
            "mean": list(self.mean), "scale": list(self.scale),
            "coef": [list(row) for row in self.coef],
            "base_model": self.base_model.to_dict(),
            "upstream_identity": self.upstream_identity,
        }


def fit(
    payloads: Sequence[Mapping[str, Any]], targets: Sequence[Sequence[float]],
    group_ids: Sequence[str], base_model: ResidualGainCalibration, *,
    ridge: float, absolute_weight: float, upstream_identity: str,
) -> PhaseAwarePhysicalTransition:
    if not payloads:
        raise ContractValidationError("phase-aware transition population is empty")
    x = np.stack([feature(base_model, payload) for payload in payloads])
    y = np.asarray(targets, float); groups = np.asarray(group_ids, object)
    if y.shape != (len(x), 5) or groups.shape != (len(x),) or not np.isfinite(y).all():
        raise ContractValidationError("phase-aware transition targets differ")
    baseline = base_predict(base_model, [core_payload(payload) for payload in payloads])
    target = y - baseline
    mean = x.mean(0); scale = x.std(0); scale[scale < 1e-9] = 1.0
    design = np.column_stack((np.ones(len(x)), (x - mean) / scale))
    gram = np.zeros((design.shape[1], design.shape[1])); cross = np.zeros((design.shape[1], 5))
    for group in sorted(set(groups.tolist())):
        indices = np.flatnonzero(groups == group)
        if len(indices) < 2:
            raise ContractValidationError("phase-aware transition group is too small")
        gd = design[indices] - design[indices].mean(0)
        gt = target[indices] - target[indices].mean(0)
        gram += len(indices) * (gd.T @ gd); cross += len(indices) * (gd.T @ gt)
    penalty = np.eye(design.shape[1]) * ridge; penalty[0, 0] = 0.0
    coef = np.linalg.solve(
        gram + absolute_weight * (design.T @ design) + penalty,
        cross + absolute_weight * (design.T @ target),
    )
    return PhaseAwarePhysicalTransition(
        float(ridge), float(absolute_weight), tuple(mean), tuple(scale),
        tuple(tuple(float(value) for value in row) for row in coef),
        base_model, upstream_identity,
    )


def predict(
    model: PhaseAwarePhysicalTransition, payloads: Sequence[Mapping[str, Any]]
) -> np.ndarray:
    if not payloads:
        raise ContractValidationError("phase-aware transition inference is empty")
    x = np.stack([feature(model.base_model, payload) for payload in payloads])
    design = np.column_stack((np.ones(len(x)), (x - np.asarray(model.mean)) / np.asarray(model.scale)))
    values = base_predict(model.base_model, [core_payload(payload) for payload in payloads])
    values += design @ np.asarray(model.coef)
    values[:, 4] = np.maximum(0.0, values[:, 4])
    if not np.isfinite(values).all():
        raise ContractValidationError("phase-aware transition prediction is invalid")
    return values


def from_dict(value: Mapping[str, Any]) -> PhaseAwarePhysicalTransition:
    fields = {"schema_version", "ridge", "absolute_weight", "mean", "scale", "coef", "base_model", "upstream_identity"}
    if not isinstance(value, Mapping) or set(value) != fields or value.get("schema_version") != "worldmodel-phase-aware-physical-transition/1.0":
        raise ContractValidationError("phase-aware transition schema differs")
    return PhaseAwarePhysicalTransition(
        float(value["ridge"]), float(value["absolute_weight"]), tuple(value["mean"]),
        tuple(value["scale"]), tuple(tuple(row) for row in value["coef"]),
        base_from_dict(value["base_model"]), str(value["upstream_identity"]),
    )


__all__ = ["PhaseAwarePhysicalTransition", "core_payload", "feature", "fit", "from_dict", "predict"]

"""Reflection-structured one-step RBF physical transition with bounded intervals."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError

MAX_RADII = np.asarray([2.0, 2.0, 3.0, 3.0, 5.0], dtype=float)


def _array(value, shape, name):
    result = np.asarray(value, dtype=float)
    if result.shape != shape or not np.isfinite(result).all():
        raise ContractValidationError(f"{name} differs")
    return result


def canonical_features(case: Mapping[str, Any]) -> np.ndarray:
    if not isinstance(case, Mapping):
        raise ContractValidationError("transition case differs")
    sign = float(case["orientation_sign"])
    if sign not in (-1.0, 1.0):
        raise ContractValidationError("orientation sign differs")
    relative = _array(case["robot_object_relative_m"], (2,), "relative position")
    velocity = _array(case["object_velocity_m_s"], (2,), "object velocity")
    action = _array(case["action_velocity_m_s"], (2,), "action velocity")
    latent = _array(case["mechanism_fingerprint"], (16,), "mechanism fingerprint")
    scalars = np.asarray([
        float(case["cone_friction"]),
        float(case["prior_contact"]),
        np.log1p(float(case["prior_impulse_n_s"])),
        float(case["program_phase"]),
        float(case["duration_s"]),
    ])
    if scalars[0] not in (0.0, 1.0) or scalars[1] not in (0.0, 1.0) or scalars[2] < 0 or not np.isfinite(scalars).all():
        raise ContractValidationError("transition scalar differs")
    return np.r_[relative[0], sign * relative[1], velocity[0], sign * velocity[1], action[0], sign * action[1], latent, scalars]


def canonical_target(displacement_m, velocity_m_s, impulse_n_s, orientation_sign):
    displacement = _array(displacement_m, (2,), "target displacement")
    velocity = _array(velocity_m_s, (2,), "target velocity")
    impulse = float(impulse_n_s)
    sign = float(orientation_sign)
    if sign not in (-1.0, 1.0) or not np.isfinite(impulse) or impulse < 0:
        raise ContractValidationError("target scalar differs")
    return np.asarray([displacement[0], sign * displacement[1], velocity[0], sign * velocity[1], impulse], dtype=float)


def geometric_noninteraction(case: Mapping[str, Any], tolerance=1e-12) -> bool:
    """Sufficient swept-distance certificate before a single transition."""
    relative = _array(case["robot_object_relative_m"], (2,), "relative position")
    velocity = _array(case["object_velocity_m_s"], (2,), "object velocity")
    action = _array(case["action_velocity_m_s"], (2,), "action velocity")
    duration = float(case["duration_s"])
    object_side = float(case["object_side_m"])
    pusher_radius = float(case["pusher_radius_m"])
    if duration <= 0 or object_side <= 0 or pusher_radius <= 0 or not np.isfinite([duration, object_side, pusher_radius]).all():
        raise ContractValidationError("certificate dimensions differ")
    initial_distance = float(np.linalg.norm(relative))
    circumscribed_contact_distance = object_side / np.sqrt(2.0) + pusher_radius
    maximum_relative_travel = duration * (float(np.linalg.norm(action)) + float(np.linalg.norm(velocity)))
    return initial_distance - maximum_relative_travel > circumscribed_contact_distance + tolerance


@dataclass(frozen=True, slots=True)
class RegimeAwareEquivariantTransition:
    feature_mean: np.ndarray
    feature_scale: np.ndarray
    centers: np.ndarray
    bandwidth: float
    state_weights: np.ndarray
    contact_weights: np.ndarray
    impulse_weights: np.ndarray
    radii: np.ndarray
    contact_threshold: float
    fit_cases: int
    calibration_cases: int

    def __post_init__(self):
        dimensions = 27
        mean = _array(self.feature_mean, (dimensions,), "feature mean")
        scale = _array(self.feature_scale, (dimensions,), "feature scale")
        if np.any(scale <= 0):
            raise ContractValidationError("feature scale differs")
        centers = np.asarray(self.centers, dtype=float)
        if centers.ndim != 2 or centers.shape[1] != dimensions or len(centers) == 0 or not np.isfinite(centers).all():
            raise ContractValidationError("RBF centers differ")
        basis = len(centers) + 1
        _array(self.state_weights, (basis, 4), "state weights")
        _array(self.contact_weights, (basis,), "contact weights")
        _array(self.impulse_weights, (basis,), "impulse weights")
        radii = _array(self.radii, (2, 2, 5), "transition radii")
        if np.any(radii < 0) or np.any(radii > MAX_RADII[None, None, :] + 1e-15):
            raise ContractValidationError("transition radii exceed physical limits")
        if not np.isfinite(self.bandwidth) or self.bandwidth <= 0 or not 0 < self.contact_threshold < 1 or self.fit_cases <= 0 or self.calibration_cases <= 0:
            raise ContractValidationError("transition metadata differs")
        for name in ("feature_mean", "feature_scale", "centers", "state_weights", "contact_weights", "impulse_weights", "radii"):
            object.__setattr__(self, name, np.asarray(getattr(self, name), dtype=float))

    def to_dict(self):
        return {
            "schema_version": "worldmodel-regime-aware-equivariant-transition/1.0",
            "feature_mean": self.feature_mean.tolist(),
            "feature_scale": self.feature_scale.tolist(),
            "centers": self.centers.tolist(),
            "bandwidth": self.bandwidth,
            "state_weights": self.state_weights.tolist(),
            "contact_weights": self.contact_weights.tolist(),
            "impulse_weights": self.impulse_weights.tolist(),
            "radii": self.radii.tolist(),
            "contact_threshold": self.contact_threshold,
            "fit_cases": self.fit_cases,
            "calibration_cases": self.calibration_cases,
        }


def basis(model: RegimeAwareEquivariantTransition, features: np.ndarray) -> np.ndarray:
    values = np.asarray(features, dtype=float)
    if values.ndim != 2 or values.shape[1] != 27 or not np.isfinite(values).all():
        raise ContractValidationError("transition feature matrix differs")
    standardized = np.clip((values - model.feature_mean) / model.feature_scale, -8.0, 8.0)
    squared = np.sum((standardized[:, None, :] - model.centers[None, :, :]) ** 2, axis=2)
    return np.c_[np.ones(len(values)), np.exp(-squared / (2.0 * model.bandwidth**2))]


def _sigmoid(values):
    values = np.clip(values, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-values))


def predict(model: RegimeAwareEquivariantTransition, cases: Sequence[Mapping[str, Any]]):
    if not cases:
        raise ContractValidationError("transition inference is empty")
    features = np.asarray([canonical_features(case) for case in cases], dtype=float)
    phi = basis(model, features)
    canonical = np.zeros((len(cases), 5), dtype=float)
    canonical[:, :4] = phi @ model.state_weights
    probability = _sigmoid(phi @ model.contact_weights)
    conditional_impulse = np.maximum(0.0, np.expm1(np.clip(phi @ model.impulse_weights, 0.0, 4.0)))
    canonical[:, 4] = probability * conditional_impulse
    certified = np.asarray([geometric_noninteraction(case) for case in cases], dtype=bool)
    canonical[certified, 4] = 0.0
    result = canonical.copy()
    signs = np.asarray([case["orientation_sign"] for case in cases], dtype=float)
    result[:, 1] *= signs
    result[:, 3] *= signs
    contact = probability >= model.contact_threshold
    contact[certified] = False
    radii = model.radii[np.asarray([int(case["cone_friction"]) for case in cases]), contact.astype(int)].copy()
    radii[certified, 4] = 0.0
    low, high = result - radii, result + radii
    low[:, 4] = np.maximum(0.0, low[:, 4])
    high[:, 4] = np.maximum(low[:, 4], high[:, 4])
    return result, low, high, probability, contact, certified


def from_dict(value: Mapping[str, Any]):
    keys = {"schema_version", "feature_mean", "feature_scale", "centers", "bandwidth", "state_weights", "contact_weights", "impulse_weights", "radii", "contact_threshold", "fit_cases", "calibration_cases"}
    if not isinstance(value, Mapping) or set(value) != keys or value.get("schema_version") != "worldmodel-regime-aware-equivariant-transition/1.0":
        raise ContractValidationError("regime-aware transition schema differs")
    return RegimeAwareEquivariantTransition(**{key: value[key] for key in keys if key != "schema_version"})


__all__ = ["MAX_RADII", "RegimeAwareEquivariantTransition", "basis", "canonical_features", "canonical_target", "from_dict", "geometric_noninteraction", "predict"]

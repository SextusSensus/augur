"""Compose exact noninteraction impulse physics with learned bounded uncertainty."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import numpy as np

from .bounded_conditional_uncertainty import (
    BoundedConditionalUncertainty,
    bound_features,
    from_dict as uncertainty_from_dict,
)
from .contracts import ContractValidationError
from .geometric_noninteraction import (
    GeometricNoninteractionCertificate,
    certify,
    from_dict as certificate_from_dict,
)


@dataclass(frozen=True, slots=True)
class NoninteractionComposedUncertainty:
    uncertainty_model: BoundedConditionalUncertainty
    certificate: GeometricNoninteractionCertificate

    def __post_init__(self) -> None:
        if not isinstance(self.uncertainty_model, BoundedConditionalUncertainty) or not isinstance(self.certificate, GeometricNoninteractionCertificate):
            raise ContractValidationError("noninteraction composed uncertainty differs")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-noninteraction-composed-uncertainty/1.0",
            "uncertainty_model": self.uncertainty_model.to_dict(),
            "certificate": self.certificate.to_dict(),
            "certified_impulse_contract": "point_lower_upper_radius_exactly_zero",
            "other_coordinates": "unchanged",
            "outside_certified_domain": "learned_bounded_uncertainty",
        }


def bound_cases(
    model: NoninteractionComposedUncertainty,
    features: Sequence[Sequence[float]],
    points: Sequence[Sequence[float]],
    gaps_m: Sequence[float],
    actions: Sequence[Sequence[str]],
):
    if len(gaps_m) != len(actions):
        raise ContractValidationError("noninteraction composed case roles differ")
    point, low, high, radii, support = bound_features(model.uncertainty_model, features, points)
    if len(point) != len(gaps_m):
        raise ContractValidationError("noninteraction composed case counts differ")
    decisions, margins = [], []
    for index, (gap, sequence) in enumerate(zip(gaps_m, actions)):
        decision, margin = certify(model.certificate, float(gap), sequence)
        decisions.append(decision)
        margins.append(margin)
        if decision == "certified_noninteraction":
            point[index, 4] = 0.0
            low[index, 4] = 0.0
            high[index, 4] = 0.0
            radii[index, 4] = 0.0
    return point, low, high, radii, support, np.asarray(decisions, dtype=object), np.asarray(margins, dtype=float)


def from_dict(value: Mapping[str, Any]) -> NoninteractionComposedUncertainty:
    fields = {"schema_version", "uncertainty_model", "certificate", "certified_impulse_contract", "other_coordinates", "outside_certified_domain"}
    if not isinstance(value, Mapping) or set(value) != fields or value.get("schema_version") != "worldmodel-noninteraction-composed-uncertainty/1.0" or value.get("certified_impulse_contract") != "point_lower_upper_radius_exactly_zero" or value.get("other_coordinates") != "unchanged" or value.get("outside_certified_domain") != "learned_bounded_uncertainty":
        raise ContractValidationError("noninteraction composed schema differs")
    return NoninteractionComposedUncertainty(uncertainty_from_dict(value["uncertainty_model"]), certificate_from_dict(value["certificate"]))


__all__ = ["NoninteractionComposedUncertainty", "bound_cases", "from_dict"]

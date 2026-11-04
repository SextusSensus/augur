"""Fail-closed authority contract for force-bearing contact occurrence only."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

from .contracts import ContractValidationError
from .partial_forecast import artifact_sha256


def _identity(value: str, name: str) -> str:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ContractValidationError(f"{name} identity is invalid")
    return value


@dataclass(frozen=True, slots=True)
class OccurrenceAuthority:
    model_sha256: str
    target_sha256: str
    dataset_sha256: str
    source_auroc: float
    source_brier_improvement: float
    source_ece: float
    interpolation_auroc: float
    interpolation_brier_improvement: float
    interpolation_ece: float
    authorized: bool
    impulse_authorized: bool = False

    def __post_init__(self) -> None:
        _identity(self.model_sha256, "model")
        _identity(self.target_sha256, "target")
        _identity(self.dataset_sha256, "dataset")
        values = (self.source_auroc, self.source_brier_improvement, self.source_ece,
                  self.interpolation_auroc, self.interpolation_brier_improvement,
                  self.interpolation_ece)
        if not all(math.isfinite(v) for v in values):
            raise ContractValidationError("occurrence authority metrics are invalid")
        expected = (self.source_auroc >= .9 and self.source_brier_improvement >= .3
                    and self.source_ece <= .15 and self.interpolation_auroc >= .9
                    and self.interpolation_brier_improvement >= .2
                    and self.interpolation_ece <= .15)
        if not isinstance(self.authorized, bool) or not isinstance(self.impulse_authorized, bool):
            raise ContractValidationError("occurrence authority flags are invalid")
        if self.authorized is not expected:
            raise ContractValidationError("occurrence authority contradicts frozen gates")
        if self.impulse_authorized:
            raise ContractValidationError("occurrence authority cannot authorize impulse")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-contact-occurrence-authority/1.0",
                "model_sha256": self.model_sha256, "target_sha256": self.target_sha256,
                "dataset_sha256": self.dataset_sha256, "source_auroc": self.source_auroc,
                "source_brier_improvement": self.source_brier_improvement,
                "source_ece": self.source_ece, "interpolation_auroc": self.interpolation_auroc,
                "interpolation_brier_improvement": self.interpolation_brier_improvement,
                "interpolation_ece": self.interpolation_ece, "authorized": self.authorized,
                "impulse_authorized": self.impulse_authorized}


@dataclass(frozen=True, slots=True)
class ContactOccurrencePrediction:
    force_contact_probability: float
    valid: bool
    reason: str
    model_sha256: str
    authority_sha256: str
    target_sha256: str
    dataset_sha256: str

    def __post_init__(self) -> None:
        if not math.isfinite(self.force_contact_probability) or not 0 <= self.force_contact_probability <= 1:
            raise ContractValidationError("contact occurrence probability is invalid")
        if self.reason not in {"authoritative_model", "insufficient_validation"}:
            raise ContractValidationError("contact occurrence reason is invalid")
        if self.valid is not (self.reason == "authoritative_model"):
            raise ContractValidationError("contact occurrence validity contradicts reason")
        for value, name in ((self.model_sha256, "model"), (self.authority_sha256, "authority"),
                            (self.target_sha256, "target"), (self.dataset_sha256, "dataset")):
            _identity(value, name)

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-contact-occurrence-prediction/1.0",
                "force_contact_probability": self.force_contact_probability, "valid": self.valid,
                "reason": self.reason, "model_sha256": self.model_sha256,
                "authority_sha256": self.authority_sha256, "target_sha256": self.target_sha256,
                "dataset_sha256": self.dataset_sha256}


def dispatch(probability: float, authority: OccurrenceAuthority) -> ContactOccurrencePrediction:
    return ContactOccurrencePrediction(float(probability), authority.authorized,
        "authoritative_model" if authority.authorized else "insufficient_validation",
        authority.model_sha256, artifact_sha256(authority.to_dict()), authority.target_sha256,
        authority.dataset_sha256)


def require_valid(prediction: ContactOccurrencePrediction, *, model_sha256: str,
                  authority: OccurrenceAuthority, target_sha256: str,
                  dataset_sha256: str) -> float:
    expected = (model_sha256, artifact_sha256(authority.to_dict()), target_sha256, dataset_sha256)
    actual = (prediction.model_sha256, prediction.authority_sha256,
              prediction.target_sha256, prediction.dataset_sha256)
    if actual != expected:
        raise ContractValidationError("contact occurrence identities differ")
    if not prediction.valid or not authority.authorized:
        raise ContractValidationError("contact occurrence is not authoritative")
    return prediction.force_contact_probability


def authority_from_dict(payload: Mapping[str, Any]) -> OccurrenceAuthority:
    fields = {"schema_version", "model_sha256", "target_sha256", "dataset_sha256",
              "source_auroc", "source_brier_improvement", "source_ece",
              "interpolation_auroc", "interpolation_brier_improvement",
              "interpolation_ece", "authorized", "impulse_authorized"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-contact-occurrence-authority/1.0":
        raise ContractValidationError("occurrence authority fields differ")
    return OccurrenceAuthority(str(payload["model_sha256"]), str(payload["target_sha256"]),
        str(payload["dataset_sha256"]), float(payload["source_auroc"]),
        float(payload["source_brier_improvement"]), float(payload["source_ece"]),
        float(payload["interpolation_auroc"]), float(payload["interpolation_brier_improvement"]),
        float(payload["interpolation_ece"]), payload["authorized"], payload["impulse_authorized"])


def prediction_from_dict(payload: Mapping[str, Any]) -> ContactOccurrencePrediction:
    fields = {"schema_version", "force_contact_probability", "valid", "reason",
              "model_sha256", "authority_sha256", "target_sha256", "dataset_sha256"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-contact-occurrence-prediction/1.0":
        raise ContractValidationError("contact occurrence prediction fields differ")
    if not isinstance(payload["valid"], bool):
        raise ContractValidationError("contact occurrence validity flag is invalid")
    return ContactOccurrencePrediction(float(payload["force_contact_probability"]), payload["valid"],
        str(payload["reason"]), str(payload["model_sha256"]), str(payload["authority_sha256"]),
        str(payload["target_sha256"]), str(payload["dataset_sha256"]))

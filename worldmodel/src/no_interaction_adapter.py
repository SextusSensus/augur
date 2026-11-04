"""Geometry-bound no-interaction projection for one-step outcomes."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

from .contracts import ContractValidationError
from .physical_outcome_model import validate_input


@dataclass(frozen=True, slots=True)
class NoInteractionContract:
    authority_checkpoint_sha256: str
    object_half_width_m: float
    pusher_radius_m: float

    def __post_init__(self) -> None:
        if (
            len(self.authority_checkpoint_sha256) != 64
            or any(character not in "0123456789abcdef" for character in self.authority_checkpoint_sha256)
            or not math.isfinite(self.object_half_width_m) or self.object_half_width_m <= 0
            or not math.isfinite(self.pusher_radius_m) or self.pusher_radius_m <= 0
        ):
            raise ContractValidationError("no-interaction contract is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": "worldmodel-no-interaction-contract/1.0",
            "authority_checkpoint_sha256": self.authority_checkpoint_sha256,
            "object_half_width_m": self.object_half_width_m,
            "pusher_radius_m": self.pusher_radius_m,
            "condition": "gap_x>0 and object_velocity_x>=0 and action_velocity_x<=0",
            "projection": {"displacement_x_m": 0.0, "contact_probability": 0.0, "force_contact": False, "normal_impulse_n_s": 0.0},
            "units": {"gap_x": "m", "velocity": "m/s", "displacement_x": "m", "impulse": "N*s"},
        }


def eligible(contract: NoInteractionContract, payload: Mapping[str, Any]) -> bool:
    validate_input(payload)
    gap = float(payload["object_position_m"][0]) - contract.object_half_width_m - (float(payload["robot_position_m"][0]) + contract.pusher_radius_m)
    if gap < 0:
        raise ContractValidationError("no-interaction geometry begins overlapped")
    return gap > 0 and float(payload["object_velocity_m_s"][0]) >= 0 and float(payload["action_velocity_m_s"][0]) <= 0


def project(contract: NoInteractionContract, payload: Mapping[str, Any], prediction: Mapping[str, Any]) -> dict[str, Any]:
    fields = {"displacement_x_m", "contact_probability", "force_contact", "normal_impulse_n_s"}
    if not isinstance(prediction, Mapping) or set(prediction) != fields:
        raise ContractValidationError("no-interaction prediction fields differ")
    values = (float(prediction["displacement_x_m"]), float(prediction["contact_probability"]), float(prediction["normal_impulse_n_s"]))
    if not all(math.isfinite(value) for value in values) or not 0 <= values[1] <= 1 or values[2] < 0 or not isinstance(prediction["force_contact"], bool):
        raise ContractValidationError("no-interaction prediction is invalid")
    if eligible(contract, payload):
        return {"displacement_x_m": 0.0, "contact_probability": 0.0, "force_contact": False, "normal_impulse_n_s": 0.0}
    return dict(prediction)


def from_dict(payload: Mapping[str, Any]) -> NoInteractionContract:
    fields = {"schema_version", "authority_checkpoint_sha256", "object_half_width_m", "pusher_radius_m", "condition", "projection", "units"}
    expected_projection = {"displacement_x_m": 0.0, "contact_probability": 0.0, "force_contact": False, "normal_impulse_n_s": 0.0}
    expected_units = {"gap_x": "m", "velocity": "m/s", "displacement_x": "m", "impulse": "N*s"}
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-no-interaction-contract/1.0" or payload.get("condition") != "gap_x>0 and object_velocity_x>=0 and action_velocity_x<=0" or payload.get("projection") != expected_projection or payload.get("units") != expected_units:
        raise ContractValidationError("no-interaction contract fields differ")
    return NoInteractionContract(str(payload["authority_checkpoint_sha256"]), float(payload["object_half_width_m"]), float(payload["pusher_radius_m"]))


__all__ = ["NoInteractionContract", "eligible", "from_dict", "project"]

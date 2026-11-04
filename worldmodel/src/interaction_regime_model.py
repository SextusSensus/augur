"""Observable geometry/motion router for specialized physical transition heads."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .contracts import ContractValidationError
from .factorized_transition_model import FactorizedTransitionModel, from_dict as factorized_from_dict, predict as factorized_predict
from .physical_outcome_model import validate_input

REGIMES = ("lateral_clear", "overlap", "separating", "closing", "separated_nonclosing")


@dataclass(frozen=True, slots=True)
class InteractionRouter:
    object_half_width_m: float
    pusher_radius_m: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.object_half_width_m) or self.object_half_width_m <= 0 or not math.isfinite(self.pusher_radius_m) or self.pusher_radius_m <= 0:
            raise ContractValidationError("interaction router geometry is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-interaction-router/1.0", "object_half_width_m": self.object_half_width_m, "pusher_radius_m": self.pusher_radius_m, "regime_order": list(REGIMES), "equations": {"gap_x": "object_x-object_half_width-(robot_x+pusher_radius)", "lateral_clearance": "abs(object_y-robot_y)-(object_half_width+pusher_radius)", "closure": "action_x*duration-gap_x"}, "rules": ["lateral_clearance>0", "gap_x<=0", "action_x<=0 and object_velocity_x>=0", "closure>0", "otherwise"], "units": {"positions": "m", "velocity": "m/s", "duration": "s", "gap_x": "m", "lateral_clearance": "m", "closure": "m"}}


def route(router: InteractionRouter, payload: Mapping[str, Any]) -> str:
    validate_input(payload); robot = payload["robot_position_m"]; obj = payload["object_position_m"]; velocity = payload["object_velocity_m_s"]; action = payload["action_velocity_m_s"]; duration = float(payload["duration_s"]); extent = router.object_half_width_m + router.pusher_radius_m; gap = float(obj[0]) - router.object_half_width_m - (float(robot[0]) + router.pusher_radius_m); lateral = abs(float(obj[1]) - float(robot[1])) - extent; closure = float(action[0]) * duration - gap
    if lateral > 0:
        return "lateral_clear"
    if gap <= 0:
        return "overlap"
    if float(action[0]) <= 0 and float(velocity[0]) >= 0:
        return "separating"
    if closure > 0:
        return "closing"
    return "separated_nonclosing"


@dataclass(frozen=True, slots=True)
class InteractionRegimeModel:
    router: InteractionRouter
    global_model: FactorizedTransitionModel
    specialists: Mapping[str, FactorizedTransitionModel]
    fallback_reasons: Mapping[str, str]

    def __post_init__(self) -> None:
        if any(name not in REGIMES for name in self.specialists) or set(self.specialists) | set(self.fallback_reasons) != set(REGIMES) or set(self.specialists) & set(self.fallback_reasons):
            raise ContractValidationError("interaction regime model routing map is invalid")

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": "worldmodel-interaction-regime-model/1.0", "router": self.router.to_dict(), "global_model": self.global_model.to_dict(), "specialists": {name: model.to_dict() for name, model in sorted(self.specialists.items())}, "fallback_reasons": dict(sorted(self.fallback_reasons.items()))}


def predict(model: InteractionRegimeModel, inputs: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    outputs = []; routes = []
    for payload in inputs:
        regime = route(model.router, payload); selected = model.specialists.get(regime, model.global_model); outputs.append(factorized_predict(selected, [payload])[0]); routes.append(regime)
    return outputs, routes


def router_from_dict(payload: Mapping[str, Any]) -> InteractionRouter:
    fields = {"schema_version", "object_half_width_m", "pusher_radius_m", "regime_order", "equations", "rules", "units"}
    expected = InteractionRouter(float(payload.get("object_half_width_m", 0)), float(payload.get("pusher_radius_m", 0))) if isinstance(payload, Mapping) else None
    if not isinstance(payload, Mapping) or set(payload) != fields or payload.get("schema_version") != "worldmodel-interaction-router/1.0" or tuple(payload.get("regime_order", ())) != REGIMES or expected is None or payload != expected.to_dict():
        raise ContractValidationError("interaction router fields differ")
    return expected


def from_dict(payload: Mapping[str, Any]) -> InteractionRegimeModel:
    if not isinstance(payload, Mapping) or set(payload) != {"schema_version", "router", "global_model", "specialists", "fallback_reasons"} or payload.get("schema_version") != "worldmodel-interaction-regime-model/1.0" or not isinstance(payload.get("specialists"), Mapping) or not isinstance(payload.get("fallback_reasons"), Mapping):
        raise ContractValidationError("interaction regime checkpoint fields differ")
    return InteractionRegimeModel(router_from_dict(payload["router"]), factorized_from_dict(payload["global_model"]), {str(name): factorized_from_dict(model) for name, model in payload["specialists"].items()}, {str(name): str(reason) for name, reason in payload["fallback_reasons"].items()})


__all__ = ["REGIMES", "InteractionRegimeModel", "InteractionRouter", "from_dict", "predict", "route", "router_from_dict"]

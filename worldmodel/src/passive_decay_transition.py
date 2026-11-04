"""Passive dissipative reference for exactly quiescent action chunks."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence
import numpy as np

from .calibrated_inertial_transition import CalibratedInertialTransition, from_dict as calibrated_from_dict, predict as calibrated_predict
from .contracts import ContractValidationError
from .inertial_phase_transition import inertial_baseline


@dataclass(frozen=True, slots=True)
class PassiveDecayTransition:
    decay_rate_s_inv: float
    model: CalibratedInertialTransition

    def __post_init__(self) -> None:
        if not math.isfinite(self.decay_rate_s_inv) or self.decay_rate_s_inv < 0 or not isinstance(self.model, CalibratedInertialTransition):
            raise ContractValidationError("passive decay transition differs")

    @property
    def duration_s(self) -> float: return self.model.duration_s

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version":"worldmodel-passive-decay-transition/1.0","decay_rate_s_inv":self.decay_rate_s_inv,"model":self.model.to_dict()}


def _quiescent(payload: Mapping[str, Any], action_vectors: np.ndarray) -> bool:
    actions=np.asarray(payload["ordered_actions"],float); length=int(payload["valid_chunk_length"])
    return actions.shape==(10,7) and 1<=length<=4 and bool(np.allclose(actions[:length]@action_vectors,0.0,rtol=0,atol=1e-15))


def passive_baseline(model: PassiveDecayTransition, payloads: Sequence[Mapping[str, Any]]) -> np.ndarray:
    base=inertial_baseline(payloads,model.duration_s); vectors=np.asarray(model.model.model.action_vectors,float); rate=model.decay_rate_s_inv
    for i,payload in enumerate(payloads):
        if not _quiescent(payload,vectors) or rate==0: continue
        velocity=np.asarray(payload["object_velocity_m_s"],float); elapsed=int(payload["valid_chunk_length"])*model.duration_s; factor=math.exp(-rate*elapsed)
        base[i,:2]=velocity*((1-factor)/rate); base[i,2:4]=velocity*factor
    if not np.isfinite(base).all(): raise ContractValidationError("passive decay baseline is invalid")
    return base


def predict(model: PassiveDecayTransition, payloads: Sequence[Mapping[str, Any]]) -> np.ndarray:
    if not payloads: raise ContractValidationError("passive decay inference is empty")
    inertial=inertial_baseline(payloads,model.duration_s); calibrated=calibrated_predict(model.model,payloads); passive=passive_baseline(model,payloads); values=calibrated.copy(); vectors=np.asarray(model.model.model.action_vectors,float)
    for i,payload in enumerate(payloads):
        if _quiescent(payload,vectors): values[i]=passive[i]+(calibrated[i]-inertial[i])
    values[:,4]=np.maximum(0.0,values[:,4])
    if not np.isfinite(values).all(): raise ContractValidationError("passive decay prediction is invalid")
    return values


def from_dict(value: Mapping[str, Any]) -> PassiveDecayTransition:
    if not isinstance(value,Mapping) or set(value)!={"schema_version","decay_rate_s_inv","model"} or value.get("schema_version")!="worldmodel-passive-decay-transition/1.0": raise ContractValidationError("passive decay schema differs")
    return PassiveDecayTransition(float(value["decay_rate_s_inv"]),calibrated_from_dict(value["model"]))


__all__=["PassiveDecayTransition","from_dict","passive_baseline","predict"]

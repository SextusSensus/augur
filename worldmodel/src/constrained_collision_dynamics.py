"""Learned impulse residuals projected through exact planar collision laws."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence
import math
import numpy as np

from .contracts import ContractValidationError


def _case(case: Mapping) -> dict:
    fields = {"case_id", "mass_a_kg", "mass_b_kg", "velocity_a_m_s", "velocity_b_m_s", "normal", "gap_m", "duration_s", "restitution", "friction"}
    if not isinstance(case, Mapping) or set(case) != fields or not isinstance(case["case_id"], str) or not case["case_id"]: raise ContractValidationError("collision case fields differ")
    result = dict(case)
    for key in ("mass_a_kg", "mass_b_kg", "gap_m", "duration_s", "restitution", "friction"):
        if isinstance(case[key], bool) or not isinstance(case[key], (int, float)) or not math.isfinite(case[key]): raise ContractValidationError("collision scalar differs")
    if case["mass_a_kg"] <= 0 or case["mass_b_kg"] <= 0 or case["gap_m"] < 0 or case["duration_s"] <= 0 or not 0 <= case["restitution"] <= 1 or case["friction"] < 0: raise ContractValidationError("collision physical domain differs")
    for key in ("velocity_a_m_s", "velocity_b_m_s", "normal"):
        value = np.asarray(case[key], dtype=float)
        if value.shape != (2,) or not np.isfinite(value).all(): raise ContractValidationError("collision vector differs")
        result[key] = value
    if abs(np.linalg.norm(result["normal"]) - 1) > 1e-10: raise ContractValidationError("collision normal is not unit length")
    return result


def exact_transition(case: Mapping) -> dict:
    c = _case(case); n = c["normal"]; t = np.asarray([-n[1], n[0]]); relative = c["velocity_a_m_s"] - c["velocity_b_m_s"]
    closing, tangential = float(relative @ n), float(relative @ t)
    contact = closing > 0 and closing * c["duration_s"] >= c["gap_m"]
    reduced = 1.0 / (1.0 / c["mass_a_kg"] + 1.0 / c["mass_b_kg"])
    normal_impulse = (1 + c["restitution"]) * reduced * closing if contact else 0.0
    unconstrained_tangent = reduced * tangential
    tangent_impulse = float(np.clip(unconstrained_tangent, -c["friction"] * normal_impulse, c["friction"] * normal_impulse)) if contact else 0.0
    impulse = normal_impulse * n + tangent_impulse * t
    return {"contact": contact, "normal_impulse_n_s": normal_impulse, "tangent_impulse_n_s": tangent_impulse, "velocity_a_m_s": c["velocity_a_m_s"] - impulse / c["mass_a_kg"], "velocity_b_m_s": c["velocity_b_m_s"] + impulse / c["mass_b_kg"]}


def _solve(x, y, ridge=1e-10): return np.linalg.solve(x.T @ x + ridge * np.eye(x.shape[1]), x.T @ y)
def _direct_features(c):
    n=c["normal"]; return np.r_[1.0,c["mass_a_kg"],c["mass_b_kg"],c["restitution"],c["friction"],c["gap_m"],c["velocity_a_m_s"],c["velocity_b_m_s"],n]


@dataclass(frozen=True, slots=True)
class CollisionModel:
    normal_weights: np.ndarray
    tangent_weight: float
    direct_weights: np.ndarray
    fit_cases: int
    def __post_init__(self):
        if np.asarray(self.normal_weights).shape != (2,) or np.asarray(self.direct_weights).shape != (12, 4) or not np.isfinite(np.r_[self.normal_weights, self.tangent_weight, np.asarray(self.direct_weights).ravel()]).all() or self.fit_cases <= 0: raise ContractValidationError("collision model differs")


def fit(cases: Sequence[Mapping]) -> CollisionModel:
    if not cases: raise ContractValidationError("collision fit cases are empty")
    parsed=[_case(c) for c in cases]; targets=[exact_transition(c) for c in cases]
    normal_x=[]; normal_y=[]; tangent_x=[]; tangent_y=[]; direct_x=[]; direct_y=[]
    for c,y in zip(parsed,targets):
        n=c["normal"]; t=np.asarray([-n[1],n[0]]); relative=c["velocity_a_m_s"]-c["velocity_b_m_s"]; closing=max(0.0,float(relative@n)); reduced=1/(1/c["mass_a_kg"]+1/c["mass_b_kg"]); active=float(y["contact"])
        base=active*reduced*closing; normal_x.append([base,base*c["restitution"]]); normal_y.append(y["normal_impulse_n_s"])
        tangent_x.append([active*reduced*float(relative@t)]); tangent_y.append(active*reduced*float(relative@t))
        direct_x.append(_direct_features(c)); direct_y.append(np.r_[y["velocity_a_m_s"]-c["velocity_a_m_s"],y["velocity_b_m_s"]-c["velocity_b_m_s"]])
    return CollisionModel(_solve(np.asarray(normal_x),np.asarray(normal_y)),float(_solve(np.asarray(tangent_x),np.asarray(tangent_y))[0]),_solve(np.asarray(direct_x),np.asarray(direct_y)),len(cases))


def predict(model: CollisionModel, case: Mapping, constrained=True) -> dict:
    c=_case(case)
    if not constrained:
        delta=_direct_features(c)@model.direct_weights
        return {"contact": None,"normal_impulse_n_s": None,"tangent_impulse_n_s": None,"velocity_a_m_s":c["velocity_a_m_s"]+delta[:2],"velocity_b_m_s":c["velocity_b_m_s"]+delta[2:]}
    n=c["normal"];t=np.asarray([-n[1],n[0]]);relative=c["velocity_a_m_s"]-c["velocity_b_m_s"];closing=float(relative@n);contact=closing>0 and closing*c["duration_s"]>=c["gap_m"];reduced=1/(1/c["mass_a_kg"]+1/c["mass_b_kg"])
    base=(reduced*closing if contact else 0.0);jn=max(0.0,float(np.asarray([base,base*c["restitution"]])@model.normal_weights));raw_jt=model.tangent_weight*(reduced*float(relative@t) if contact else 0.0);jt=float(np.clip(raw_jt,-c["friction"]*jn,c["friction"]*jn));impulse=jn*n+jt*t
    return {"contact":contact,"normal_impulse_n_s":jn,"tangent_impulse_n_s":jt,"velocity_a_m_s":c["velocity_a_m_s"]-impulse/c["mass_a_kg"],"velocity_b_m_s":c["velocity_b_m_s"]+impulse/c["mass_b_kg"]}


__all__=["CollisionModel","exact_transition","fit","predict"]

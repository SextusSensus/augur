"""Solver-robust conformal intervals around an exact-equivariant point model."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .reflection_equivariant_transition import ReflectionEquivariantTransition,from_dict as point_from_dict


@dataclass(frozen=True,slots=True)
class SolverRobustUncertainty:
    point_model:ReflectionEquivariantTransition
    radii:tuple[float,float,float,float,float]
    target_coverage:float
    calibration_cases:int
    def __post_init__(self):
        values=np.asarray(self.radii,float)
        if not isinstance(self.point_model,ReflectionEquivariantTransition) or values.shape!=(5,) or not np.isfinite(values).all() or np.any(values<0) or not math.isfinite(self.target_coverage) or not 0<self.target_coverage<1 or self.calibration_cases<=0:raise ContractValidationError("solver-robust uncertainty differs")
        if self.radii[0]!=self.radii[1] or self.radii[2]!=self.radii[3]:raise ContractValidationError("reflection-paired interval radii differ")
    def to_dict(self)->dict[str,Any]:return{"schema_version":"worldmodel-solver-robust-uncertainty/1.0","point_model":self.point_model.to_dict(),"radii":list(self.radii),"target_coverage":self.target_coverage,"calibration_cases":self.calibration_cases,"calibration_role":"source_friction_solver_ensemble"}


def finite_sample_radius(values:Sequence[float],target:float)->float:
    x=np.asarray(values,float)
    if x.ndim!=1 or len(x)==0 or not np.isfinite(x).all() or np.any(x<0) or not math.isfinite(target) or not 0<target<1:raise ContractValidationError("conformal calibration values differ")
    rank=min(len(x),max(1,math.ceil((len(x)+1)*target)));return float(np.sort(x)[rank-1])


def calibrate(point_model:ReflectionEquivariantTransition,residuals:Sequence[Sequence[float]],target:float)->SolverRobustUncertainty:
    values=np.abs(np.asarray(residuals,float))
    if values.ndim!=2 or values.shape[1]!=5 or not np.isfinite(values).all():raise ContractValidationError("solver residual matrix differs")
    raw=[finite_sample_radius(values[:,i],target) for i in range(5)];position=max(raw[0],raw[1]);velocity=max(raw[2],raw[3]);radii=(position,position,velocity,velocity,raw[4]);return SolverRobustUncertainty(point_model,tuple(float(x) for x in radii),float(target),len(values))


def bound_points(model:SolverRobustUncertainty,points:Sequence[Sequence[float]])->tuple[np.ndarray,np.ndarray,np.ndarray]:
    point=np.asarray(points,float)
    if point.ndim!=2 or point.shape[1]!=5 or len(point)==0 or not np.isfinite(point).all() or np.any(point[:,4]<0):raise ContractValidationError("solver point outputs differ")
    r=np.asarray(model.radii,float);low=point-r;high=point+r;low[:,4]=np.maximum(0.0,low[:,4])
    if not np.isfinite(np.c_[point,low,high]).all() or np.any(low>point) or np.any(point>high):raise ContractValidationError("solver interval output differs")
    return point,low,high


def reflect_bounds(low:np.ndarray,high:np.ndarray)->tuple[np.ndarray,np.ndarray]:
    lo=np.asarray(low,float);hi=np.asarray(high,float)
    if lo.shape!=hi.shape or lo.ndim!=2 or lo.shape[1]!=5 or not np.isfinite(np.c_[lo,hi]).all() or np.any(lo>hi):raise ContractValidationError("reflection interval bounds differ")
    rlo=lo.copy();rhi=hi.copy()
    for index in (1,3):rlo[:,index]=-hi[:,index];rhi[:,index]=-lo[:,index]
    return rlo,rhi


def from_dict(value:Mapping[str,Any])->SolverRobustUncertainty:
    fields={"schema_version","point_model","radii","target_coverage","calibration_cases","calibration_role"}
    if not isinstance(value,Mapping) or set(value)!=fields or value.get("schema_version")!="worldmodel-solver-robust-uncertainty/1.0" or value.get("calibration_role")!="source_friction_solver_ensemble":raise ContractValidationError("solver uncertainty schema differs")
    return SolverRobustUncertainty(point_from_dict(value["point_model"]),tuple(float(x) for x in value["radii"]),float(value["target_coverage"]),int(value["calibration_cases"]))


__all__=["SolverRobustUncertainty","bound_points","calibrate","finite_sample_radius","from_dict","reflect_bounds"]

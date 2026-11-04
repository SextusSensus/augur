"""Reflection-orbit conformal intervals dispatched by exact action program."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .reflection_equivariant_transition import ReflectionEquivariantTransition,from_dict as point_from_dict
from .solver_robust_uncertainty import finite_sample_radius


@dataclass(frozen=True,slots=True)
class ProgramConditionalUncertainty:
    point_model:ReflectionEquivariantTransition
    sequences:Mapping[str,tuple[str,...]]
    program_to_orbit:Mapping[str,str]
    radii_by_orbit:Mapping[str,tuple[float,float,float,float,float]]
    target_coverage:float
    calibration_cases:int
    def __post_init__(self):
        names=set(self.sequences)
        if not isinstance(self.point_model,ReflectionEquivariantTransition) or len(names)!=15 or set(self.program_to_orbit)!=names or set(self.program_to_orbit.values())!=set(self.radii_by_orbit) or len({tuple(x) for x in self.sequences.values()})!=15 or any(len(x)!=10 or not all(isinstance(a,str) and a for a in x) for x in self.sequences.values()) or not math.isfinite(self.target_coverage) or not 0<self.target_coverage<1 or self.calibration_cases<=0:raise ContractValidationError("program uncertainty structure differs")
        for radius in self.radii_by_orbit.values():
            x=np.asarray(radius,float)
            if x.shape!=(5,) or not np.isfinite(x).all() or np.any(x<0) or radius[0]!=radius[1] or radius[2]!=radius[3]:raise ContractValidationError("program uncertainty radius differs")
    def to_dict(self)->dict[str,Any]:return{"schema_version":"worldmodel-program-conditional-uncertainty/1.0","point_model":self.point_model.to_dict(),"sequences":{k:list(v) for k,v in sorted(self.sequences.items())},"program_to_orbit":dict(sorted(self.program_to_orbit.items())),"radii_by_orbit":{k:list(v) for k,v in sorted(self.radii_by_orbit.items())},"target_coverage":self.target_coverage,"calibration_cases":self.calibration_cases,"calibration_role":"source_friction_reflection_orbits"}


def orbit_map(reflection_map:Mapping[str,str])->dict[str,str]:
    names=set(reflection_map)
    if not names or set(reflection_map.values())!=names or any(reflection_map.get(v)!=k for k,v in reflection_map.items()):raise ContractValidationError("program reflection map differs")
    return {name:min(name,reflection_map[name]) for name in names}


def calibrate(point_model:ReflectionEquivariantTransition,sequences:Mapping[str,Sequence[str]],reflection_map:Mapping[str,str],programs:Sequence[str],residuals:Sequence[Sequence[float]],target:float)->ProgramConditionalUncertainty:
    values=np.abs(np.asarray(residuals,float));names=list(programs);orbits=orbit_map(reflection_map)
    if values.ndim!=2 or values.shape!=(len(names),5) or not np.isfinite(values).all() or any(name not in sequences for name in names) or set(sequences)!=set(orbits):raise ContractValidationError("program calibration data differs")
    radii={}
    for orbit in sorted(set(orbits.values())):
        rows=values[[orbits[name]==orbit for name in names]]
        if len(rows)==0:raise ContractValidationError("program calibration orbit is empty")
        raw=[finite_sample_radius(rows[:,i],target) for i in range(5)];position=max(raw[:2]);velocity=max(raw[2:4]);radii[orbit]=(position,position,velocity,velocity,raw[4])
    return ProgramConditionalUncertainty(point_model,{k:tuple(v) for k,v in sequences.items()},orbits,radii,float(target),len(names))


def program_names(model:ProgramConditionalUncertainty,action_programs:Sequence[Sequence[str]])->tuple[str,...]:
    lookup={tuple(actions):name for name,actions in model.sequences.items()};result=[]
    for actions in action_programs:
        key=tuple(actions)
        if key not in lookup:raise ContractValidationError("unknown exact action program")
        result.append(lookup[key])
    return tuple(result)


def bound_action_programs(model:ProgramConditionalUncertainty,action_programs:Sequence[Sequence[str]],points:Sequence[Sequence[float]])->tuple[np.ndarray,np.ndarray,np.ndarray]:
    point=np.asarray(points,float);names=program_names(model,action_programs)
    if point.ndim!=2 or point.shape!=(len(names),5) or len(point)==0 or not np.isfinite(point).all() or np.any(point[:,4]<0):raise ContractValidationError("program point outputs differ")
    radii=np.asarray([model.radii_by_orbit[model.program_to_orbit[name]] for name in names]);low=point-radii;high=point+radii;low[:,4]=np.maximum(0.0,low[:,4])
    if not np.isfinite(np.c_[low,high]).all() or np.any(low>point) or np.any(point>high):raise ContractValidationError("program interval bounds differ")
    return point,low,high


def from_dict(value:Mapping[str,Any])->ProgramConditionalUncertainty:
    fields={"schema_version","point_model","sequences","program_to_orbit","radii_by_orbit","target_coverage","calibration_cases","calibration_role"}
    if not isinstance(value,Mapping) or set(value)!=fields or value.get("schema_version")!="worldmodel-program-conditional-uncertainty/1.0" or value.get("calibration_role")!="source_friction_reflection_orbits":raise ContractValidationError("program uncertainty schema differs")
    return ProgramConditionalUncertainty(point_from_dict(value["point_model"]),{k:tuple(v) for k,v in value["sequences"].items()},dict(value["program_to_orbit"]),{k:tuple(float(x) for x in v) for k,v in value["radii_by_orbit"].items()},float(value["target_coverage"]),int(value["calibration_cases"]))


__all__=["ProgramConditionalUncertainty","bound_action_programs","calibrate","from_dict","orbit_map","program_names"]

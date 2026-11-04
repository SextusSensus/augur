"""Reflection-invariant observable risk scaling with split conformal coverage."""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .reflection_equivariant_transition import ReflectionEquivariantTransition,from_dict as point_from_dict
from .solver_robust_uncertainty import finite_sample_radius


FEATURE_NAMES=("point_dx","abs_point_dy","point_speed","point_impulse","action_x_sum","action_abs_y_sum","action_energy","active_actions","lateral_direction_changes",*(f"latent_{i}" for i in range(16)),"relative_x","abs_relative_y")


def observable_features(point:Sequence[float],actions:Sequence[str],action_vectors:Mapping[str,Sequence[float]],latent:Sequence[float],relative:Sequence[float])->np.ndarray:
    p=np.asarray(point,float);z=np.asarray(latent,float);r=np.asarray(relative,float)
    if p.shape!=(5,) or z.shape!=(16,) or r.shape!=(2,) or len(actions)!=10 or any(a not in action_vectors for a in actions) or not np.isfinite(np.r_[p,z,r]).all():raise ContractValidationError("observable risk inputs differ")
    vectors=np.asarray([action_vectors[a] for a in actions],float)
    if vectors.shape!=(10,2) or not np.isfinite(vectors).all():raise ContractValidationError("observable action vectors differ")
    lateral=[int(np.sign(y)) for y in vectors[:,1] if abs(y)>1e-15];changes=sum(a!=b for a,b in zip(lateral,lateral[1:]));active=int(np.sum(np.linalg.norm(vectors,axis=1)>1e-15));result=np.r_[p[0],abs(p[1]),np.linalg.norm(p[2:4]),p[4],vectors[:,0].sum(),np.abs(vectors[:,1]).sum(),np.sum(vectors*vectors),active,changes,z,r[0],abs(r[1])]
    if result.shape!=(len(FEATURE_NAMES),) or not np.isfinite(result).all():raise ContractValidationError("observable risk features differ")
    return result


@dataclass(frozen=True,slots=True)
class ObservableRiskUncertainty:
    point_model:ReflectionEquivariantTransition
    ridge:float
    mean:np.ndarray
    scale:np.ndarray
    coefficients:np.ndarray
    floors:tuple[float,float,float]
    conformal_quantiles:tuple[float,float,float,float,float]
    target_coverage:float
    fit_cases:int
    calibration_cases:int
    def __post_init__(self):
        floors=np.asarray(self.floors,float);q=np.asarray(self.conformal_quantiles,float)
        if not isinstance(self.point_model,ReflectionEquivariantTransition) or not math.isfinite(self.ridge) or self.ridge<=0 or self.mean.shape!=(len(FEATURE_NAMES),) or self.scale.shape!=self.mean.shape or self.coefficients.shape!=(len(FEATURE_NAMES)+1,3) or floors.shape!=(3,) or q.shape!=(5,) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.coefficients,floors,q)) or np.any(self.scale<=0) or np.any(floors<=0) or np.any(q<0) or q[0]!=q[1] or q[2]!=q[3] or not 0<self.target_coverage<1 or self.fit_cases<=0 or self.calibration_cases<=0:raise ContractValidationError("observable risk model differs")
    def to_dict(self)->dict[str,Any]:return{"schema_version":"worldmodel-observable-risk-uncertainty/1.0","point_model":self.point_model.to_dict(),"feature_names":list(FEATURE_NAMES),"ridge":self.ridge,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"coefficients":self.coefficients.tolist(),"floors":list(self.floors),"conformal_quantiles":list(self.conformal_quantiles),"target_coverage":self.target_coverage,"fit_cases":self.fit_cases,"calibration_cases":self.calibration_cases,"fit_role":"source_scale_fit","calibration_role":"disjoint_source_conformal_calibration"}


def fit_scale(point_model:ReflectionEquivariantTransition,features:Sequence[Sequence[float]],residuals:Sequence[Sequence[float]],*,ridge:float,floor_quantile:float):
    x=np.asarray(features,float);e=np.abs(np.asarray(residuals,float))
    if x.ndim!=2 or x.shape[1]!=len(FEATURE_NAMES) or e.shape!=(len(x),5) or len(x)==0 or not np.isfinite(np.c_[x,e]).all() or ridge<=0 or not 0<floor_quantile<1:raise ContractValidationError("risk scale fit data differs")
    heads=np.c_[np.maximum(e[:,0],e[:,1]),np.maximum(e[:,2],e[:,3]),e[:,4]];floors=np.maximum(np.quantile(heads,floor_quantile,axis=0,method="higher"),1e-6);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));pen=np.eye(d.shape[1])*ridge;pen[0,0]=0;coef=np.linalg.solve(d.T@d+pen,d.T@np.log(np.maximum(heads,floors)))
    return mean,scale,coef,tuple(float(v) for v in floors)


def risk_scales(mean,scale,coefficients,floors,features):
    x=np.asarray(features,float);mean=np.asarray(mean,float);scale=np.asarray(scale,float);coef=np.asarray(coefficients,float);floor=np.asarray(floors,float)
    if x.ndim!=2 or x.shape[1]!=len(FEATURE_NAMES) or not np.isfinite(x).all():raise ContractValidationError("risk scale inference differs")
    d=np.column_stack((np.ones(len(x)),(x-mean)/scale));values=np.maximum(np.exp(np.clip(d@coef,-20,20)),floor)
    if values.shape!=(len(x),3) or not np.isfinite(values).all() or np.any(values<=0):raise ContractValidationError("risk scales invalid")
    return values


def fit_and_calibrate(point_model,fit_features,fit_residuals,calibration_features,calibration_residuals,*,ridge,floor_quantile,target):
    mean,scale,coef,floors=fit_scale(point_model,fit_features,fit_residuals,ridge=ridge,floor_quantile=floor_quantile);cal=np.abs(np.asarray(calibration_residuals,float));sc=risk_scales(mean,scale,coef,floors,calibration_features);scores=cal/np.c_[sc[:,0],sc[:,0],sc[:,1],sc[:,1],sc[:,2]];raw=[finite_sample_radius(scores[:,i],target) for i in range(5)];position=max(raw[:2]);velocity=max(raw[2:4]);q=(position,position,velocity,velocity,raw[4]);return ObservableRiskUncertainty(point_model,float(ridge),mean,scale,coef,floors,q,float(target),len(fit_residuals),len(calibration_residuals))


def bound_features(model:ObservableRiskUncertainty,features:Sequence[Sequence[float]],points:Sequence[Sequence[float]]):
    point=np.asarray(points,float);sc=risk_scales(model.mean,model.scale,model.coefficients,model.floors,features)
    if point.shape!=(len(sc),5) or len(point)==0 or not np.isfinite(point).all() or np.any(point[:,4]<0):raise ContractValidationError("risk point outputs differ")
    q=np.asarray(model.conformal_quantiles);radii=np.c_[sc[:,0]*q[0],sc[:,0]*q[1],sc[:,1]*q[2],sc[:,1]*q[3],sc[:,2]*q[4]];low=point-radii;high=point+radii;low[:,4]=np.maximum(0.0,low[:,4])
    if not np.isfinite(np.c_[low,high]).all() or np.any(low>point) or np.any(point>high):raise ContractValidationError("risk interval bounds differ")
    return point,low,high,radii,sc


def from_dict(value:Mapping[str,Any])->ObservableRiskUncertainty:
    fields={"schema_version","point_model","feature_names","ridge","mean","scale","coefficients","floors","conformal_quantiles","target_coverage","fit_cases","calibration_cases","fit_role","calibration_role"}
    if not isinstance(value,Mapping) or set(value)!=fields or value.get("schema_version")!="worldmodel-observable-risk-uncertainty/1.0" or tuple(value.get("feature_names",()))!=FEATURE_NAMES or value.get("fit_role")!="source_scale_fit" or value.get("calibration_role")!="disjoint_source_conformal_calibration":raise ContractValidationError("observable risk schema differs")
    return ObservableRiskUncertainty(point_from_dict(value["point_model"]),float(value["ridge"]),np.asarray(value["mean"],float),np.asarray(value["scale"],float),np.asarray(value["coefficients"],float),tuple(float(x) for x in value["floors"]),tuple(float(x) for x in value["conformal_quantiles"]),float(value["target_coverage"]),int(value["fit_cases"]),int(value["calibration_cases"]))


__all__=["FEATURE_NAMES","ObservableRiskUncertainty","bound_features","fit_and_calibrate","from_dict","observable_features","risk_scales"]

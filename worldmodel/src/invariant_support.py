"""Invariant-aware, source-calibrated support for quantity authority."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping
import numpy as np
from .bounded_prediction import PredictionEnvelope,model_sha256
from .context_mechanism_model import ContextMechanismModel,predict_payload
from .contracts import ContractValidationError
from .quantity_authority import AuthorityEvidence,CombinedDecision,FEATURE_NAMES,QuantityDecision,support_features

@dataclass(frozen=True,slots=True)
class InvariantSupportArtifact:
    mean:np.ndarray; scale:np.ndarray; active:np.ndarray; invariant_std_threshold:float; threshold:float; selection_threshold:float; calibration_threshold:float; selection_quantile:float; calibration_quantile:float
    def __post_init__(self):
        if self.mean.shape!=(12,) or self.scale.shape!=(12,) or self.active.shape!=(12,) or self.active.dtype!=np.bool_: raise ContractValidationError("invariant support dimensions or mask differ")
        if not 0<int(self.active.sum())<12: raise ContractValidationError("invariant support must retain a strict feature subset")
        nums=(self.invariant_std_threshold,self.threshold,self.selection_threshold,self.calibration_threshold,self.selection_quantile,self.calibration_quantile)
        if not np.isfinite(self.mean).all() or not np.isfinite(self.scale).all() or np.any(self.scale<=0) or not all(math.isfinite(x) for x in nums) or min(nums[:4])<=0 or not 0<self.selection_quantile<1 or not 0<self.calibration_quantile<1 or self.threshold!=max(self.selection_threshold,self.calibration_threshold): raise ContractValidationError("invariant support numerics are invalid")
    def to_dict(self): return {"feature_names":list(FEATURE_NAMES),"mean":self.mean.tolist(),"scale":self.scale.tolist(),"active":self.active.tolist(),"active_feature_names":[n for n,a in zip(FEATURE_NAMES,self.active) if a],"invariant_feature_names":[n for n,a in zip(FEATURE_NAMES,self.active) if not a],"invariant_std_threshold":self.invariant_std_threshold,"threshold":self.threshold,"selection_threshold":self.selection_threshold,"calibration_threshold":self.calibration_threshold,"selection_quantile":self.selection_quantile,"calibration_quantile":self.calibration_quantile,"feature_fit_role":"source_selection","coverage_role":"source_calibration"}

def _scores(mean,scale,active,payload): return np.max(np.abs((support_features(payload)[:,active]-mean[active])/scale[active]),axis=1)
def fit_invariant_support(selection:Mapping[str,Any],calibration:Mapping[str,Any],*,invariant_std_threshold:float,scale_floor:float,selection_quantile:float,calibration_quantile:float)->InvariantSupportArtifact:
    controls=(invariant_std_threshold,scale_floor,selection_quantile,calibration_quantile)
    if not all(math.isfinite(x) and x>0 for x in controls) or selection_quantile>=1 or calibration_quantile>=1: raise ContractValidationError("invariant support controls are invalid")
    x=support_features(selection); mean=x.mean(0); std=x.std(0); active=std>invariant_std_threshold; scale=np.maximum(std,scale_floor)
    if not 0<int(active.sum())<12: raise ContractValidationError("invariant classification retained invalid feature count")
    ss=np.max(np.abs((x[:,active]-mean[active])/scale[active]),axis=1); cs=_scores(mean,scale,active,calibration); st=float(np.quantile(ss,selection_quantile,method="higher")); ct=float(np.quantile(cs,calibration_quantile,method="higher"))
    return InvariantSupportArtifact(mean,scale,active,invariant_std_threshold,max(st,ct),st,ct,selection_quantile,calibration_quantile)
def support_scores(artifact:InvariantSupportArtifact,payload:Mapping[str,Any]): return _scores(artifact.mean,artifact.scale,artifact.active,payload)

def dispatch_one(model:ContextMechanismModel,payload:Mapping[str,Any],*,support:InvariantSupportArtifact,authority:AuthorityEvidence,envelope:PredictionEnvelope)->CombinedDecision:
    rb=predict_payload(model,payload); initial=np.asarray(payload["initial_state"],dtype=np.float64)
    if len(rb)!=1 or initial.shape!=(1,7): raise ContractValidationError("dispatch requires one forecast")
    raw=rb[0]; fallback=initial[0,2:6].copy(); score=float(support_scores(support,payload)[0]); pr=[]; vr=[]
    if np.any(raw[:2]<envelope.workspace_min_m) or np.any(raw[:2]>envelope.workspace_max_m): pr.append("workspace")
    if np.linalg.norm(raw[:2]-fallback[:2])>envelope.maximum_displacement_m: pr.append("displacement")
    if np.linalg.norm(raw[2:])>envelope.maximum_speed_m_s: vr.append("speed")
    def make(q,sl,reasons,authorized):
        if reasons: status,why="fallback_physics",tuple(reasons)
        elif score>support.threshold: status,why="fallback_support",("source_support",)
        elif not authorized: status,why="fallback_insufficient_validation",("source_authority",)
        else: status,why="model_dispatched",()
        source=raw if status=="model_dispatched" else fallback
        return QuantityDecision(q,status,why,source[sl].copy(),raw[sl].copy(),fallback[sl].copy())
    return CombinedDecision(make("position",slice(0,2),pr,authority.position_authorized),make("velocity",slice(2,4),vr,authority.velocity_authorized),score,support.threshold,model_sha256(model))

def artifact_from_dict(p:Mapping[str,Any])->InvariantSupportArtifact:
    required={"feature_names","mean","scale","active","active_feature_names","invariant_feature_names","invariant_std_threshold","threshold","selection_threshold","calibration_threshold","selection_quantile","calibration_quantile","feature_fit_role","coverage_role"}
    if not isinstance(p,Mapping) or set(p)!=required or p["feature_names"]!=list(FEATURE_NAMES) or p["feature_fit_role"]!="source_selection" or p["coverage_role"]!="source_calibration": raise ContractValidationError("serialized invariant support fields differ")
    a=InvariantSupportArtifact(np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["active"],dtype=np.bool_),float(p["invariant_std_threshold"]),float(p["threshold"]),float(p["selection_threshold"]),float(p["calibration_threshold"]),float(p["selection_quantile"]),float(p["calibration_quantile"])); expected_active=[n for n,v in zip(FEATURE_NAMES,a.active) if v]; expected_invariant=[n for n,v in zip(FEATURE_NAMES,a.active) if not v]
    if p["active_feature_names"]!=expected_active or p["invariant_feature_names"]!=expected_invariant: raise ContractValidationError("serialized invariant feature names differ")
    return a

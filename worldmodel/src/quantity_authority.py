"""Quantity-specific fail-closed authority for structured physical forecasts."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any, Mapping
import numpy as np
from .bounded_prediction import PredictionEnvelope, model_sha256
from .context_mechanism_model import ContextMechanismModel, predict_payload
from .contracts import ContractValidationError

FEATURE_NAMES=("mean_realized_command_ratio","max_realized_command_ratio","final_object_speed_m_s","max_object_speed_m_s","contact_phase_count","earliest_contact_onset_substep","total_contact_substeps","max_peak_normal_force_n","total_normal_impulse_n_s","max_penetration_m","max_kinetic_energy_j","initial_robot_object_separation_m")
STATUSES={"model_dispatched","fallback_physics","fallback_support","fallback_insufficient_validation"}

@dataclass(frozen=True,slots=True)
class SupportArtifact:
    mean:np.ndarray; scale:np.ndarray; threshold:float; quantile:float
    def __post_init__(self):
        if self.mean.shape!=(12,) or self.scale.shape!=(12,) or not np.isfinite(self.mean).all() or not np.isfinite(self.scale).all() or np.any(self.scale<=0) or not math.isfinite(self.threshold) or self.threshold<=0 or not 0<self.quantile<1: raise ContractValidationError("support artifact is invalid")
    def to_dict(self): return {"feature_names":list(FEATURE_NAMES),"mean":self.mean.tolist(),"scale":self.scale.tolist(),"threshold":self.threshold,"quantile":self.quantile,"fit_role":"source_selection"}

@dataclass(frozen=True,slots=True)
class AuthorityEvidence:
    model_position_rmse_m:float; persistence_position_rmse_m:float; model_velocity_rmse_m_s:float; persistence_velocity_rmse_m_s:float; minimum_improvement_fraction:float; position_authorized:bool; velocity_authorized:bool
    def __post_init__(self):
        v=(self.model_position_rmse_m,self.persistence_position_rmse_m,self.model_velocity_rmse_m_s,self.persistence_velocity_rmse_m_s)
        if not all(math.isfinite(x) and x>=0 for x in v) or min(v[1],v[3])<=0 or not 0<self.minimum_improvement_fraction<1: raise ContractValidationError("authority evidence is invalid")
        b=1-self.minimum_improvement_fraction
        if self.position_authorized!=(v[0]<=b*v[1]) or self.velocity_authorized!=(v[2]<=b*v[3]): raise ContractValidationError("authority flags differ from evidence")
    def to_dict(self): return {"model_position_rmse_m":self.model_position_rmse_m,"persistence_position_rmse_m":self.persistence_position_rmse_m,"model_velocity_rmse_m_s":self.model_velocity_rmse_m_s,"persistence_velocity_rmse_m_s":self.persistence_velocity_rmse_m_s,"minimum_improvement_fraction":self.minimum_improvement_fraction,"position_authorized":self.position_authorized,"velocity_authorized":self.velocity_authorized,"fit_role":"source_calibration"}

@dataclass(frozen=True,slots=True)
class QuantityDecision:
    quantity:str; status:str; reasons:tuple[str,...]; output:np.ndarray; raw_prediction:np.ndarray; fallback:np.ndarray
    def __post_init__(self):
        if self.quantity not in {"position","velocity"} or self.status not in STATUSES or any(x.shape!=(2,) or not np.isfinite(x).all() for x in (self.output,self.raw_prediction,self.fallback)): raise ContractValidationError("quantity decision is invalid")
        if not np.array_equal(self.output,self.raw_prediction if self.status=="model_dispatched" else self.fallback): raise ContractValidationError("quantity output source differs")
    def to_dict(self): return {"quantity":self.quantity,"status":self.status,"reasons":list(self.reasons),"output":self.output.tolist(),"raw_prediction":self.raw_prediction.tolist(),"fallback":self.fallback.tolist()}

@dataclass(frozen=True,slots=True)
class CombinedDecision:
    position:QuantityDecision; velocity:QuantityDecision; support_score:float; support_threshold:float; model_sha256:str
    @property
    def output(self): return np.concatenate((self.position.output,self.velocity.output))
    def __post_init__(self):
        if self.position.quantity!="position" or self.velocity.quantity!="velocity" or not math.isfinite(self.support_score) or self.support_score<0 or not math.isfinite(self.support_threshold) or self.support_threshold<=0 or len(self.model_sha256)!=64: raise ContractValidationError("combined decision is invalid")
    def to_dict(self): return {"position":self.position.to_dict(),"velocity":self.velocity.to_dict(),"output":self.output.tolist(),"support_score":self.support_score,"support_threshold":self.support_threshold,"model_sha256":self.model_sha256}

def support_features(payload:Mapping[str,Any])->np.ndarray:
    if not isinstance(payload,Mapping) or "context" not in payload or "initial_state" not in payload: raise ContractValidationError("support inputs are missing")
    c=np.asarray(payload["context"],dtype=np.float64); initial=np.asarray(payload["initial_state"],dtype=np.float64)
    if c.ndim!=2 or c.shape[1]!=72 or initial.shape!=(len(c),7) or not np.isfinite(c).all() or not np.isfinite(initial).all(): raise ContractValidationError("support inputs are invalid")
    p=c.reshape(len(c),4,18); commanded=np.linalg.norm(p[:,:,7:9],axis=2); realized=np.linalg.norm(p[:,:,9:11],axis=2); ratio=realized/np.maximum(commanded,1e-12); speed=np.linalg.norm(p[:,:,4:6],axis=2); occurred=p[:,:,11]; earliest=np.min(np.where(occurred==1,p[:,:,12],240.),axis=1)
    out=np.column_stack((ratio.mean(1),ratio.max(1),speed[:,-1],speed.max(1),occurred.sum(1),earliest,p[:,:,13].sum(1),p[:,:,14].max(1),p[:,:,15].sum(1),p[:,:,16].max(1),p[:,:,17].max(1),np.linalg.norm(initial[:,:2]-initial[:,2:4],axis=1)))
    if not np.isfinite(out).all(): raise ContractValidationError("support features are non-finite")
    return out

def fit_support(payload:Mapping[str,Any],*,quantile:float,scale_floor:float)->SupportArtifact:
    if not math.isfinite(scale_floor) or scale_floor<=0 or not 0<quantile<1: raise ContractValidationError("support controls are invalid")
    x=support_features(payload); mean=x.mean(0); scale=np.maximum(x.std(0),scale_floor); scores=np.max(np.abs((x-mean)/scale),axis=1)
    return SupportArtifact(mean,scale,float(np.quantile(scores,quantile,method="higher")),quantile)
def support_scores(a:SupportArtifact,payload:Mapping[str,Any])->np.ndarray: return np.max(np.abs((support_features(payload)-a.mean)/a.scale),axis=1)

def authority_from_source(model:ContextMechanismModel,payload:Mapping[str,Any],target:np.ndarray,*,margin:float)->AuthorityEvidence:
    raw=predict_payload(model,payload); initial=np.asarray(payload["initial_state"],dtype=np.float64); target=np.asarray(target,dtype=np.float64)
    if target.shape!=raw.shape: raise ContractValidationError("authority target dimensions differ")
    fallback=initial[:,2:6]; rmse=lambda x:float(np.sqrt(np.mean(np.square(x)))); v=(rmse(raw[:,:2]-target[:,:2]),rmse(fallback[:,:2]-target[:,:2]),rmse(raw[:,2:]-target[:,2:]),rmse(fallback[:,2:]-target[:,2:])); b=1-margin
    return AuthorityEvidence(*v,margin,v[0]<=b*v[1],v[2]<=b*v[3])

def dispatch_one(model:ContextMechanismModel,payload:Mapping[str,Any],*,support:SupportArtifact,authority:AuthorityEvidence,envelope:PredictionEnvelope)->CombinedDecision:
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
        return QuantityDecision(q,status,why,(raw if status=="model_dispatched" else fallback)[sl].copy(),raw[sl].copy(),fallback[sl].copy())
    return CombinedDecision(make("position",slice(0,2),pr,authority.position_authorized),make("velocity",slice(2,4),vr,authority.velocity_authorized),score,support.threshold,model_sha256(model))

def validate_decision_payload(payload:Mapping[str,Any])->None:
    if not isinstance(payload,Mapping) or set(payload)!={"position","velocity","output","support_score","support_threshold","model_sha256"}: raise ContractValidationError("combined fields differ")
    def parse(r):
        if set(r)!={"quantity","status","reasons","output","raw_prediction","fallback"}: raise ContractValidationError("quantity fields differ")
        return QuantityDecision(str(r["quantity"]),str(r["status"]),tuple(map(str,r["reasons"])),np.asarray(r["output"],float),np.asarray(r["raw_prediction"],float),np.asarray(r["fallback"],float))
    d=CombinedDecision(parse(payload["position"]),parse(payload["velocity"]),float(payload["support_score"]),float(payload["support_threshold"]),str(payload["model_sha256"]))
    if not np.array_equal(np.asarray(payload["output"],float),d.output): raise ContractValidationError("combined output differs")

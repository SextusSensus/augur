"""Identity-bound joint physical forecast with enforced partial consumption."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError

QUANTITIES=("position","velocity","force_contact_probability")
REASONS={"authoritative_model","authoritative_physics","insufficient_validation","physical_rejection","support_rejection"}
VALID_REASONS={"authoritative_model","authoritative_physics"}
def identity(x,name):
 if not isinstance(x,str) or len(x)!=64 or any(c not in "0123456789abcdef" for c in x):raise ContractValidationError(f"joint {name} identity is invalid")
 return x
@dataclass(frozen=True,slots=True)
class JointQuantity:
 quantity:str;value:np.ndarray;valid:bool;reason:str;component_sha256:str;authority_sha256:str
 def __post_init__(self):
  if self.quantity not in QUANTITIES or self.reason not in REASONS or not isinstance(self.valid,bool) or self.valid!=(self.reason in VALID_REASONS):raise ContractValidationError("joint quantity validity or provenance is invalid")
  shape=(1,) if self.quantity=="force_contact_probability" else (2,)
  if self.value.shape!=shape or not np.isfinite(self.value).all():raise ContractValidationError("joint quantity value is invalid")
  if self.quantity=="force_contact_probability" and not 0<=self.value[0]<=1:raise ContractValidationError("joint contact probability is unbounded")
  identity(self.component_sha256,"component");identity(self.authority_sha256,"authority")
 def to_dict(self):return {"quantity":self.quantity,"value":self.value.tolist(),"valid":self.valid,"reason":self.reason,"component_sha256":self.component_sha256,"authority_sha256":self.authority_sha256}
@dataclass(frozen=True,slots=True)
class JointPhysicalForecast:
 position:JointQuantity;velocity:JointQuantity;force_contact_probability:JointQuantity;dataset_sha256:str;horizon_s:float
 def __post_init__(self):
  if tuple(x.quantity for x in (self.position,self.velocity,self.force_contact_probability))!=QUANTITIES:raise ContractValidationError("joint forecast quantities differ")
  identity(self.dataset_sha256,"dataset")
  if not math.isfinite(self.horizon_s) or self.horizon_s<=0:raise ContractValidationError("joint forecast horizon is invalid")
 def to_dict(self):return {"schema_version":"worldmodel-joint-physical-forecast/1.0","position":self.position.to_dict(),"velocity":self.velocity.to_dict(),"force_contact_probability":self.force_contact_probability.to_dict(),"dataset_sha256":self.dataset_sha256,"horizon_s":self.horizon_s}
def require_valid(forecast:JointPhysicalForecast,required:Sequence[str],*,dataset_sha256:str,horizon_s:float,identities:Mapping[str,tuple[str,str]]):
 if not isinstance(required,Sequence) or isinstance(required,(str,bytes)) or not required or len(set(required))!=len(required) or any(q not in QUANTITIES for q in required):raise ContractValidationError("joint required quantities are invalid")
 if forecast.dataset_sha256!=dataset_sha256 or forecast.horizon_s!=horizon_s:raise ContractValidationError("joint forecast dataset or horizon differs")
 if not isinstance(identities,Mapping) or set(identities)!=set(QUANTITIES):raise ContractValidationError("joint expected identities differ")
 out={}
 for q in required:
  row=getattr(forecast,q);expected=identities[q]
  if not isinstance(expected,tuple) or len(expected)!=2 or (row.component_sha256,row.authority_sha256)!=expected:raise ContractValidationError(f"joint '{q}' identity differs")
  if not row.valid:raise ContractValidationError(f"joint '{q}' is not authoritative: {row.reason}")
  out[q]=row.value.copy()
 return out
def forecast_from_dict(p:Mapping[str,Any])->JointPhysicalForecast:
 fields={"schema_version",*QUANTITIES,"dataset_sha256","horizon_s"}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get("schema_version")!="worldmodel-joint-physical-forecast/1.0":raise ContractValidationError("joint forecast fields differ")
 def parse(x):
  f={"quantity","value","valid","reason","component_sha256","authority_sha256"}
  if not isinstance(x,Mapping) or set(x)!=f or not isinstance(x.get("valid"),bool):raise ContractValidationError("joint quantity fields differ")
  return JointQuantity(str(x["quantity"]),np.asarray(x["value"],float),x["valid"],str(x["reason"]),str(x["component_sha256"]),str(x["authority_sha256"]))
 return JointPhysicalForecast(parse(p["position"]),parse(p["velocity"]),parse(p["force_contact_probability"]),str(p["dataset_sha256"]),float(p["horizon_s"]))

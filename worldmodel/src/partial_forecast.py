"""Validity-aware partial forecast contract with enforced consumption."""
from __future__ import annotations
import hashlib,json
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .quantity_authority import CombinedDecision

REASON_BY_STATUS={"model_dispatched":"authoritative_model","fallback_physics":"physical_rejection","fallback_support":"support_rejection","fallback_insufficient_validation":"insufficient_validation"}
AUTHORITATIVE_REASONS={"authoritative_model","authoritative_physics"}

def artifact_sha256(payload:Mapping[str,Any])->str:
    try: encoded=(json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    except (TypeError,ValueError) as e: raise ContractValidationError("artifact identity payload is invalid") from e
    return hashlib.sha256(encoded).hexdigest()

@dataclass(frozen=True,slots=True)
class PartialQuantity:
    quantity:str; value:np.ndarray; valid:bool; reason:str; raw_prediction:np.ndarray; placeholder:np.ndarray
    def __post_init__(self):
        if self.quantity not in {"position","velocity"} or self.reason not in set(REASON_BY_STATUS.values())|{"authoritative_physics"}: raise ContractValidationError("partial quantity label or reason is invalid")
        if any(x.shape!=(2,) or not np.isfinite(x).all() for x in (self.value,self.raw_prediction,self.placeholder)): raise ContractValidationError("partial quantity arrays are invalid")
        if self.valid!=(self.reason in AUTHORITATIVE_REASONS): raise ContractValidationError("partial validity contradicts reason")
        expected=self.raw_prediction if self.valid else self.placeholder
        if not np.array_equal(self.value,expected): raise ContractValidationError("partial value differs from required source")
    def to_dict(self): return {"quantity":self.quantity,"value":self.value.tolist(),"valid":self.valid,"reason":self.reason,"raw_prediction":self.raw_prediction.tolist(),"placeholder":self.placeholder.tolist()}

@dataclass(frozen=True,slots=True)
class PartialForecast:
    position:PartialQuantity; velocity:PartialQuantity; model_sha256:str; support_sha256:str; authority_sha256:str; envelope_sha256:str
    def __post_init__(self):
        if self.position.quantity!="position" or self.velocity.quantity!="velocity": raise ContractValidationError("partial forecast quantities differ")
        if any(not isinstance(x,str) or len(x)!=64 for x in (self.model_sha256,self.support_sha256,self.authority_sha256,self.envelope_sha256)): raise ContractValidationError("partial forecast identity is invalid")
    def to_dict(self): return {"position":self.position.to_dict(),"velocity":self.velocity.to_dict(),"model_sha256":self.model_sha256,"support_sha256":self.support_sha256,"authority_sha256":self.authority_sha256,"envelope_sha256":self.envelope_sha256}

def from_dispatch(decision:CombinedDecision,*,support_payload:Mapping[str,Any],authority_payload:Mapping[str,Any],envelope_payload:Mapping[str,Any])->PartialForecast:
    def make(row): return PartialQuantity(row.quantity,row.output.copy(),row.status=="model_dispatched",REASON_BY_STATUS[row.status],row.raw_prediction.copy(),row.fallback.copy())
    return PartialForecast(make(decision.position),make(decision.velocity),decision.model_sha256,artifact_sha256(support_payload),artifact_sha256(authority_payload),artifact_sha256(envelope_payload))

def require_valid(forecast:PartialForecast,required:Sequence[str])->dict[str,np.ndarray]:
    if not isinstance(required,Sequence) or isinstance(required,(str,bytes)) or not required: raise ContractValidationError("required quantities must be a nonempty sequence")
    if len(set(required))!=len(required) or any(q not in {"position","velocity"} for q in required): raise ContractValidationError("required quantities contain duplicate or unknown names")
    out={}
    for q in required:
        row=getattr(forecast,q)
        if not row.valid: raise ContractValidationError(f"required quantity '{q}' is not authoritative: {row.reason}")
        out[q]=row.value.copy()
    return out

def forecast_from_dict(p:Mapping[str,Any])->PartialForecast:
    required={"position","velocity","model_sha256","support_sha256","authority_sha256","envelope_sha256"}
    if not isinstance(p,Mapping) or set(p)!=required: raise ContractValidationError("partial forecast fields differ")
    def parse(r):
        fields={"quantity","value","valid","reason","raw_prediction","placeholder"}
        if not isinstance(r,Mapping) or set(r)!=fields or not isinstance(r["valid"],bool): raise ContractValidationError("partial quantity fields differ")
        return PartialQuantity(str(r["quantity"]),np.asarray(r["value"],float),r["valid"],str(r["reason"]),np.asarray(r["raw_prediction"],float),np.asarray(r["placeholder"],float))
    return PartialForecast(parse(p["position"]),parse(p["velocity"]),str(p["model_sha256"]),str(p["support_sha256"]),str(p["authority_sha256"]),str(p["envelope_sha256"]))

def require_identities(forecast:PartialForecast,*,model_sha256:str,support_payload:Mapping[str,Any],authority_payload:Mapping[str,Any],envelope_payload:Mapping[str,Any])->None:
    expected=(model_sha256,artifact_sha256(support_payload),artifact_sha256(authority_payload),artifact_sha256(envelope_payload)); actual=(forecast.model_sha256,forecast.support_sha256,forecast.authority_sha256,forecast.envelope_sha256)
    if actual!=expected: raise ContractValidationError("partial forecast identity differs")

"""Immutable semantics for force-bearing contact targets."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping
from .contracts import ContractValidationError

@dataclass(frozen=True,slots=True)
class ForceContactArtifact:
    impulse_threshold_n_s:float;dataset_sha256:str;inequality:str="greater_than_or_equal";unit:str="N_s";semantic_version:str="force-bearing-contact/1.0"
    def __post_init__(self):
        if not math.isfinite(self.impulse_threshold_n_s) or self.impulse_threshold_n_s<=0 or self.inequality!="greater_than_or_equal" or self.unit!="N_s" or self.semantic_version!="force-bearing-contact/1.0" or not isinstance(self.dataset_sha256,str) or len(self.dataset_sha256)!=64:raise ContractValidationError("force-contact artifact is invalid")
    def to_dict(self):return {"schema_version":"worldmodel-force-contact-artifact/1.0","impulse_threshold_n_s":self.impulse_threshold_n_s,"dataset_sha256":self.dataset_sha256,"inequality":self.inequality,"unit":self.unit,"semantic_version":self.semantic_version}
def artifact_from_dict(p:Mapping[str,Any])->ForceContactArtifact:
    required={"schema_version","impulse_threshold_n_s","dataset_sha256","inequality","unit","semantic_version"}
    if not isinstance(p,Mapping) or set(p)!=required or p["schema_version"]!="worldmodel-force-contact-artifact/1.0":raise ContractValidationError("force-contact artifact fields differ")
    return ForceContactArtifact(float(p["impulse_threshold_n_s"]),str(p["dataset_sha256"]),str(p["inequality"]),str(p["unit"]),str(p["semantic_version"]))
def label(artifact:ForceContactArtifact,impulse_n_s:float)->bool:
    if isinstance(impulse_n_s,bool):raise ContractValidationError("force-contact impulse must be numeric")
    value=float(impulse_n_s)
    if not math.isfinite(value) or value<0:raise ContractValidationError("force-contact impulse is invalid")
    return value>=artifact.impulse_threshold_n_s
def validate_target_request(payload:Mapping[str,Any])->float:
    if not isinstance(payload,Mapping) or set(payload)!={"future_normal_impulse_n_s"}:raise ContractValidationError("force-contact target request fields differ")
    value=float(payload["future_normal_impulse_n_s"])
    if not math.isfinite(value) or value<0:raise ContractValidationError("force-contact target impulse is invalid")
    return value

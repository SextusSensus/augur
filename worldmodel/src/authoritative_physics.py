"""Identity-bound authoritative analytic velocity forecast component."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
from .partial_forecast import PartialForecast,PartialQuantity,artifact_sha256
from .velocity_substrate import SupportRanges,VelocityEpisode,baseline_payload,features,physics_decay

@dataclass(frozen=True,slots=True)
class PhysicsVelocityArtifact:
    formula_version:str;protocol:str;diagnostic_duration_s:float;forecast_duration_s:float;maximum_speed_m_s:float;dataset_sha256:str;evidence_sha256:str;support_sha256:str
    def __post_init__(self):
        if self.formula_version!="finite-difference-clamped/1.0" or self.protocol!="worldmodel-mechanism-jsonl/1.0":raise ContractValidationError("physics velocity formula or protocol differs")
        if not all(math.isfinite(x) and x>0 for x in (self.diagnostic_duration_s,self.forecast_duration_s,self.maximum_speed_m_s)):raise ContractValidationError("physics velocity durations or envelope are invalid")
        if any(not isinstance(x,str) or len(x)!=64 for x in (self.dataset_sha256,self.evidence_sha256,self.support_sha256)):raise ContractValidationError("physics velocity lineage identity is invalid")
    def to_dict(self):return {"schema_version":"worldmodel-authoritative-physics-velocity/1.0","formula_version":self.formula_version,"protocol":self.protocol,"diagnostic_duration_s":self.diagnostic_duration_s,"forecast_duration_s":self.forecast_duration_s,"maximum_speed_m_s":self.maximum_speed_m_s,"dataset_sha256":self.dataset_sha256,"evidence_sha256":self.evidence_sha256,"support_sha256":self.support_sha256}

def artifact_from_dict(p:Mapping[str,Any])->PhysicsVelocityArtifact:
    required={"schema_version","formula_version","protocol","diagnostic_duration_s","forecast_duration_s","maximum_speed_m_s","dataset_sha256","evidence_sha256","support_sha256"}
    if not isinstance(p,Mapping) or set(p)!=required or p["schema_version"]!="worldmodel-authoritative-physics-velocity/1.0":raise ContractValidationError("physics velocity artifact fields differ")
    return PhysicsVelocityArtifact(str(p["formula_version"]),str(p["protocol"]),float(p["diagnostic_duration_s"]),float(p["forecast_duration_s"]),float(p["maximum_speed_m_s"]),str(p["dataset_sha256"]),str(p["evidence_sha256"]),str(p["support_sha256"]))

def dispatch(artifact:PhysicsVelocityArtifact,support:SupportRanges,episode:VelocityEpisode)->PartialForecast:
    if episode.diagnostic_duration_s!=artifact.diagnostic_duration_s or episode.forecast_duration_s!=artifact.forecast_duration_s:raise ContractValidationError("episode durations differ from physics artifact")
    if artifact.support_sha256!=artifact_sha256(support.to_dict()):raise ContractValidationError("physics artifact support identity differs")
    raw=physics_decay(baseline_payload(episode));placeholder=episode.initial_velocity.copy();x=features(episode);inside=bool(np.all((x>=support.low)&(x<=support.high)))
    if not inside:reason="support_rejection"
    elif np.linalg.norm(raw)>artifact.maximum_speed_m_s:reason="physical_rejection"
    else:reason="authoritative_physics"
    valid=reason=="authoritative_physics";velocity=PartialQuantity("velocity",raw.copy() if valid else placeholder.copy(),valid,reason,raw.copy(),placeholder.copy());position=PartialQuantity("position",np.zeros(2),False,"insufficient_validation",np.zeros(2),np.zeros(2));payload=artifact.to_dict();return PartialForecast(position,velocity,artifact_sha256(payload),artifact.support_sha256,artifact_sha256(payload),artifact_sha256({"maximum_speed_m_s":artifact.maximum_speed_m_s}))

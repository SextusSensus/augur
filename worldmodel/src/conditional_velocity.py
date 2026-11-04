"""Observable-region conditional authority for learned velocity residuals."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Sequence
import numpy as np
from .contracts import ContractValidationError
from .physics_residual_velocity import PhysicsResidualVelocityModel,predict
from .velocity_substrate import VelocityEpisode,baseline_payload,physics_decay

def observed_deceleration(e:VelocityEpisode)->float:return float(np.linalg.norm((e.initial_velocity-e.pulse_velocity)/e.diagnostic_duration_s))

@dataclass(frozen=True,slots=True)
class RegionalAuthority:
    edges:np.ndarray;counts:np.ndarray;hybrid_rmse:np.ndarray;physics_rmse:np.ndarray;authorized:np.ndarray;minimum_count:int;minimum_improvement_fraction:float
    def __post_init__(self):
        bins=len(self.edges)-1
        if self.edges.ndim!=1 or bins<2 or self.counts.shape!=(bins,) or self.hybrid_rmse.shape!=(bins,) or self.physics_rmse.shape!=(bins,) or self.authorized.shape!=(bins,) or self.authorized.dtype!=np.bool_:raise ContractValidationError("regional authority dimensions differ")
        if not np.isfinite(self.edges).all() or np.any(np.diff(self.edges)<=0) or not np.isfinite(self.hybrid_rmse).all() or not np.isfinite(self.physics_rmse).all() or np.any(self.hybrid_rmse<0) or np.any(self.physics_rmse<=0) or np.any(self.counts<0) or self.minimum_count<=0 or not 0<self.minimum_improvement_fraction<1:raise ContractValidationError("regional authority numerics are invalid")
        expected=(self.counts>=self.minimum_count)&(self.hybrid_rmse<=(1-self.minimum_improvement_fraction)*self.physics_rmse)
        if not np.array_equal(expected,self.authorized):raise ContractValidationError("regional authority flags differ from evidence")
    def to_dict(self):return {"edges_m_s2":self.edges.tolist(),"counts":self.counts.tolist(),"hybrid_rmse_m_s":self.hybrid_rmse.tolist(),"physics_rmse_m_s":self.physics_rmse.tolist(),"authorized":self.authorized.tolist(),"minimum_count":self.minimum_count,"minimum_improvement_fraction":self.minimum_improvement_fraction,"edge_fit_role":"source_fit","authority_role":"source_calibration","observable":"finite_difference_deceleration_magnitude"}

def fit_edges(episodes:Sequence[VelocityEpisode],quantiles:Sequence[float])->np.ndarray:
    q=np.asarray(quantiles,float)
    if not episodes or any(e.role!="fit" for e in episodes) or q.ndim!=1 or len(q)<3 or q[0]!=0 or q[-1]!=1 or np.any(np.diff(q)<=0):raise ContractValidationError("regional edge fitting inputs are invalid")
    values=np.asarray([observed_deceleration(e) for e in episodes]);edges=np.quantile(values,q,method="linear");edges[0]=np.nextafter(edges[0],-np.inf);edges[-1]=np.nextafter(edges[-1],np.inf)
    if np.any(np.diff(edges)<=0):raise ContractValidationError("regional quantile edges overlap")
    return edges
def bin_indices(edges:np.ndarray,episodes:Sequence[VelocityEpisode])->np.ndarray:
    edges=np.asarray(edges,float)
    if edges.ndim!=1 or len(edges)<3 or not np.isfinite(edges).all() or np.any(np.diff(edges)<=0):raise ContractValidationError("regional bin edges are invalid")
    values=np.asarray([observed_deceleration(e) for e in episodes]);idx=np.searchsorted(edges[1:-1],values,side="right")
    if np.any(values<edges[0]) or np.any(values>edges[-1]):raise ContractValidationError("observable lies outside regional bins")
    return idx
def calibrate(model:PhysicsResidualVelocityModel,edges:np.ndarray,episodes:Sequence[VelocityEpisode],*,minimum_count:int,minimum_improvement_fraction:float)->RegionalAuthority:
    if not episodes or any(e.role!="calibration" for e in episodes):raise ContractValidationError("regional authority requires source calibration")
    idx=bin_indices(edges,episodes);raw=predict(model,episodes);target=np.stack([e.target_velocity for e in episodes]);physics=np.stack([physics_decay(baseline_payload(e)) for e in episodes]);n=len(edges)-1;counts=np.zeros(n,dtype=np.int64);hr=np.zeros(n);pr=np.zeros(n)
    for b in range(n):
        mask=idx==b;counts[b]=int(mask.sum())
        if not mask.any():raise ContractValidationError("regional calibration bin is empty")
        hr[b]=np.sqrt(np.mean((raw[mask]-target[mask])**2));pr[b]=np.sqrt(np.mean((physics[mask]-target[mask])**2))
    auth=(counts>=minimum_count)&(hr<=(1-minimum_improvement_fraction)*pr);return RegionalAuthority(np.asarray(edges,float),counts,hr,pr,auth,int(minimum_count),float(minimum_improvement_fraction))
def artifact_from_dict(p:dict[str,Any])->RegionalAuthority:
    required={"edges_m_s2","counts","hybrid_rmse_m_s","physics_rmse_m_s","authorized","minimum_count","minimum_improvement_fraction","edge_fit_role","authority_role","observable"}
    if not isinstance(p,dict) or set(p)!=required or p["edge_fit_role"]!="source_fit" or p["authority_role"]!="source_calibration" or p["observable"]!="finite_difference_deceleration_magnitude":raise ContractValidationError("regional authority fields differ")
    return RegionalAuthority(np.asarray(p["edges_m_s2"],float),np.asarray(p["counts"],dtype=np.int64),np.asarray(p["hybrid_rmse_m_s"],float),np.asarray(p["physics_rmse_m_s"],float),np.asarray(p["authorized"],dtype=np.bool_),int(p["minimum_count"]),float(p["minimum_improvement_fraction"]))

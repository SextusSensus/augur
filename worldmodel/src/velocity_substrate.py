"""Mechanism-balanced moving-boundary velocity identification substrate."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .mechanism_substrate import SubstrateClient,SubstrateParameters

@dataclass(frozen=True,slots=True)
class VelocityEpisode:
    episode_id:str; seed:int; paired_index:int; role:str; friction:float; pulse_velocity:np.ndarray; initial_velocity:np.ndarray; target_velocity:np.ndarray; impulse_n_s:float; diagnostic_duration_s:float; forecast_duration_s:float; phases:tuple[dict[str,Any],...]
    def __post_init__(self):
        if not self.episode_id or self.seed<0 or self.paired_index<0 or self.role not in {"fit","selection","calibration","interpolation_test"} or not 0<=self.friction<=5:raise ContractValidationError("velocity episode identity is invalid")
        if any(x.shape!=(2,) or not np.isfinite(x).all() for x in (self.pulse_velocity,self.initial_velocity,self.target_velocity)) or not math.isfinite(self.impulse_n_s) or self.impulse_n_s<0 or self.diagnostic_duration_s<=0 or self.forecast_duration_s<=0 or len(self.phases)!=5:raise ContractValidationError("velocity episode values are invalid")
        names=[p.get("phase") for p in self.phases]
        if names!=["settle","approach","pulse","diagnostic","forecast"]:raise ContractValidationError("velocity phase order differs")

def simulate(client:SubstrateClient,*,episode_id:str,seed:int,paired_index:int,role:str,friction:float,diagnostic_duration_s:float,forecast_duration_s:float)->VelocityEpisode:
    rng=np.random.default_rng(900000+paired_index);y=float(rng.uniform(-.006,.006));lateral=float(rng.uniform(-.08,.08));params=SubstrateParameters(f"friction-{friction:.2f}",lateral_friction=friction)
    init=client.request({"op":"init","robot_position_m":[-.20,y],"object_position_m":[0.,y],**params.payload(),"max_speed_m_s":1.5,"workspace_half_extent_m":2.0})
    if init.get("protocol")!="worldmodel-mechanism-jsonl/1.0" or init.get("engine")!="PyBullet" or init.get("fixed_dt_s")!=1/240 or not init.get("persistent_object_velocity"):raise ContractValidationError("velocity substrate simulator contract differs")
    commands=[("settle",[0.,0.],.2),("approach",[.60,0.],.2),("pulse",[1.20,lateral],.1),("diagnostic",[0.,0.],diagnostic_duration_s),("forecast",[0.,0.],forecast_duration_s)];ph=[]
    for name,velocity,duration in commands:
        row=client.request({"op":"step","velocity_m_s":velocity,"duration_s":duration});ph.append({"phase":name,**row})
    pulse=np.asarray(ph[2]["state"]["object_linear_velocity_m_s"][:2],float);initial=np.asarray(ph[3]["state"]["object_linear_velocity_m_s"][:2],float);target=np.asarray(ph[4]["state"]["object_linear_velocity_m_s"][:2],float);impulse=float(sum(p["contact"]["normal_impulse_n_s"] for p in ph[:4]));episode=VelocityEpisode(episode_id,seed,paired_index,role,float(friction),pulse,initial,target,impulse,float(diagnostic_duration_s),float(forecast_duration_s),tuple(ph));validate_trace(episode);return episode

def validate_trace(e:VelocityEpisode)->None:
    steps=-1;time=-1.;energy=[]
    for p in e.phases:
        if p.get("status")!="ok" or p["physics_steps"]<=steps or p["time_s"]<=time:raise ContractValidationError("velocity trace time is invalid")
        steps=p["physics_steps"];time=p["time_s"];state=p["state"];values=(*state["robot_position_m"],*state["object_position_m"],*state["object_linear_velocity_m_s"],*state["object_angular_velocity_rad_s"],p["kinetic_energy_j"],p["maximum_kinetic_energy_j"])
        if not all(math.isfinite(float(x)) for x in values) or p["kinetic_energy_j"]<0 or p["maximum_kinetic_energy_j"]<0:raise ContractValidationError("velocity trace numerics are invalid")
        energy.append(p["maximum_kinetic_energy_j"])

def baseline_payload(e:VelocityEpisode)->dict[str,Any]:return {"pulse_velocity_m_s":e.pulse_velocity.tolist(),"initial_velocity_m_s":e.initial_velocity.tolist(),"diagnostic_duration_s":e.diagnostic_duration_s,"forecast_duration_s":e.forecast_duration_s}
def physics_decay(payload:Mapping[str,Any])->np.ndarray:
    required={"pulse_velocity_m_s","initial_velocity_m_s","diagnostic_duration_s","forecast_duration_s"}
    if not isinstance(payload,Mapping) or set(payload)!=required:raise ContractValidationError("velocity baseline fields differ")
    vp=np.asarray(payload["pulse_velocity_m_s"],float);v0=np.asarray(payload["initial_velocity_m_s"],float);dt=float(payload["diagnostic_duration_s"]);h=float(payload["forecast_duration_s"])
    if vp.shape!=(2,) or v0.shape!=(2,) or not np.isfinite(vp).all() or not np.isfinite(v0).all() or not math.isfinite(dt) or not math.isfinite(h) or dt<=0 or h<=0:raise ContractValidationError("velocity baseline inputs are invalid")
    predicted=v0+(v0-vp)/dt*h
    if np.linalg.norm(v0)<1e-12 or np.dot(predicted,v0)<=0:return np.zeros(2)
    return predicted
def features(e:VelocityEpisode)->np.ndarray:
    acceleration=(e.initial_velocity-e.pulse_velocity)/e.diagnostic_duration_s
    return np.asarray((np.linalg.norm(e.pulse_velocity),np.linalg.norm(e.initial_velocity),np.linalg.norm(acceleration),e.impulse_n_s),float)

@dataclass(frozen=True,slots=True)
class SupportRanges:
    low:np.ndarray;high:np.ndarray;expansion_fraction:float
    def __post_init__(self):
        if self.low.shape!=(4,) or self.high.shape!=(4,) or not np.isfinite(self.low).all() or not np.isfinite(self.high).all() or np.any(self.high<=self.low) or not 0<=self.expansion_fraction<=1:raise ContractValidationError("velocity support ranges are invalid")
    def to_dict(self):return {"feature_names":["pulse_speed_m_s","boundary_speed_m_s","estimated_deceleration_m_s2","contact_impulse_n_s"],"low":self.low.tolist(),"high":self.high.tolist(),"expansion_fraction":self.expansion_fraction,"fit_role":"source_fit"}
def fit_ranges(episodes:Sequence[VelocityEpisode],fraction:float)->SupportRanges:
    if not episodes or any(e.role!="fit" for e in episodes) or not math.isfinite(fraction) or not 0<=fraction<=1:raise ContractValidationError("velocity support fitting inputs are invalid")
    x=np.stack([features(e) for e in episodes]);lo=x.min(0);hi=x.max(0);span=hi-lo;span[span<=1e-12]=np.maximum(np.abs(lo[span<=1e-12])*.01,1e-9);return SupportRanges(lo-fraction*span,hi+fraction*span,float(fraction))
def coverage(ranges:SupportRanges,episodes:Sequence[VelocityEpisode])->float:
    if not episodes:raise ContractValidationError("velocity support coverage requires episodes")
    x=np.stack([features(e) for e in episodes]);return float(np.mean(np.all((x>=ranges.low)&(x<=ranges.high),axis=1)))

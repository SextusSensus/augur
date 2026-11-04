"""Matched future-action intervention substrate for contact identification."""
from __future__ import annotations
import hashlib,json,math
from dataclasses import dataclass
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
from .mechanism_substrate import SubstrateClient,SubstrateParameters

ACTIONS={"retract":(-.50,0.),"idle":(0.,0.),"chase":(1.20,0.),"fast_chase":(1.50,0.)}
ACTION_NAMES=("retract","idle","chase","fast_chase","lateral_chase")

def action_vector(name:str,paired_index:int)->tuple[float,float]:
    if name in ACTIONS:return ACTIONS[name]
    if name=="lateral_chase":return (1.20,.45 if paired_index%2==0 else -.45)
    raise ContractValidationError("unknown contact intervention action")

@dataclass(frozen=True,slots=True)
class ContactEpisode:
    episode_id:str;seed:int;paired_group:str;paired_index:int;role:str;friction:float;action:str;future_command:np.ndarray;forecast_duration_s:float;initial_position:np.ndarray;initial_velocity:np.ndarray;pulse_velocity:np.ndarray;preforecast_impulse_n_s:float;future_contact:bool;future_impulse_n_s:float;preforecast_digest:str;phases:tuple[dict[str,Any],...]
    def __post_init__(self):
        if not self.episode_id or not self.paired_group or self.action not in ACTION_NAMES or self.role not in {"fit","selection","calibration","interpolation_test"} or self.seed<0 or self.paired_index<0:raise ContractValidationError("contact episode identity is invalid")
        if any(x.shape!=(2,) or not np.isfinite(x).all() for x in (self.future_command,self.initial_position,self.initial_velocity,self.pulse_velocity)) or not math.isfinite(self.forecast_duration_s) or self.forecast_duration_s<=0 or not math.isfinite(self.preforecast_impulse_n_s) or self.preforecast_impulse_n_s<0 or not math.isfinite(self.future_impulse_n_s) or self.future_impulse_n_s<0 or len(self.preforecast_digest)!=64 or len(self.phases)!=5:raise ContractValidationError("contact episode values are invalid")
        if [p["phase"] for p in self.phases] != ["settle","approach","pulse","diagnostic","forecast"]:raise ContractValidationError("contact episode phase order differs")

def simulate(client:SubstrateClient,*,episode_id:str,seed:int,paired_group:str,paired_index:int,role:str,friction:float,action:str,diagnostic_duration_s:float,forecast_duration_s:float)->ContactEpisode:
    rng=np.random.default_rng(900000+paired_index);y=float(rng.uniform(-.006,.006));lateral=float(rng.uniform(-.08,.08));params=SubstrateParameters(f"friction-{friction:.2f}",lateral_friction=friction);init=client.request({"op":"init","robot_position_m":[-.20,y],"object_position_m":[0.,y],**params.payload(),"max_speed_m_s":1.5,"workspace_half_extent_m":2.0})
    if init.get("protocol")!="worldmodel-mechanism-jsonl/1.0" or init.get("fixed_dt_s")!=1/240:raise ContractValidationError("contact substrate simulator contract differs")
    commands=[("settle",(0.,0.),.2),("approach",(.60,0.),.2),("pulse",(1.20,lateral),.1),("diagnostic",(0.,0.),diagnostic_duration_s),("forecast",action_vector(action,paired_index),forecast_duration_s)];ph=[]
    for name,velocity,duration in commands:
        row=client.request({"op":"step","velocity_m_s":list(velocity),"duration_s":duration});ph.append({"phase":name,**row})
    pre=ph[:4];encoded=(json.dumps(pre,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode();digest=hashlib.sha256(encoded).hexdigest();state=ph[3]["state"];forecast=ph[4];episode=ContactEpisode(episode_id,seed,paired_group,paired_index,role,float(friction),action,np.asarray(action_vector(action,paired_index),float),float(forecast_duration_s),np.asarray(state["object_position_m"],float),np.asarray(state["object_linear_velocity_m_s"][:2],float),np.asarray(ph[2]["state"]["object_linear_velocity_m_s"][:2],float),float(sum(p["contact"]["normal_impulse_n_s"] for p in pre)),bool(forecast["contact"]["occurred"]),float(forecast["contact"]["normal_impulse_n_s"]),digest,tuple(ph));validate_trace(episode);return episode

def validate_trace(e:ContactEpisode)->None:
    steps=-1;time=-1.
    for p in e.phases:
        if p.get("status")!="ok" or p["physics_steps"]<=steps or p["time_s"]<=time:raise ContractValidationError("contact trace time is invalid")
        steps=p["physics_steps"];time=p["time_s"];vals=(*p["state"]["robot_position_m"],*p["state"]["object_position_m"],*p["state"]["object_linear_velocity_m_s"],p["contact"]["normal_impulse_n_s"],p["maximum_kinetic_energy_j"])
        if not all(math.isfinite(float(x)) for x in vals) or p["contact"]["normal_impulse_n_s"]<0 or p["maximum_kinetic_energy_j"]<0:raise ContractValidationError("contact trace numerics are invalid")

def input_payload(e:ContactEpisode)->dict[str,Any]:return {"initial_position_m":e.initial_position.tolist(),"initial_velocity_m_s":e.initial_velocity.tolist(),"pulse_velocity_m_s":e.pulse_velocity.tolist(),"preforecast_impulse_n_s":e.preforecast_impulse_n_s,"future_command_m_s":e.future_command.tolist(),"forecast_duration_s":e.forecast_duration_s}
def validate_input(p:Mapping[str,Any])->np.ndarray:
    required={"initial_position_m","initial_velocity_m_s","pulse_velocity_m_s","preforecast_impulse_n_s","future_command_m_s","forecast_duration_s"}
    if not isinstance(p,Mapping) or set(p)!=required:raise ContractValidationError("contact model input fields differ")
    vectors=[np.asarray(p[k],float) for k in ("initial_position_m","initial_velocity_m_s","pulse_velocity_m_s","future_command_m_s")];impulse=float(p["preforecast_impulse_n_s"]);duration=float(p["forecast_duration_s"])
    if any(x.shape!=(2,) or not np.isfinite(x).all() for x in vectors) or not math.isfinite(impulse) or impulse<0 or not math.isfinite(duration) or duration<=0 or np.linalg.norm(vectors[-1])>1.5+1e-12:raise ContractValidationError("contact model input values are invalid")
    return np.concatenate((*vectors,np.asarray((impulse,duration))))

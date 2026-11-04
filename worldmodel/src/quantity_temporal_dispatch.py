"""Quantity-specific causal dispatch at a validated temporal boundary."""
from __future__ import annotations
import math
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
from .joint_physical_forecast import JointPhysicalForecast,JointQuantity
PASSIVE_ACTIONS={"idle","retract"};ACTIVE_ACTIONS={"chase","fast_chase","lateral_chase"}
def action_mode(action:str)->str:
 if action in PASSIVE_ACTIONS:return "physics"
 if action in ACTIVE_ACTIONS:return "hybrid"
 raise ContractValidationError("quantity dispatch action is unknown")
def dispatch(*,action:str,reference_dt_s:float,expected_reference_dt_s:float,tolerance:float,position_raw,velocity_hybrid,velocity_physics,contact_raw,current_position,current_velocity,component_identities:Mapping[str,Mapping[str,str]],physics_velocity_identity:tuple[str,str],dataset_sha256:str,horizon_s:float,position_envelope_valid:bool=True,velocity_envelope_valid:bool=True)->JointPhysicalForecast:
 values=(reference_dt_s,expected_reference_dt_s,tolerance,horizon_s,float(contact_raw))
 if not all(math.isfinite(x) for x in values) or reference_dt_s<=0 or expected_reference_dt_s<=0 or tolerance<0 or horizon_s<=0:raise ContractValidationError("quantity dispatch controls are invalid")
 if not isinstance(component_identities,Mapping) or set(component_identities)!={"position","velocity","force_contact_probability"} or not isinstance(physics_velocity_identity,tuple) or len(physics_velocity_identity)!=2:raise ContractValidationError("quantity dispatch identities differ")
 ids={k:(v.get("component_sha256"),v.get("authority_sha256")) for k,v in component_identities.items()};temporal=abs(reference_dt_s-expected_reference_dt_s)<=tolerance;mode=action_mode(action);velocity_id=physics_velocity_identity if mode=="physics" else ids["velocity"]
 def q(name,value,valid,reason):return JointQuantity(name,np.asarray(value,float),bool(valid),reason,*(velocity_id if name=="velocity" else ids[name]))
 if not temporal:return JointPhysicalForecast(q("position",current_position,False,"support_rejection"),q("velocity",current_velocity,False,"support_rejection"),q("force_contact_probability",[.5],False,"support_rejection"),dataset_sha256,horizon_s)
 pv=bool(position_envelope_valid);vv=bool(velocity_envelope_valid);cv=0<=float(contact_raw)<=1;vel=velocity_physics if mode=="physics" else velocity_hybrid;vreason="authoritative_physics" if mode=="physics" else "authoritative_model"
 return JointPhysicalForecast(q("position",position_raw,pv,"authoritative_model" if pv else "physical_rejection"),q("velocity",vel,vv,vreason if vv else "physical_rejection"),q("force_contact_probability",[contact_raw],cv,"authoritative_model" if cv else "physical_rejection"),dataset_sha256,horizon_s)

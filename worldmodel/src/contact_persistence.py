"""Validated hybrid memory for contact relations across discrete timesteps."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

_MODES={"separate","zero_friction","stick","slip"};_PHASES={"separated","engaged","retained"}
def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}

def initialize_contact_persistence(contact_count):
 if isinstance(contact_count,bool)or not isinstance(contact_count,int)or contact_count<=0:raise ContractValidationError("contact count differs")
 return{"schema_version":"worldmodel-contact-persistence/1.0","status":"initialized_contact_persistence","step":0,"time":0.,"contact_count":contact_count,"contacts":[{"phase":"separated","active":False,"age_steps":0,"last_regime":"separate","event":"none"}for _ in range(contact_count)],"impulses":None,"authority":_authority()}

def update_contact_persistence(previous,gap,normal_velocity,instantaneous_regimes,dt,enter_gap=0.,exit_gap=1e-3,enter_velocity=0.,exit_velocity=0.):
 if not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-contact-persistence/1.0"or not isinstance(previous.get("step"),int)or previous["step"]<0 or not np.isfinite(previous.get("time",np.nan)):raise ContractValidationError("previous contact state differs")
 n=previous.get("contact_count");contacts=previous.get("contacts")
 if isinstance(n,bool)or not isinstance(n,int)or n<=0 or not isinstance(contacts,list)or len(contacts)!=n:raise ContractValidationError("previous contact population differs")
 g=np.asarray(gap,float);v=np.asarray(normal_velocity,float);m=tuple(instantaneous_regimes)
 values=(dt,enter_gap,exit_gap,enter_velocity,exit_velocity)
 if g.shape!=(n,)or v.shape!=(n,)or len(m)!=n or not np.isfinite(g).all()or not np.isfinite(v).all()or not all(np.isfinite(x)for x in values)or dt<=0 or exit_gap<=enter_gap or exit_velocity<enter_velocity or any(x not in _MODES for x in m):raise ContractValidationError("contact persistence observation or policy differs")
 out=[]
 for i,old in enumerate(contacts):
  if not isinstance(old,dict)or old.get("phase")not in _PHASES or not isinstance(old.get("active"),bool)or old["active"]!=(old["phase"]!="separated")or isinstance(old.get("age_steps"),bool)or not isinstance(old.get("age_steps"),int)or old["age_steps"]<0 or old.get("last_regime")not in _MODES:raise ContractValidationError("previous per-contact state differs")
  observed_active=m[i]!="separate"
  if not old["active"]:
   enter=bool(g[i]<=enter_gap and v[i]<=enter_velocity and observed_active);phase="engaged"if enter else"separated";event="enter"if enter else"none";age=1 if enter else 0
  else:
   release=bool(g[i]>=exit_gap and v[i]>=exit_velocity and not observed_active)
   if release:phase="separated";event="release";age=0
   elif observed_active:phase="engaged";event="refresh";age=old["age_steps"]+1
   else:phase="retained";event="retain";age=old["age_steps"]+1
  out.append({"phase":phase,"active":phase!="separated","age_steps":age,"last_regime":m[i],"event":event})
 return{"schema_version":"worldmodel-contact-persistence/1.0","status":"updated_contact_persistence","step":previous["step"]+1,"time":float(previous["time"]+dt),"contact_count":n,"contacts":out,"impulses":None,"authority":_authority()}

__all__=["initialize_contact_persistence","update_contact_persistence"]

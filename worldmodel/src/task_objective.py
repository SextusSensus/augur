"""Dimensioned one-step task utility bound to causal outcome authority."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError

@dataclass(frozen=True,slots=True)
class TaskObjective:
 authority_evidence_sha256:str;authority_contract_sha256:str;progress_scale_m:float;impulse_scale_n_s:float;action_speed_scale_m_s:float;contact_weight:float;impulse_weight:float;action_weight:float
 def __post_init__(self):
  ids=(self.authority_evidence_sha256,self.authority_contract_sha256);vals=(self.progress_scale_m,self.impulse_scale_n_s,self.action_speed_scale_m_s)
  if any(len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in ids) or any(not math.isfinite(v) or v<=0 for v in vals) or any(not math.isfinite(v) or v<0 for v in (self.contact_weight,self.impulse_weight,self.action_weight)):raise ContractValidationError('task objective is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-task-objective/1.0','authority_evidence_sha256':self.authority_evidence_sha256,'authority_contract_sha256':self.authority_contract_sha256,'direction':'higher_is_better','tie_break':'lexicographic_action_name','equation':'dx/progress_scale-contact_weight*C-impulse_weight*J/impulse_scale-action_weight*speed/action_speed_scale','units':{'dx':'m','contact':'binary','impulse':'N*s','action_speed':'m/s','utility':'dimensionless'},'progress_scale_m':self.progress_scale_m,'impulse_scale_n_s':self.impulse_scale_n_s,'action_speed_scale_m_s':self.action_speed_scale_m_s,'contact_weight':self.contact_weight,'impulse_weight':self.impulse_weight,'action_weight':self.action_weight}
def utility(object_x_m,next_object_x_m,contact_causal_score,impulse_n_s,action_vector_m_s,objective):
 vals=(float(object_x_m),float(next_object_x_m),float(contact_causal_score),float(impulse_n_s));a=np.asarray(action_vector_m_s,float)
 if not all(math.isfinite(v) for v in vals) or vals[2] not in (0.,1.) or vals[3]<0 or a.shape!=(2,) or not np.isfinite(a).all():raise ContractValidationError('task objective input is invalid')
 return float((vals[1]-vals[0])/objective.progress_scale_m-objective.contact_weight*vals[2]-objective.impulse_weight*vals[3]/objective.impulse_scale_n_s-objective.action_weight*np.linalg.norm(a)/objective.action_speed_scale_m_s)
def select(actions:Sequence[Mapping[str,Any]]):
 if not actions or any(set(x)!={'action','utility'} or not isinstance(x['action'],str) or not math.isfinite(float(x['utility'])) for x in actions) or len({x['action'] for x in actions})!=len(actions):raise ContractValidationError('task objective candidates are invalid')
 return min(actions,key=lambda x:(-float(x['utility']),x['action']))['action']
def from_dict(p:Mapping[str,Any]):
 fields={'schema_version','authority_evidence_sha256','authority_contract_sha256','direction','tie_break','equation','units','progress_scale_m','impulse_scale_n_s','action_speed_scale_m_s','contact_weight','impulse_weight','action_weight'};units={'dx':'m','contact':'binary','impulse':'N*s','action_speed':'m/s','utility':'dimensionless'}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get('schema_version')!='worldmodel-task-objective/1.0' or p.get('direction')!='higher_is_better' or p.get('tie_break')!='lexicographic_action_name' or p.get('units')!=units or p.get('equation')!='dx/progress_scale-contact_weight*C-impulse_weight*J/impulse_scale-action_weight*speed/action_speed_scale':raise ContractValidationError('task objective fields differ')
 return TaskObjective(str(p['authority_evidence_sha256']),str(p['authority_contract_sha256']),float(p['progress_scale_m']),float(p['impulse_scale_n_s']),float(p['action_speed_scale_m_s']),float(p['contact_weight']),float(p['impulse_weight']),float(p['action_weight']))

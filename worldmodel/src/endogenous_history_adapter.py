"""Identity-bound deterministic force/impulse history materialization."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
from .temporal_transition_substrate import FEATURE_NAMES,validate_vector

@dataclass(frozen=True,slots=True)
class EndogenousHistoryAdapter:
 state_checkpoint_sha256:str;contact_checkpoint_sha256:str;impulse_checkpoint_sha256:str;contact_threshold:float
 def __post_init__(self):
  ids=(self.state_checkpoint_sha256,self.contact_checkpoint_sha256,self.impulse_checkpoint_sha256)
  if any(len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in ids) or not math.isfinite(self.contact_threshold) or not 0<self.contact_threshold<1:raise ContractValidationError('endogenous history adapter is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-endogenous-history-adapter/1.0','feature_names':list(FEATURE_NAMES),'impulse_unit':'N*s','history_order':['older','newer'],'state_checkpoint_sha256':self.state_checkpoint_sha256,'contact_checkpoint_sha256':self.contact_checkpoint_sha256,'impulse_checkpoint_sha256':self.impulse_checkpoint_sha256,'contact_threshold':self.contact_threshold}
def materialize(adapter,*,probability,conditional_impulse_n_s):
 p=float(probability);j=float(conditional_impulse_n_s)
 if not math.isfinite(p) or not 0<=p<=1 or not math.isfinite(j) or j<0:raise ContractValidationError('joint contact-impulse output is invalid')
 force=p>=adapter.contact_threshold;return force,(j if force else 0.)
def recur_state(adapter,observed_state,*,object_position,object_velocity,previous_impulses,previous_force,current_probability,current_conditional_impulse_n_s):
 x=validate_vector(observed_state).copy();pi=np.asarray(previous_impulses,float);pf=np.asarray(previous_force,float)
 if pi.shape!=(2,) or pf.shape!=(2,) or not np.isfinite(pi).all() or np.any(pi<0) or np.any((pf!=0)&(pf!=1)):raise ContractValidationError('endogenous history predecessor is invalid')
 force,impulse=materialize(adapter,probability=current_probability,conditional_impulse_n_s=current_conditional_impulse_n_s);pos=np.asarray(object_position,float);vel=np.asarray(object_velocity,float)
 if pos.shape!=(2,) or vel.shape!=(2,) or not np.isfinite(pos).all() or not np.isfinite(vel).all():raise ContractValidationError('recursive object state is invalid')
 x[2:4]=pos;x[4:6]=pos-x[0:2];x[8:10]=vel;x[10:12]=vel-x[6:8];x[17:19]=[pi[1],impulse];x[19:21]=[pf[1],float(force)]
 out={'schema_version':'worldmodel-temporal-state/1.0','feature_names':list(FEATURE_NAMES),'values':x.tolist()};validate_vector(out);return out,np.asarray([pi[1],impulse]),np.asarray([pf[1],float(force)])
def from_dict(p:Mapping[str,Any]):
 fields={'schema_version','feature_names','impulse_unit','history_order','state_checkpoint_sha256','contact_checkpoint_sha256','impulse_checkpoint_sha256','contact_threshold'}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get('schema_version')!='worldmodel-endogenous-history-adapter/1.0' or tuple(p.get('feature_names',()))!=FEATURE_NAMES or p.get('impulse_unit')!='N*s' or p.get('history_order')!=['older','newer']:raise ContractValidationError('endogenous history adapter fields differ')
 return EndogenousHistoryAdapter(str(p['state_checkpoint_sha256']),str(p['contact_checkpoint_sha256']),str(p['impulse_checkpoint_sha256']),float(p['contact_threshold']))

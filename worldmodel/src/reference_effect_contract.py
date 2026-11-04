"""Reference-self no-effect invariant bound to learned classifier identities."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
from .paired_effect_classifier import PairedEffectClassifier,predict
from .partial_forecast import artifact_sha256
from .quantity_effect_adapter import QUANTITIES
from .temporal_transition_substrate import FEATURE_NAMES,validate_vector

@dataclass(frozen=True,slots=True)
class ReferenceEffectContract:
 checkpoint_file_sha256:str;head_identities:Mapping[str,str];reference_action:str;reference_vector:tuple[float,float]
 def __post_init__(self):
  ids=(self.checkpoint_file_sha256,*self.head_identities.values())
  if len(self.checkpoint_file_sha256)!=64 or set(self.head_identities)!=set(QUANTITIES) or any(len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in ids) or self.reference_action!='idle' or self.reference_vector!=(0.,0.):raise ContractValidationError('reference effect contract is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-reference-effect-contract/1.0','feature_names':list(FEATURE_NAMES),'checkpoint_file_sha256':self.checkpoint_file_sha256,'head_identities':{q:self.head_identities[q] for q in QUANTITIES},'reference_action':self.reference_action,'reference_action_vector_m_s':list(self.reference_vector),'invariant':'effect(reference,reference)=false'}
def infer(contract,model:PairedEffectClassifier,*,action_name,state):
 x=validate_vector(state);is_name=action_name==contract.reference_action;is_vector=bool(np.array_equal(x[14:16],np.asarray(contract.reference_vector)))
 if is_name!=is_vector:raise ContractValidationError('reference action name and vector disagree')
 if model.quantity not in contract.head_identities or artifact_sha256(model.to_dict())!=contract.head_identities[model.quantity]:raise ContractValidationError('effect head is not contract-bound')
 if is_name:return 0.,False
 p=float(predict(model,[state])[0]);return p,bool(p>=model.decision_threshold)
def from_dict(p:Mapping[str,Any]):
 fields={'schema_version','feature_names','checkpoint_file_sha256','head_identities','reference_action','reference_action_vector_m_s','invariant'}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get('schema_version')!='worldmodel-reference-effect-contract/1.0' or tuple(p.get('feature_names',()))!=FEATURE_NAMES or p.get('invariant')!='effect(reference,reference)=false':raise ContractValidationError('reference effect contract fields differ')
 return ReferenceEffectContract(str(p['checkpoint_file_sha256']),dict(p['head_identities']),str(p['reference_action']),tuple(float(v) for v in p['reference_action_vector_m_s']))

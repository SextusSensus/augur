"""Validated suite of explicit dimensioned task-objective regimes."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping
from .contracts import ContractValidationError
from .task_objective import TaskObjective

@dataclass(frozen=True,slots=True)
class ObjectiveSuite:
 authority_evidence_sha256:str;authority_contract_sha256:str;regimes:Mapping[str,TaskObjective]
 def __post_init__(self):
  if len(self.authority_evidence_sha256)!=64 or len(self.authority_contract_sha256)!=64 or not self.regimes or len(set(self.regimes))!=len(self.regimes) or any(not isinstance(k,str) or not k or v.authority_evidence_sha256!=self.authority_evidence_sha256 or v.authority_contract_sha256!=self.authority_contract_sha256 for k,v in self.regimes.items()):raise ContractValidationError('objective suite is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-objective-suite/1.0','authority_evidence_sha256':self.authority_evidence_sha256,'authority_contract_sha256':self.authority_contract_sha256,'regimes':{k:v.to_dict() for k,v in sorted(self.regimes.items())}}
def from_dict(p:Mapping[str,Any]):
 from .task_objective import from_dict as objective_from_dict
 if not isinstance(p,Mapping) or set(p)!={'schema_version','authority_evidence_sha256','authority_contract_sha256','regimes'} or p.get('schema_version')!='worldmodel-objective-suite/1.0' or not isinstance(p.get('regimes'),Mapping):raise ContractValidationError('objective suite fields differ')
 return ObjectiveSuite(str(p['authority_evidence_sha256']),str(p['authority_contract_sha256']),{str(k):objective_from_dict(v) for k,v in p['regimes'].items()})

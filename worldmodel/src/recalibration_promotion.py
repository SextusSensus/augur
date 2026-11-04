"""Immutable proposal, independent validation, and shadow promotion lifecycle."""
from __future__ import annotations
import hashlib,math
from typing import Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
from .sequential_shift_governance import validate_state
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def _hex(x,n):return isinstance(x,str) and len(x)==n and all(c in "0123456789abcdef" for c in x)
def propose(state,candidate_id,fit_sha,validation_sha,proposer):
 s=validate_state(state)
 if s["status"]!="suspended" or not _hex(candidate_id,16) or not _hex(fit_sha,64) or not _hex(validation_sha,64) or not isinstance(proposer,Mapping) or set(proposer)!={"entity_id","role"} or proposer["role"]!="recalibration_proposer" or not proposer["entity_id"]:raise ContractValidationError("recalibration proposal invalid")
 p={"schema_version":"worldmodel-recalibration-proposal/1.0","suspended_state_id":s["state_id"],"superseded_calibrator_id":s["calibrator_id"],"candidate_calibrator_id":candidate_id,"fit_dataset_sha256":fit_sha,"validation_dataset_sha256":validation_sha,"proposer":dict(proposer),"status":"proposed","authority":{"validated":False,"promoted":False,"activated":False}};p["proposal_id"]=_id(p,"proposal_id");return p
def validate_proposal(proposal,metrics,validator):
 if not isinstance(proposal,Mapping) or proposal.get("proposal_id")!=_id(proposal,"proposal_id") or proposal.get("status")!="proposed" or not isinstance(validator,Mapping) or set(validator)!={"entity_id","role"} or validator["role"]!="independent_recalibration_validator" or validator["entity_id"]==proposal["proposer"]["entity_id"]:raise ContractValidationError("independent validation identity invalid")
 expected={"candidate_calibrator_id","validation_dataset_sha256","maximum_ece","joint_label_retention","maximum_bound_weakened","brier_not_worse"}
 if not isinstance(metrics,Mapping) or set(metrics)!=expected or metrics["candidate_calibrator_id"]!=proposal["candidate_calibrator_id"] or metrics["validation_dataset_sha256"]!=proposal["validation_dataset_sha256"]:raise ContractValidationError("validation metrics binding invalid")
 ece=metrics["maximum_ece"]
 retention=metrics["joint_label_retention"]
 accepted=(
  isinstance(ece,(int,float)) and not isinstance(ece,bool) and math.isfinite(ece) and 0.0<=ece<=.05
  and isinstance(retention,(int,float)) and not isinstance(retention,bool) and math.isfinite(retention) and retention==1.0
  and metrics["maximum_bound_weakened"] is False
  and metrics["brier_not_worse"] is True
 )
 v={"schema_version":"worldmodel-recalibration-validation/1.0","proposal_id":proposal["proposal_id"],"candidate_calibrator_id":proposal["candidate_calibrator_id"],"validator":dict(validator),"metrics":dict(metrics),"accepted":accepted,"blockers":[] if accepted else ["validation_gate_failed"],"authority":{"independently_validated":accepted,"activation_authorized":False}};v["validation_id"]=_id(v,"validation_id");return v
def promote(proposal,validation,promoter):
 if not isinstance(proposal,Mapping) or proposal.get("proposal_id")!=_id(proposal,"proposal_id") or not isinstance(validation,Mapping) or validation.get("validation_id")!=_id(validation,"validation_id") or validation.get("proposal_id")!=proposal["proposal_id"] or validation.get("candidate_calibrator_id")!=proposal["candidate_calibrator_id"] or validation.get("accepted") is not True or not isinstance(promoter,Mapping) or set(promoter)!={"entity_id","role"} or promoter["role"]!="calibration_promoter" or promoter["entity_id"] in (proposal["proposer"]["entity_id"],validation["validator"]["entity_id"]):raise ContractValidationError("recalibration promotion invalid")
 x={"schema_version":"worldmodel-recalibration-promotion/1.0","proposal_id":proposal["proposal_id"],"validation_id":validation["validation_id"],"superseded_calibrator_id":proposal["superseded_calibrator_id"],"candidate_calibrator_id":proposal["candidate_calibrator_id"],"promoter":dict(promoter),"status":"shadow_candidate","authority":{"promoted_to_shadow":True,"runtime_active":False,"command_executed":False,"simulation_eligible":False,"hardware_approved":False}};x["promotion_id"]=_id(x,"promotion_id");return x
def activate(*_):raise ContractValidationError("activation is a separate unimplemented authority")
__all__=["activate","promote","propose","validate_proposal"]

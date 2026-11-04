#!/usr/bin/env python3
"""Gate-3 adversarial held-out role-isolation audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from build_body_conditioned_external_role_isolation import ROLE_ISOLATION_ARGS
from src.body_conditioned_external_checkpoint_lineage import inspect_checkpoint_qualification_package
from src.body_conditioned_external_role_isolation import IDENTITY_KEYS,ROLES,build_role_isolation_package,inspect_role_isolation_package,qualify_role_isolation
from src.body_conditioned_split_audit import audit_graph_dataset_splits
from src.contracts import ContractValidationError
SOURCE,CHECKPOINT,SUBMISSION,TRUST,CHECKPOINT_ARGS,DATASET=ROLE_ISOLATION_ARGS;PACKAGE=ROOT/"packages/round-636-external-role-isolation"
def refused(fn:Callable[[],Any])->bool:
 try:fn()
 except (ContractValidationError,ValueError,KeyError,TypeError):return True
 return False
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args()
 source=json.loads(SOURCE.read_text());checkpoint=inspect_checkpoint_qualification_package(CHECKPOINT,SUBMISSION,TRUST,CHECKPOINT_ARGS)["checkpoint_qualification"];audit=audit_graph_dataset_splits(DATASET);current=inspect_role_isolation_package(PACKAGE,*ROLE_ISOLATION_ARGS);value=current["role_isolation"]
 def mutate(fn:Callable[[dict[str,Any]],None])->bool:
  candidate=copy.deepcopy(source);fn(candidate);return refused(lambda:qualify_role_isolation(candidate,checkpoint,audit))
 controls={"duplicate_role_refused":mutate(lambda x:x["roles"].__setitem__(1,copy.deepcopy(x["roles"][0]))),"heldout_target_visibility_refused":mutate(lambda x:x["roles"][3].__setitem__("targets_visible",True)),"test_selection_authority_refused":mutate(lambda x:x["roles"][3].__setitem__("may_select_checkpoint",True)),"heldout_weight_update_refused":mutate(lambda x:x["roles"][1].__setitem__("may_update_weights",True)),"missing_role_identity_claim_refused":mutate(lambda x:x["roles"][4]["episode_ids"].append("forged"))}
 for key in IDENTITY_KEYS:controls[f"{key}_leakage_refused"]=mutate(lambda x,key=key:x["roles"][1].__setitem__(key,list(x["roles"][0][key])))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round636-isolation-") as directory:
  temp=Path(directory);a=build_role_isolation_package(*ROLE_ISOLATION_ARGS,temp/"a");b=build_role_isolation_package(*ROLE_ISOLATION_ARGS,temp/"b");controls["byte_deterministic_package"]=all((temp/"a"/f.name).read_bytes()==(temp/"b"/f.name).read_bytes()==(PACKAGE/f.name).read_bytes() for f in (temp/"a").iterdir())
  for key,file in (("qualification_tamper_refused","role_isolation.json"),("status_tamper_refused","status.json")):
   damaged=temp/key;shutil.copytree(PACKAGE,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect_role_isolation_package(damaged,*ROLE_ISOLATION_ARGS))
 checks={"checkpoint_lineage_bound":value["parent_checkpoint_qualification_id"]==checkpoint["checkpoint_qualification_id"],"dataset_audit_bound":value["dataset_id"]==audit["dataset_id"] and value["dataset_audit_id"]==audit["audit_id"],"seven_roles_explicit":value["roles"]==list(ROLES),"six_identity_dimensions_explicit":value["identity_dimensions"]==list(IDENTITY_KEYS),"fixture_roles_honest":value["fixture_roles"]==["train","validation","calibration","test"],"missing_external_roles_honest":value["missing_external_roles"]==list(ROLES),"only_train_updates_weights":value["weight_update_roles"]==["train"],"only_validation_selects_checkpoint":value["checkpoint_selection_roles"]==["validation"],"heldout_targets_hidden":value["targets_hidden_for_heldout"],"fixture_isolation_verified":value["heldout_isolation_verified_for_fixture"],"external_evidence_not_fabricated":not value["external_role_evidence_complete"] and value["qualification_status"]=="additional_external_split_evidence_required","all_leakage_attacks_refused":all(controls[f"{key}_leakage_refused"] for key in IDENTITY_KEYS),"authority_attacks_refused":all(controls[k] for k in ("heldout_target_visibility_refused","test_selection_authority_refused","heldout_weight_update_refused")),"role_and_missing_claim_attacks_refused":controls["duplicate_role_refused"] and controls["missing_role_identity_claim_refused"],"package_attacks_refused":controls["qualification_tamper_refused"] and controls["status_tamper_refused"],"byte_deterministic_package":controls["byte_deterministic_package"],"no_training_hardware_deployment_authority":not value["qualified_for_deployment"] and not value["hardware_dispatch_performed"] and not value["physical_execution_authorized"],"next_gate_explicit":value["next_required_gate"]=="heldout_dynamics_evaluation"};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round636.external-role-isolation-evidence.v1","status":"pass","seal_gate":3,"seal_gate_closed":True,"role_isolation_qualification_id":value["role_isolation_qualification_id"],"qualification_status":value["qualification_status"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"external_role_evidence_complete":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"qualified_for_deployment":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())

#!/usr/bin/env python3
"""Gate-1 receipt-only proposal intake and mandatory untrained abstention audit."""
from __future__ import annotations
import argparse,copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from typing import Any,Callable
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_counterfactual_action_interface import inspect_counterfactual_action_package
from src.body_conditioned_independent_safety_intake import build_independent_safety_intake_package,create_independent_proposal_intake,inspect_independent_safety_intake_package
from src.contracts import ContractValidationError
C=ROOT/"packages/round-634-counterfactual-action-proposals";G=ROOT/"packages/round-634-body-conditioned-environment-graph";M=ROOT/"packages/round-634-environment-memory/final-state.json";A=ROOT/"examples/round634_graph_adapter/adapter.json";I=ROOT/"packages/round-634-reasoning-core-inference";CP=ROOT/"packages/round-633-body-conditioned-initial-checkpoint";B=ROOT/"packages/round-631-body-conditioned-pytorch-binding";J=ROOT/"examples/round631_body_conditioned_training/job.json";IC=ROOT/"examples/round634_reasoning_inference/inference.json";R=ROOT/"examples/round634_counterfactual_action/request.json";P=ROOT/"packages/round-635-independent-safety-intake"
ARGS=(C,G,M,A,I,CP,B,J,IC,R)
def refused(function:Callable[[],Any])->bool:
 try:function()
 except (ContractValidationError,ValueError,KeyError):return True
 return False
def inspect(package:Path):return inspect_independent_safety_intake_package(package,*ARGS)
def main()->int:
 parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path);args=parser.parse_args();current=inspect(P);source=inspect_counterfactual_action_package(*ARGS);controls={}
 mutations={"raw_values":lambda x:x["proposal"].update(raw_actuator_values_returned=True),"dispatch":lambda x:x["proposal"].update(dispatch_performed=True),"execution_authority":lambda x:x["status"].update(execution_authorized=True),"wrong_action_receipt":lambda x:x["proposal"]["selected_proposal"].update(action_receipt="0"*64),"wrong_branch_receipt":lambda x:x["proposal"]["selected_proposal"].update(terminal_branch_receipt="0"*64),"output_contract":lambda x:x["proposal"].update(output_contract=["raw_command"])}
 for name,mutate in mutations.items():changed=copy.deepcopy(source);mutate(changed);controls[name+"_refused"]=refused(lambda changed=changed:create_independent_proposal_intake(changed,hashlib.sha256((C/"artifact_manifest.json").read_bytes()).hexdigest()))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix="round635-intake-") as directory:
  temp=Path(directory);first=build_independent_safety_intake_package(*ARGS,temp/"first");second=build_independent_safety_intake_package(*ARGS,temp/"second");deterministic=all((temp/"first"/item.name).read_bytes()==(temp/"second"/item.name).read_bytes()==(P/item.name).read_bytes() for item in (temp/"first").iterdir())
  for key,file in (("intake_tamper_refused","safety-intake.json"),("status_tamper_refused","status.json"),("manifest_tamper_refused","artifact_manifest.json")):
   damaged=temp/key;shutil.copytree(P,damaged);(damaged/file).write_bytes(b"bad");controls[key]=refused(lambda damaged=damaged:inspect(damaged))
 intake=current["intake"];rendered=(P/"safety-intake.json").read_text();checks={"round634_package_identity_bound":intake["source_package_id"]==source["manifest"]["package_id"],"environment_state_receipt_bound":intake["parent_state_receipt"]==source["lineage"]["parent_state_receipt"],"action_and_branch_receipts_bound":intake["action_receipt"]==source["proposal"]["selected_proposal"]["action_receipt"] and intake["terminal_branch_receipt"]==source["proposal"]["selected_proposal"]["terminal_branch_receipt"],"checkpoint_and_analytic_provider_bound":intake["checkpoint_model_sha256"]==source["manifest"]["checkpoint_model_sha256"] and intake["analytic_provider_identity"]==source["lineage"]["analytic_provider_identity"],"external_safety_owner_explicit":intake["safety_owner"]=="model-external-safety-supervisor","initialized_model_mandatory_abstention":intake["disposition"]=="mandatory_abstention" and "model_not_trained" in intake["abstention_reasons"],"decision_ineligibility_explicit":"upstream_not_decision_eligible" in intake["abstention_reasons"] and not intake["decision_eligible"],"trusted_registry_required_next":intake["next_required_gate"]=="trusted_action_registry_resolution","no_raw_action_values":"\"values\":" not in rendered and not intake["raw_action_values_present"],"no_command_materialization":not intake["command_materialized"] and not intake["safety_evaluated"],"no_dispatch_or_authority":not any(intake[name] for name in ("dispatch_performed","hardware_approved","execution_authorized","physical_execution_authorized")),"all_lineage_boundary_tamper_attacks_refused":all(controls.values()),"byte_deterministic_intake_package":deterministic,"actual_training_still_false":not intake["training_executed"],"predecessor_gate10_identity_preserved":json.loads((ROOT/"data/round-634-packaging-regression-seal-evidence.json").read_text())["evidence_identity"]=="039383721b5ffb4b1b4700759e06859866d811e4f4c8f5cadcd178caf81d2280"};checks={k:bool(v) for k,v in checks.items()}
 if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
 result={"schema":"worldmodel.round635.independent-proposal-intake-evidence.v1","status":"pass","seal_gate":1,"seal_gate_closed":True,"intake_id":intake["intake_id"],"source_package_id":intake["source_package_id"],"disposition":intake["disposition"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"raw_actuator_values_returned":False,"command_materialized":False,"actual_training_executed":False,"decision_eligible":False,"dispatch_performed":False,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();text=json.dumps(result,indent=2,sort_keys=True)+"\n"
 if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(text)
 else:print(text,end="")
 return 0
if __name__=="__main__":raise SystemExit(main())

from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.unified_state_to_action_provider import UnifiedStateToActionError,compile_unified_state_to_action
from src.nonlocal_tetrahedral_chain_contract import canonical
REQ=ROOT/"examples/round650_embodied_action_planning/unified-state-to-action-request.json";EX=ROOT/"examples";EV=ROOT/"data"
def main()->int:
 q=json.loads(REQ.read_text());r=compile_unified_state_to_action(REQ,EX,EV);checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 def rejected(v=q,evidence=EV):
  with tempfile.TemporaryDirectory(prefix="wm650-g9-q-") as td:
   p=Path(td)/"q.json";p.write_bytes(canonical(v))
   try:compile_unified_state_to_action(p,EX,evidence)
   except (UnifiedStateToActionError,ValueError,OSError):return True
   return False
 trace=r["reasoning_trace"];proposal=r["action_proposal"];alts=r["alternative_action_mappings"]
 ck("gate8_lineage_bound",r["gate_evidence_identities"][-1]=="c9a1c456dcaaeb7e2aaa28be37ae837c8876807ad08f55e6ce0f127926ce9bde")
 ck("unified_provider_contract",r["schema"]=="worldmodel.unified-state-to-action-receipt.v1" and r["status"]=="zero_code_nonvisual_state_to_action_verified" and r["provider_id"]=="worldmodel.builtin.nonvisual-state-to-action.v1")
 ck("all_evidence_and_inputs_bound",r["evidence_files_verified"]==8 and len(r["gate_evidence_identities"])==8 and r["structured_inputs_loaded"]==9)
 ck("ordered_eight_stage_reasoning_trace",[x["stage"] for x in trace]==list(range(1,9)) and [x["name"] for x in trace]==["action_injection","action_conditioned_event_timing","coupled_state_transition","causal_effect_attribution","goal_cost_constraints","robust_minimax_abstention","fresh_state_feedback","embodiment_mapping"])
 ck("trace_identities_match_lineage",[x["evidence_identity"] for x in trace]==r["gate_evidence_identities"])
 ck("fresh_state_plan_revision_preserved",r["prior_robust_branch_id"]=="forward" and r["fresh_state_replanned_branch_id"]=="hold" and r["plan_revised_from_fresh_state"])
 ck("selected_embodiment_proposal",r["selected_embodiment_id"]==proposal["embodiment_id"]=="yaw90-mounted-si" and proposal["branch_id"]=="hold")
 ck("selected_hold_is_zero_and_bounded",len(proposal["device_command"])==15 and not any(proposal["device_command"]) and proposal["within_limits"])
 ck("all_six_alternative_mappings_returned",len(alts)==6 and {(x["embodiment_id"],x["branch_id"]) for x in alts}=={(e,b) for e in ("canonical-si","yaw90-mounted-si") for b in ("reverse","hold","forward")})
 ck("alternative_units_limits_and_roundtrip",all(x["within_limits"] and x["group_units"]==["N","N m","N","N","N"] and x["roundtrip_error"]<=1e-12 for x in alts))
 ck("proposal_only_without_dispatch",r["action_proposal_only"] and not r["action_dispatched"] and not r["hardware_dispatch_performed"])
 ck("zero_code_network_boundary",r["user_code_files_executed"]==r["callbacks_executed"]==r["network_requests_performed"]==0)
 ck("nonvisual_boundary",r["image_inputs_processed"]==r["image_outputs_generated"]==r["video_inputs_processed"]==r["video_outputs_generated"]==0)
 ck("no_training_deployment_or_physical_authority",not r["training_executed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 ck("deterministic_receipt",compile_unified_state_to_action(REQ,EX,EV)["unified_state_to_action_receipt_id"]==r["unified_state_to_action_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g9-") as td:
  td=Path(td);out=td/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"run_unified_state_to_action.py"),"--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--output",str(out)],cwd=td,capture_output=True,text=True,timeout=120);att=[]
  for mut in (lambda x:x.__setitem__("provider_id","external"),lambda x:x["inputs"].__setitem__("action","../data/round-650-multibody-actuator-action-injection-evidence.json"),lambda x:x["user_code_files"].append("callback.py"),lambda x:x.__setitem__("network_access",True),lambda x:x["modalities"].__setitem__("video_input",True),lambda x:x["authority"].__setitem__("hardware_dispatch_permitted",True)):
   z=copy.deepcopy(q);mut(z);att.append(rejected(z))
  badroot=td/"evidence";badroot.mkdir()
  for name in q["evidence_files"].values():(badroot/name).write_bytes((EV/name).read_bytes())
  bad=json.loads((badroot/q["evidence_files"]["gate8"]).read_text());bad["evidence_identity"]="0"*64;(badroot/q["evidence_files"]["gate8"]).write_bytes(canonical(bad));att.append(rejected(evidence=badroot));ck("cli_and_path_provider_code_network_visual_authority_lineage_controls",run.returncode==0 and json.loads(out.read_text())["unified_state_to_action_receipt_id"]==r["unified_state_to_action_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round650.unified-state-to-action-provider-evidence.v1","round":650,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"unified_state_to_action_receipt_id":r["unified_state_to_action_receipt_id"],"gate_8_evidence_identity":r["gate_evidence_identities"][-1],"evidence_files_verified":8,"structured_inputs_loaded":9,"reasoning_stage_count":8,"prior_robust_branch_id":r["prior_robust_branch_id"],"fresh_state_replanned_branch_id":r["fresh_state_replanned_branch_id"],"selected_embodiment_id":r["selected_embodiment_id"],"alternative_mapping_count":6,"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-unified-state-to-action-provider-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

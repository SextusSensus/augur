from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.dynamic_fresh_state_provider import DynamicFreshProviderError,compile_dynamic_fresh_provider
from src.nonlocal_tetrahedral_chain_contract import canonical
REQ=ROOT/"examples/round651_fresh_state_revalidation/dynamic-zero-code-provider-request.json";EX=ROOT/"examples";EV=ROOT/"data"
def main()->int:
 q=json.loads(REQ.read_text());r=compile_dynamic_fresh_provider(REQ,EX,EV);checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 def rejected(v=q,evidence=EV):
  with tempfile.TemporaryDirectory(prefix="wm651-g9-q-") as td:
   p=Path(td)/"q.json";p.write_bytes(canonical(v))
   try:compile_dynamic_fresh_provider(p,EX,evidence)
   except (DynamicFreshProviderError,ValueError,OSError):return True
   return False
 ck("gate8_lineage_and_reference_replay_bound",r["gate_evidence_identities"][-1]=="2e568fb0aa382e845f12c0325cae754d9f8e624ef7021283addc1d2ce028c982" and r["gate8_reference_receipt_reproduced"])
 ck("dynamic_provider_contract",r["schema"]=="worldmodel.dynamic-fresh-state-provider-receipt.v1" and r["status"]=="zero_code_dynamic_fresh_state_reasoning_verified" and r["provider_id"]=="worldmodel.builtin.dynamic-nonvisual-physical-reasoner.v1")
 ck("all_evidence_and_inputs_bound",r["evidence_files_verified"]==13 and r["structured_inputs_loaded"]==13 and len(r["gate_evidence_identities"])==8)
 ck("ordered_eight_stage_reasoning_trace",[x["stage"] for x in r["reasoning_trace"]]==list(range(1,9)) and [x["name"] for x in r["reasoning_trace"]]==["fresh_state_reconciliation","fresh_contact_geometry","fresh_contact_jacobian","fresh_mass_compliance_delassus","fresh_action_events_response","complete_branch_transitions","causal_robust_minimax","consecutive_observation_feedback"])
 ck("trace_identities_match_lineage",[x["evidence_identity"] for x in r["reasoning_trace"]]==r["gate_evidence_identities"])
 ck("latest_observation_to_prediction_progression",r["latest_observed_state_sequence"]==42 and r["predicted_terminal_state_sequence"]==43 and r["feedback_residuals"]["position_norm_m"]>0 and r["feedback_residuals"]["velocity_norm_m_s"]>0)
 proposal=r["action_proposal"];alts=r["alternative_action_proposals"]
 ck("selected_hold_proposal_is_dimensioned",proposal["branch_id"]=="hold" and len(proposal["action_coordinate_ids"])==len(proposal["action_coordinate_units"])==len(proposal["action_coordinate_values"])==15 and proposal["within_declared_limits"])
 ck("selected_hold_coordinates_are_zero",not any(proposal["action_coordinate_values"]))
 ck("all_three_alternatives_returned",[x["branch_id"] for x in alts]==["reverse","hold","forward"] and all(len(x["action_coordinate_values"])==15 and x["within_declared_limits"] for x in alts))
 ck("robust_decision_and_strict_abstention_preserved",r["worst_case_cost_ranking"]==["hold","forward","reverse"] and r["selected_worst_case_cost"]<=.2 and r["selection_margin"]>=.05 and r["strict_policy_verdict"]=="abstain")
 ck("strict_abstention_blocks_execution_eligibility",not r["execution_eligible"] and r["execution_ineligibility_reason"]=="advisory_only_and_strict_policy_abstained")
 with tempfile.TemporaryDirectory(prefix="wm651-g9-dynamic-") as td:
  td=Path(td);z=copy.deepcopy(q);z["inputs"]["feedback_query"]="round651_fresh_state_revalidation/consecutive-observation-feedback-query-dynamic.json";p=td/"dynamic.json";p.write_bytes(canonical(z));dynamic=compile_dynamic_fresh_provider(p,EX,EV)
  ck("observation_changes_without_code_changes",not dynamic["gate8_reference_receipt_reproduced"] and dynamic["dynamic_feedback_receipt_id"]!=r["dynamic_feedback_receipt_id"] and dynamic["dynamic_fresh_provider_receipt_id"]!=r["dynamic_fresh_provider_receipt_id"] and dynamic["feedback_residuals"]!=r["feedback_residuals"] and dynamic["action_proposal"]["branch_id"]=="hold")
 ck("fresh_physics_not_local_surrogate",not r["local_branch_increment_surrogate_used"])
 ck("zero_code_network_and_nonvisual_boundary",r["user_code_files_executed"]==r["callbacks_executed"]==r["network_requests_performed"]==r["image_inputs_processed"]==r["image_outputs_generated"]==r["video_inputs_processed"]==r["video_outputs_generated"]==0)
 ck("proposal_only_without_training_dispatch_deployment",r["action_proposal_only"] and not r["action_dispatched"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm651-g9-") as td:
  td=Path(td);out=td/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"run_dynamic_fresh_state_provider.py"),"--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--output",str(out)],cwd=td,capture_output=True,text=True,timeout=120);att=[]
  for mut in (lambda x:x.__setitem__("provider_id","external"),lambda x:x["inputs"].__setitem__("action","../data/round-650-multibody-actuator-action-injection-evidence.json"),lambda x:x["user_code_files"].append("callback.py"),lambda x:x.__setitem__("network_access",True),lambda x:x["modalities"].__setitem__("video_input",True),lambda x:x["authority"].__setitem__("hardware_dispatch_permitted",True)):
   z=copy.deepcopy(q);mut(z);att.append(rejected(z))
  badroot=td/"evidence";badroot.mkdir()
  for name in q["evidence_files"].values():(badroot/name).write_bytes((EV/name).read_bytes())
  bad=json.loads((badroot/q["evidence_files"]["gate8"]).read_text());bad["evidence_identity"]="0"*64;(badroot/q["evidence_files"]["gate8"]).write_bytes(canonical(bad));att.append(rejected(evidence=badroot));ck("determinism_cli_and_path_provider_code_network_visual_authority_lineage_controls",compile_dynamic_fresh_provider(REQ,EX,EV)["dynamic_fresh_provider_receipt_id"]==r["dynamic_fresh_provider_receipt_id"] and run.returncode==0 and json.loads(out.read_text())["dynamic_fresh_provider_receipt_id"]==r["dynamic_fresh_provider_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);ev={"schema":"worldmodel.round651.dynamic-fresh-state-provider-evidence.v1","round":651,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"dynamic_fresh_provider_receipt_id":r["dynamic_fresh_provider_receipt_id"],"gate_8_evidence_identity":r["gate_evidence_identities"][-1],"evidence_files_verified":13,"structured_inputs_loaded":13,"reasoning_stage_count":8,"latest_observed_state_sequence":42,"predicted_terminal_state_sequence":43,"selected_branch_id":"hold","alternative_action_count":3,"strict_policy_verdict":"abstain","execution_eligible":False,"dynamic_observation_without_code_verified":True,"local_branch_increment_surrogate_used":False,"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};ev["evidence_identity"]=hashlib.sha256(canonical(ev)).hexdigest();(ROOT/"data/round-651-dynamic-fresh-state-provider-evidence.json").write_bytes(canonical(ev));assert passed==16,json.dumps(ev,indent=2);print(json.dumps(ev,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

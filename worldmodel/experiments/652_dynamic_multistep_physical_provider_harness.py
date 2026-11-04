from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.dynamic_multistep_physical_provider import DynamicMultistepPhysicalProviderError,compile_dynamic_multistep_physical_provider
from src.nonlocal_tetrahedral_chain_contract import canonical
REQ=ROOT/"examples/round652_multistep_physical_belief_rollout/dynamic-zero-code-provider-request.json";EX=ROOT/"examples";EV=ROOT/"data"
def main()->int:
 q=json.loads(REQ.read_text());r=compile_dynamic_multistep_physical_provider(REQ,EX,EV);checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 def rejected(v=q,evidence=EV):
  with tempfile.TemporaryDirectory(prefix="wm652-g9-reject-") as t:
   p=Path(t)/"request.json";p.write_bytes(canonical(v))
   try:compile_dynamic_multistep_physical_provider(p,EX,evidence)
   except (DynamicMultistepPhysicalProviderError,ValueError,OSError):return True
   return False
 ck("gate8_lineage_and_reference_replay_bound",r["gate_evidence_identities"][-1]=="731a76bf044bf49d78435a6514fa13f54595b830607c6c4544520d1ad061c85d" and r["gate8_reference_receipt_reproduced"] and r["dynamic_input_matches_reference"])
 ck("dynamic_multistep_provider_contract",r["schema"]=="worldmodel.dynamic-multistep-physical-provider-receipt.v1" and r["status"]=="zero_code_dynamic_multistep_physical_reasoning_verified" and r["provider_id"]=="worldmodel.builtin.dynamic-multistep-physical-reasoner.v1")
 ck("all_evidence_and_structured_inputs_bound",r["evidence_files_verified"]==10 and r["structured_inputs_loaded"]==11 and len(r["gate_evidence_identities"])==8)
 ck("ordered_eight_stage_reasoning_trace",[x["stage"] for x in r["reasoning_trace"]]==list(range(1,9)) and [x["name"] for x in r["reasoning_trace"]]==["rollout_contract","belief_reconciliation","geometry_jacobian_relinearization","coupled_operator_reconstruction","recursive_contact_transition","bounded_uncertainty_pruning","causal_path_cost","robust_minimax_projection"])
 ck("trace_identities_match_verified_lineage",[x["evidence_identity"] for x in r["reasoning_trace"]]==r["gate_evidence_identities"])
 proposal=r["first_action_proposal"];ck("projected_hold_proposal_is_dimensioned",proposal["action_id"]=="hold" and proposal["action_scale"]==0. and len(proposal["action_coordinate_ids"])==len(proposal["action_coordinate_units"])==len(proposal["action_coordinate_values"])==15 and proposal["within_declared_limits"])
 ck("projected_hold_coordinates_are_zero",not any(proposal["action_coordinate_values"]))
 alts=r["alternative_first_actions"];ck("three_first_action_alternatives_returned",[x["action_id"] for x in alts]==["reverse","hold","forward"] and all(len(x["action_coordinate_values"])==15 and x["within_declared_limits"] for x in alts))
 ck("complete_policy_and_corner_alternatives_returned",r["policy_alternative_count"]==len(r["policy_alternatives"])==22 and r["decision_uncertainty_corner_count"]==32 and r["policy_corner_evaluation_count"]==704)
 ck("normal_minimax_and_strict_abstention_preserved",r["selected_leaf_node_index"]==26 and r["selected_action_path"]==["hold","hold","hold"] and r["normal_policy_verdict"]=="select" and r["strict_policy_verdict"]=="abstain")
 ck("strict_abstention_blocks_execution_eligibility",not r["execution_eligible"] and r["execution_ineligibility_reason"]=="strict_policy_abstained_and_provider_is_advisory_only")
 with tempfile.TemporaryDirectory(prefix="wm652-g9-dynamic-") as t:
  td=Path(t);z=copy.deepcopy(q);z["fresh_observation"]["rigid_center_m"][0]+=4e-7;z["fresh_observation"]["rigid_linear_velocity_m_s"][0]+=4e-4;p=td/"dynamic.json";p.write_bytes(canonical(z));dynamic=compile_dynamic_multistep_physical_provider(p,EX,EV)
  ck("bounded_observation_changes_result_without_code",not dynamic["dynamic_input_matches_reference"] and dynamic["observation_change_from_reference"]["position_norm_m"]>0 and dynamic["observation_change_from_reference"]["velocity_norm_m_s"]>0 and dynamic["dynamic_multistep_provider_receipt_id"]!=r["dynamic_multistep_provider_receipt_id"])
  ck("dynamic_recomputation_changes_internal_lineage_and_preserves_safety",dynamic["dynamic_minimax_receipt_id"]!=r["dynamic_minimax_receipt_id"] and dynamic["dynamic_causal_cost_receipt_id"]!=r["dynamic_causal_cost_receipt_id"] and dynamic["selected_leaf_node_index"]==26 and dynamic["strict_policy_verdict"]=="abstain" and not dynamic["execution_eligible"])
 ck("zero_code_network_and_nonvisual_boundary",r["user_code_files_executed"]==r["callbacks_executed"]==r["network_requests_performed"]==0 and not r["visual_processing_performed"])
 ck("proposal_only_without_training_dispatch_or_deployment",r["action_proposal_only"] and not r["action_dispatched"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["safety_approval_received"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm652-g9-cli-") as t:
  td=Path(t);out=td/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"run_dynamic_multistep_physical_provider.py"),"--request",str(REQ),"--examples-root",str(EX),"--evidence-root",str(EV),"--output",str(out)],cwd=td,capture_output=True,text=True,timeout=180);att=[]
  for mut in (lambda x:x.__setitem__("provider_id","external"),lambda x:x["inputs"].__setitem__("action","../data/round-652-multistep-robust-minimax-projection-evidence.json"),lambda x:x["user_code_files"].append("callback.py"),lambda x:x.__setitem__("network_access",True),lambda x:x["modalities"].__setitem__("video_input",True),lambda x:x["authority"].__setitem__("hardware_dispatch_permitted",True),lambda x:x["fresh_observation"].__setitem__("node_index",8)):
   z=copy.deepcopy(q);mut(z);att.append(rejected(z))
  badroot=td/"evidence";badroot.mkdir()
  for name in q["evidence_files"].values():(badroot/name).write_bytes((EV/name).read_bytes())
  bad=json.loads((badroot/q["evidence_files"]["gate8"]).read_text());bad["evidence_identity"]="0"*64;(badroot/q["evidence_files"]["gate8"]).write_bytes(canonical(bad));att.append(rejected(evidence=badroot));installed=json.loads(out.read_text()) if out.is_file() else {};ck("determinism_cli_and_path_provider_observation_code_network_visual_authority_lineage_controls",compile_dynamic_multistep_physical_provider(REQ,EX,EV)["dynamic_multistep_provider_receipt_id"]==r["dynamic_multistep_provider_receipt_id"] and run.returncode==0 and installed.get("dynamic_multistep_provider_receipt_id")==r["dynamic_multistep_provider_receipt_id"] and all(att))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round652.dynamic-multistep-physical-provider-evidence.v1","round":652,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"dynamic_multistep_provider_receipt_id":r["dynamic_multistep_provider_receipt_id"],"gate_8_evidence_identity":r["gate_evidence_identities"][-1],"evidence_files_verified":r["evidence_files_verified"],"structured_inputs_loaded":r["structured_inputs_loaded"],"reasoning_stage_count":len(r["reasoning_trace"]),"selected_leaf_node_index":r["selected_leaf_node_index"],"selected_action_path":r["selected_action_path"],"projected_first_action":proposal["action_id"],"policy_alternative_count":r["policy_alternative_count"],"strict_policy_verdict":r["strict_policy_verdict"],"execution_eligible":False,"dynamic_observation_without_code_verified":True,"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-652-dynamic-multistep-physical-provider-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.unified_multibody_reasoning_provider import UnifiedMultibodyProviderError,compile_unified_multibody_reasoning
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 request_path=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";examples=ROOT/"examples";evidence=ROOT/"data";request=json.loads(request_path.read_text(encoding="utf-8"))
 def compile_value(value=request,evidence_root=evidence):
  with tempfile.TemporaryDirectory(prefix="wm649-g9-value-") as t:
   path=Path(t)/"request.json";path.write_bytes(canonical(value));return compile_unified_multibody_reasoning(path,examples,evidence_root)
 def rejected(value=request,evidence_root=evidence):
  try:compile_value(value,evidence_root)
  except (UnifiedMultibodyProviderError,OSError,ValueError):return True
  return False
 r=compile_unified_multibody_reasoning(request_path,examples,evidence);u=r["certificates"]["uncertainty"];ref=r["certificates"]["refinement"];state=r["next_state"]
 check("gate8_and_predecessor_lineage_bound",r["gate_evidence_identities"][-1]=="b51bc33a6ef46f1bc5d085544a60f1feca031876c8e343389e001f98ee97764c" and r["predecessor_evidence_identity"]=="775410089dd7f3c46b357b30af1f741a4488c73100bd3ffafd710c0f6dc2a10d")
 check("unified_provider_contract_verified",r["schema"]=="worldmodel.unified-multibody-reasoning-receipt.v1" and r["status"]=="zero_code_nonvisual_multibody_reasoning_verified" and r["provider_id"]=="worldmodel.builtin.nonvisual-multibody-reasoning.v1")
 check("all_evidence_and_inputs_bound",r["evidence_files_verified"]==8 and len(r["gate_evidence_identities"])==8 and r["structured_inputs_loaded"]==9)
 check("full_structured_next_state_returned",state["time_s"]==.01 and len(state["deformable_position_m"])==7 and len(state["deformable_velocity_m_s"])==7 and len(state["rigid_center_m"])==3 and len(state["rigid_orientation_quaternion_wxyz"])==4)
 check("terminal_contact_sets_preserved",state["active_contacts"]==["environment:sphere--moving-ceiling"] and state["released_contacts"]==["interbody:sphere--chain-face"])
 check("radius_uncertainty_preserves_event_order",u["strict_environment_first_for_all_radius_corners"] and u["sphere_radius_event_intervals_s"]["environment"][1]<u["sphere_radius_event_intervals_s"]["interbody"][0])
 check("all_rigid_parameter_corners_evaluated",len(u["rigid_mass_inertia_corners"])==4 and {x["mass_kg"] for x in u["rigid_mass_inertia_corners"]}=={1.9,2.1} and {x["principal_inertia_kg_m2"] for x in u["rigid_mass_inertia_corners"]}=={.0075,.0085})
 check("all_corner_operators_positive_and_coupled",min(x["minimum_delassus_eigenvalue_kg_inverse"] for x in u["rigid_mass_inertia_corners"])>=.0008 and min(x["cross_block_frobenius_kg_inverse"] for x in u["rigid_mass_inertia_corners"])>=1.)
 check("four_refinement_levels_against_exact_flow",[x["substep_count"] for x in ref["levels"]]==[1,2,4,8] and ref["exact_reference"]=="matrix_exponential_linear_elastic_flow")
 check("refinement_error_strictly_decreases",all(ref["levels"][i+1]["exact_reference_error_m"]<ref["levels"][i]["exact_reference_error_m"] for i in range(3)))
 check("first_order_or_better_convergence",ref["minimum_observed_convergence_rate"]>=.9 and min(ref["observed_convergence_rates"])>=.9)
 check("nested_scientific_receipts_present",set(r["certificates"])=={"event_order_receipt_id","contact_response_receipt_id","transition_receipt_id","lifecycle_receipt_id","uncertainty","refinement"})
 check("zero_code_network_and_visual_boundary",r["user_code_files_executed"]==r["callbacks_executed"]==r["network_requests_performed"]==r["image_inputs_processed"]==r["image_outputs_generated"]==r["video_inputs_processed"]==r["video_outputs_generated"]==0)
 check("no_training_hardware_or_authority_promotion",not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 check("deterministic_receipt",compile_unified_multibody_reasoning(request_path,examples,evidence)["unified_multibody_reasoning_receipt_id"]==r["unified_multibody_reasoning_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm649-g9-") as t:
  root=Path(t);out=root/"deep/output.json";run=subprocess.run([sys.executable,str(ROOT/"run_unified_multibody_reasoning.py"),"--request",str(request_path),"--examples-root",str(examples),"--evidence-root",str(evidence),"--output",str(out)],cwd=root,capture_output=True,text=True);relocated=run.returncode==0 and json.loads(out.read_text(encoding="utf-8"))["unified_multibody_reasoning_receipt_id"]==r["unified_multibody_reasoning_receipt_id"]
  traversal=copy.deepcopy(request);traversal["inputs"]["mesh"]="../data/round-649-multibody-contact-lifecycle-audit-evidence.json";provider=copy.deepcopy(request);provider["provider_id"]="external.visual-provider";code=copy.deepcopy(request);code["user_code_files"]=["callback.py"];threshold=copy.deepcopy(request);threshold["uncertainty"]["minimum_corner_cross_block_frobenius_kg_inverse"]=2.;badroot=root/"evidence";badroot.mkdir();
  for name in request["evidence_files"].values():(badroot/name).write_bytes((evidence/name).read_bytes())
  bad=json.loads((badroot/request["evidence_files"]["gate8"]).read_text());bad["evidence_identity"]="0"*64;(badroot/request["evidence_files"]["gate8"]).write_bytes(canonical(bad));check("cli_and_traversal_provider_code_threshold_evidence_controls",relocated and rejected(traversal) and rejected(provider) and rejected(code) and rejected(threshold) and rejected(evidence_root=badroot))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round649.unified-multibody-reasoning-provider-evidence.v1","round":649,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"unified_multibody_reasoning_receipt_id":r["unified_multibody_reasoning_receipt_id"],"gate_8_evidence_identity":r["gate_evidence_identities"][-1],"evidence_files_verified":r["evidence_files_verified"],"structured_inputs_loaded":r["structured_inputs_loaded"],"rigid_uncertainty_corner_count":len(u["rigid_mass_inertia_corners"]),"environment_event_time_interval_s":u["sphere_radius_event_intervals_s"]["environment"],"interbody_event_time_interval_s":u["sphere_radius_event_intervals_s"]["interbody"],"minimum_corner_delassus_eigenvalue_kg_inverse":min(x["minimum_delassus_eigenvalue_kg_inverse"] for x in u["rigid_mass_inertia_corners"]),"minimum_corner_cross_block_frobenius_kg_inverse":min(x["cross_block_frobenius_kg_inverse"] for x in u["rigid_mass_inertia_corners"]),"minimum_observed_convergence_rate":ref["minimum_observed_convergence_rate"],"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-649-unified-multibody-reasoning-provider-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())

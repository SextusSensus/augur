from __future__ import annotations
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conforming_tetrahedral_mesh_contract import canonical
from src.unified_mesh_transition_provider import UnifiedMeshTransitionError,compile_unified_mesh_transition
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 request_path=ROOT/"examples/round646_multielement_mechanics/unified-mesh-transition-request.json";request=json.loads(request_path.read_text());evidence_root=ROOT/"data"
 def rejected(path=request_path,root=evidence_root):
  try:compile_unified_mesh_transition(path,root)
  except (UnifiedMeshTransitionError,OSError,ValueError):return True
  return False
 receipt=compile_unified_mesh_transition(request_path,evidence_root)
 check("gate8_evidence_lineage_bound",receipt["evidence_identities"][-1]=="69b07da1a48133dbc752350ec38c28e959ea9a13678caa92e467c915d101ac73")
 check("builtin_provider_contract_bound",receipt["provider"]=={"provider_id":"builtin.round646.multielement_constrained","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"analytical_repository_fixture"} and bool(receipt["provider_receipt"]["provider_receipt_id"]))
 check("single_structured_transition_operation",receipt["operation"]=="predict_multielement_constrained_transition" and receipt["time_step_s"]==.01)
 check("all_eight_gate_evidence_identities_bound",len(receipt["evidence_identities"])==8 and len(set(receipt["evidence_identities"]))==8)
 check("unified_output_contract_emitted",receipt["schema"]=="worldmodel.unified-nonvisual-mesh-transition.v1" and receipt["status"]=="unified_multielement_transition_verified")
 state=receipt["next_mesh_state"];check("mesh_state_and_time_emitted",state["time"]=={"tick":1,"seconds":.01} and set(state["position_m"])==set(receipt["node_ids"])==set(state["velocity_m_s"]))
 constraint=receipt["constraint_certificate"];check("monolithic_constraint_certificate_propagated",constraint["selected_active_contact_ids"]==["n3-floor"] and constraint["equality_residual_m_s"]<1e-12 and constraint["complementarity_residual_n_m"]<1e-12 and constraint["stationarity_residual_n_s"]<1e-12)
 surface=receipt["surface_certificate"];check("surface_friction_certificate_propagated",surface["normal_impulse_n_s"]==[0.0,0.0,6.0] and surface["frictional_work_j"]<0 and surface["declared_pressure_not_applied_to_velocity"] is True)
 self_contact=receipt["self_contact_certificate"];check("self_contact_topology_certificate_propagated",self_contact=={"raw_proximity_candidate_count":3,"accepted_self_contact_pair_count":0,"one_ring_exclusion_verified":True})
 uncertainty=receipt["uncertainty_certificate"];check("uncertainty_conservation_and_convergence_propagated",uncertainty["scenario_count"]==4 and uncertainty["maximum_energy_conservation_residual_j"]<1e-12 and uncertainty["minimum_observed_convergence_order"]>1.9)
 check("structured_nonvisual_modalities_only",all(receipt[k]==0 for k in ["image_inputs_processed","image_outputs_generated","video_inputs_processed","video_outputs_generated"]))
 check("zero_code_callbacks_and_network",receipt["user_code_files_executed"]==receipt["callbacks_executed"]==receipt["network_requests_performed"]==0)
 check("deterministic_provider_receipt",compile_unified_mesh_transition(request_path,evidence_root)["unified_mesh_transition_receipt_id"]==receipt["unified_mesh_transition_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm646-g9-") as temporary:
  root=Path(temporary);out=root/"deep/output.json";done=subprocess.run([sys.executable,str(ROOT/"run_unified_mesh_transition.py"),"--request",str(request_path),"--evidence-root",str(evidence_root),"--output",str(out)],cwd=root,capture_output=True,text=True);check("single_cli_relocation",done.returncode==0 and json.loads(out.read_text())["unified_mesh_transition_receipt_id"]==receipt["unified_mesh_transition_receipt_id"])
  request_root=root/"request";request_root.mkdir()
  for filename in request["inputs"].values():shutil.copyfile(request_path.parent/filename,request_root/filename)
  def write(value):path=request_root/"request.json";path.write_bytes(canonical(value));return path
  traversal=copy.deepcopy(request);traversal["inputs"]["mesh"]="../conforming-tetrahedral-mesh.json";provider=copy.deepcopy(request);provider["provider"]["provider_id"]="untrusted.provider";check("input_traversal_and_provider_substitution_rejected",rejected(write(traversal)) and rejected(write(provider)))
  evidence_copy=root/"evidence";evidence_copy.mkdir()
  for item in request["required_evidence"]:shutil.copyfile(evidence_root/item["file"],evidence_copy/item["file"])
  gate8_path=evidence_copy/request["required_evidence"][-1]["file"];gate8=json.loads(gate8_path.read_text());gate8["evidence_identity"]="0"*64;gate8_path.write_bytes(canonical(gate8));user_code=copy.deepcopy(request);user_code["user_code_files"]=["custom.py"];authority=copy.deepcopy(request);authority["authority"]["physical_execution_authorized"]=True;check("evidence_user_code_and_authority_attacks_rejected",rejected(write(request),evidence_copy) and rejected(write(user_code)) and rejected(write(authority)))
 passed=sum(item["passed"] for item in checks);evidence={"schema":"worldmodel.round646.unified-mesh-transition-provider-evidence.v1","round":646,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"unified_mesh_transition_receipt_id":receipt["unified_mesh_transition_receipt_id"],"provider_receipt_id":receipt["provider_receipt"]["provider_receipt_id"],"gate8_evidence_identity":receipt["evidence_identities"][-1],"evidence_files_verified":8,"scenario_count":uncertainty["scenario_count"],"node_count":len(receipt["node_ids"]),"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_inputs_processed":0,"visual_outputs_generated":0,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-646-unified-mesh-transition-provider-evidence.json").write_bytes(canonical(evidence))
 if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())

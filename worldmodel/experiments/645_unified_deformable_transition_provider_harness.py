from __future__ import annotations
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.deformable_physical_state_contract import canonical
from src.holonomic_closed_chain import compile_holonomic_closed_chain
from src.unified_deformable_transition_provider import UnifiedDeformableTransitionError,compile_unified_deformable_transition
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 request_path=ROOT/"examples/round645_deformable_reasoning/unified-transition-request.json";request=json.loads(request_path.read_text());evidence_root=ROOT/"data";gate6=evidence_root/"round-645-deformable-contact-friction-evidence.json"
 def rejected(path=request_path,root=evidence_root):
  try:compile_unified_deformable_transition(path,root)
  except (UnifiedDeformableTransitionError,OSError,ValueError):return True
  return False
 receipt=compile_unified_deformable_transition(request_path,evidence_root)
 check("gate8_evidence_lineage_bound",receipt["evidence_identities"][-1]=="b4207a801ba1e1c3527480b40a9d688f98740f93bf8c9d723696d78cd285d786")
 check("builtin_provider_contract_bound",receipt["provider"]=={"provider_id":"builtin.round645.deformable_closed_chain","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"analytical_repository_fixture"} and receipt["provider_receipt"]["provider_receipt_id"])
 check("single_structured_transition_operation",receipt["operation"]=="predict_coupled_physical_transition" and receipt["time_step_s"]==.01)
 check("all_eight_gate_evidence_identities_bound",len(receipt["evidence_identities"])==8 and len(set(receipt["evidence_identities"]))==8)
 check("unified_output_contract_emitted",receipt["schema"]=="worldmodel.unified-nonvisual-physical-transition.v1" and receipt["status"]=="unified_structured_transition_verified")
 deformable=receipt["next_deformable_velocity_state"];check("deformable_transition_state_and_time_emitted",deformable["state_id"]==receipt["initial_deformable_state_id"] and deformable["time"]=={"tick":1,"seconds":.01})
 with tempfile.TemporaryDirectory(prefix="wm645-g9-") as temporary:
  root=Path(temporary);chain_path=root/"chain.json";chain_path.write_bytes(canonical(receipt["next_closed_chain_velocity_state"]));chain_receipt=compile_holonomic_closed_chain(gate6,chain_path);check("closed_chain_output_velocity_is_compatible",chain_receipt["constraint_velocity_norm_m_s"]<1e-9)
  certificate=receipt["constraint_certificate"];check("constraint_and_uncertainty_certificates_propagated",certificate["scenario_count"]==32 and certificate["worst_constraint_residual_m_s"]<1e-12 and certificate["constraint_conservation_verified"] is True)
  check("structured_nonvisual_modalities_only",all(receipt[k]==0 for k in ["image_inputs_processed","image_outputs_generated","video_inputs_processed","video_outputs_generated"]))
  check("zero_code_callbacks_and_network",receipt["user_code_files_executed"]==receipt["callbacks_executed"]==receipt["network_requests_performed"]==0)
  check("deterministic_provider_receipt",compile_unified_deformable_transition(request_path,evidence_root)["unified_transition_receipt_id"]==receipt["unified_transition_receipt_id"])
  out=root/"deep/output.json";done=subprocess.run([sys.executable,str(ROOT/"run_unified_deformable_transition.py"),"--request",str(request_path),"--evidence-root",str(evidence_root),"--output",str(out)],cwd=root,capture_output=True,text=True);check("single_cli_relocation",done.returncode==0 and json.loads(out.read_text())["unified_transition_receipt_id"]==receipt["unified_transition_receipt_id"])
  request_root=root/"request";request_root.mkdir()
  for filename in request["inputs"].values():shutil.copyfile(request_path.parent/filename,request_root/filename)
  def write(v):p=request_root/"request.json";p.write_bytes(canonical(v));return p
  traversal=copy.deepcopy(request);traversal["inputs"]["contact"]="../contact-plane.json";check("input_path_traversal_rejected",rejected(write(traversal)))
  provider=copy.deepcopy(request);provider["provider"]["provider_id"]="untrusted.provider";check("provider_substitution_rejected",rejected(write(provider)))
  evidence_copy=root/"evidence";evidence_copy.mkdir()
  for item in request["required_evidence"]:shutil.copyfile(evidence_root/item["file"],evidence_copy/item["file"])
  gate8_path=evidence_copy/request["required_evidence"][-1]["file"];gate8=json.loads(gate8_path.read_text());gate8["evidence_identity"]="0"*64;gate8_path.write_bytes(canonical(gate8));check("evidence_substitution_rejected",rejected(write(request),evidence_copy))
  user_code=copy.deepcopy(request);user_code["user_code_files"]=["custom.py"];authority=copy.deepcopy(request);authority["authority"]["physical_execution_authorized"]=True;check("user_code_and_authority_escalation_rejected",rejected(write(user_code)) and rejected(write(authority)))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round645.unified-deformable-transition-provider-evidence.v1","round":645,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"unified_transition_receipt_id":receipt["unified_transition_receipt_id"],"provider_receipt_id":receipt["provider_receipt"]["provider_receipt_id"],"gate8_evidence_identity":receipt["evidence_identities"][-1],"evidence_files_verified":8,"scenario_count":certificate["scenario_count"],"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_inputs_processed":0,"visual_outputs_generated":0,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-645-unified-deformable-transition-provider-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())

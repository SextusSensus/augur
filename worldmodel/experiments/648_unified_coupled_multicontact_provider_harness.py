from __future__ import annotations
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.unified_coupled_multicontact_provider import UnifiedCoupledMulticontactProviderError,compile_unified_coupled_multicontact_provider
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 request_path=ROOT/"examples/round648_coupled_multicontact/unified-multicontact-transition-request.json";evidence_root=ROOT/"data";request=json.loads(request_path.read_text())
 def rejected(path=request_path,root=evidence_root):
  try:compile_unified_coupled_multicontact_provider(path,root)
  except (UnifiedCoupledMulticontactProviderError,OSError,ValueError):return True
  return False
 r=compile_unified_coupled_multicontact_provider(request_path,evidence_root);state=r["next_state"]
 check("gate8_evidence_lineage_bound",r["evidence_identities"][-1]=="0e61128ea0e574b83fab73e74c537b8750625fec5930e9895da0c0a7f5fc76fa");check("builtin_provider_contract_bound",r["provider"]=={"provider_id":"builtin.round648.coupled_multicontact","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"analytical_repository_fixture"} and bool(r["provider_receipt"]["provider_receipt_id"]));check("single_structured_transition_operation",r["operation"]=="predict_coupled_multicontact_transition");check("all_eight_evidence_identities_bound",len(r["evidence_identities"])==len(set(r["evidence_identities"]))==8);check("unified_output_contract_emitted",r["schema"]=="worldmodel.unified-nonvisual-multicontact-transition.v1" and r["status"]=="unified_coupled_multicontact_transition_verified");check("structured_next_state_emitted",state["time"]=={"seconds":.01} and set(state["position_m"])==set(r["node_ids"])==set(state["velocity_m_s"]) and len(r["node_ids"])==7);event=r["event_certificate"];check("simultaneous_event_certificate_propagated",event["simultaneous_event_count"]==2 and event["contact_impulse_applied_once"] and abs(event["event_time_s"]-.0090272059936781)<1e-15);contact=r["contact_certificate"];check("coupled_contact_certificate_propagated",contact["selected_regimes"]==["sticking","sliding"] and contact["minimum_next_element_volume_m3"]>.018 and contact["energy_minus_external_work_j"]<0);life=r["lifecycle_certificate"];check("lifecycle_no_zeno_certificate_propagated",not life["zeno_detected"] and all(x==2 for x in life["transition_counts"].values()) and life["minimum_event_separation_s"]>.0014);unc=r["uncertainty_certificate"];check("uncertainty_convergence_certificate_propagated",unc["friction_corner_count"]==4 and unc["stable_active_set"]==["sticking","sliding"] and unc["minimum_gap_convergence_rate"]>1 and abs(unc["finest_self_gap_drift_m"])<1.4e-5);check("structured_nonvisual_modalities_only",all(r[k]==0 for k in ("image_inputs_processed","image_outputs_generated","video_inputs_processed","video_outputs_generated")));check("zero_code_callbacks_and_network",r["user_code_files_executed"]==r["callbacks_executed"]==r["network_requests_performed"]==0);check("nonexecuting_authority_preserved",r["repository_fixture_only"] and r["simulation_step_computed"] and not r["physical_dynamics_executed"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"]);check("deterministic_provider_receipt",compile_unified_coupled_multicontact_provider(request_path,evidence_root)["unified_multicontact_transition_receipt_id"]==r["unified_multicontact_transition_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm648-g9-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"run_unified_coupled_multicontact.py"),"--request",str(request_path),"--evidence-root",str(evidence_root),"--output",str(out)],cwd=root,capture_output=True,text=True);check("single_cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["unified_multicontact_transition_receipt_id"]==r["unified_multicontact_transition_receipt_id"])
  request_root=root/"request";request_root.mkdir()
  for filename in request["inputs"].values():shutil.copyfile(request_path.parent/filename,request_root/filename)
  def write(value):p=request_root/"request.json";p.write_bytes(canonical(value));return p
  attacks=[]
  for mutate in ("traversal","provider","user_code","callback","network","authority"):
   a=copy.deepcopy(request)
   if mutate=="traversal":a["inputs"]["mesh"]="../nonlocal-tetrahedral-chain.json"
   elif mutate=="provider":a["provider"]["provider_id"]="untrusted.provider"
   elif mutate=="user_code":a["user_code_files"]=["custom.py"]
   elif mutate=="callback":a["callbacks"]=["after.py"]
   elif mutate=="network":a["network_access"]="enabled"
   else:a["authority"]["physical_execution_authorized"]=True
   attacks.append(copy.deepcopy(a))
  attack_results=[]
  for i,a in enumerate(attacks):p=request_root/f"attack-{i}.json";p.write_bytes(canonical(a));attack_results.append(rejected(p))
  eroot=root/"evidence";eroot.mkdir();shutil.copyfile(evidence_root/request["predecessor_evidence"]["file"],eroot/request["predecessor_evidence"]["file"])
  for item in request["required_evidence"]:shutil.copyfile(evidence_root/item["file"],eroot/item["file"])
  g8=eroot/request["required_evidence"][-1]["file"];value=json.loads(g8.read_text());value["evidence_identity"]="0"*64;g8.write_bytes(canonical(value));check("traversal_provider_code_callback_network_authority_evidence_attacks",all(attack_results) and rejected(write(request),eroot))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round648.unified-coupled-multicontact-provider-evidence.v1","round":648,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"unified_multicontact_transition_receipt_id":r["unified_multicontact_transition_receipt_id"],"provider_receipt_id":r["provider_receipt"]["provider_receipt_id"],"gate8_evidence_identity":r["evidence_identities"][-1],"evidence_files_verified":8,"node_count":len(r["node_ids"]),"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"visual_inputs_processed":0,"visual_outputs_generated":0,"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(evidence_root/"round-648-unified-coupled-multicontact-provider-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())

"""Round 323 sealed JSON-only calibration-bundle compiler audit."""
import copy,hashlib,importlib.util,json,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r320",ROOT/"experiments"/"320_orientation_noise_bound_calibration_harness.py");r320=importlib.util.module_from_spec(spec);spec.loader.exec_module(r320)
spec2=importlib.util.spec_from_file_location("r316",ROOT/"experiments"/"316_bounded_angular_jerk_reachable_set_harness.py");r316=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(r316)
from src.certified_rotating_ellipsoid_feedback import rotation_exponential
from src.contracts import ContractValidationError
from src.no_code_calibration_bundle import compile_no_code_calibration_bundle,compile_no_code_calibration_bundle_file,verify_no_code_calibration_bundle
from src.orientation_noise_calibration import dispatch_orientation_noise_bound
from src.sealed_evaluation import canonical

def episode(prefix,index,device,version,regime,embodiment,jerk):
 times=np.array([0.,.002,.004,.006]);obs=[]
 for t in times:
  orientation=rotation_exponential(np.array([0.,0.,jerk*t**3/6]));obs.append({"timestamp":float(t),"observed":True,"orientation_world":orientation.tolist()})
 return{"episode_id":f"{prefix}-{index:03d}","sensor_device":device,"estimator_version":version,"motion_regime":regime,"embodiment":embodiment,"observations":obs}
def fixtures():
 ocal,oeval=r320.datasets();ocal=json.loads(json.dumps(ocal,default=lambda x:x.tolist()));oeval=json.loads(json.dumps(oeval,default=lambda x:x.tolist()))
 groups=[{"sensor_device":"cam_a","estimator_version":"pose_v1","motion_regime":"fast","embodiment":"arm_v1","reference_provenance":"synthetic_truth"},{"sensor_device":"imu_b","estimator_version":"fusion_v2","motion_regime":"smooth","embodiment":"mobile_v1","reference_provenance":"motion_capture"}]
 jcal=[];jeval=[]
 for prefix,g,base in(("arm",groups[0],8_000_000),("mobile",groups[1],2_000_000)):
  for i in range(49):jcal.append(episode(f"cal-{prefix}",i,g["sensor_device"],g["estimator_version"],g["motion_regime"],g["embodiment"],base+i*50_000))
  for i in range(100):jeval.append(episode(f"eval-{prefix}",i,g["sensor_device"],g["estimator_version"],g["motion_regime"],g["embodiment"],base+1_800_000 if i<92 else base+4_000_000))
 manifest={"schema_version":"worldmodel-no-code-calibration-manifest/1.0","frame":"world","angle_unit":"rad","angular_jerk_unit":"rad/s^3","groups":groups,"roles":{"orientation_calibration":"calibration","orientation_evaluation":"sealed_evaluation","jerk_calibration":"calibration","jerk_evaluation":"sealed_evaluation"},"orientation_calibration":{"alpha_numerator":1,"alpha_denominator":10,"quantum_microrad":1,"minimum_group_pairs":20},"jerk_calibration":{"alpha_numerator":1,"alpha_denominator":10,"minimum_group_episodes":20},"jerk_extraction":{"jerk_quantum_rad_s3":1,"minimum_samples":4,"minimum_time_span":.005,"logarithm_chart_limit_rad":3.},"drift_monitor":{"alpha":.1,"alternative_exceedance_probability":.3,"alarm_delta":.05},"delayed_labels":{"timeout":60.,"minimum_label_completion":.8},"claim_boundaries":["synthetic calibration only","no hardware authority","reference provenance is not truth"]}
 inputs={"orientation_calibration_records":ocal,"orientation_evaluation_records":oeval,"jerk_calibration_episodes":jcal,"jerk_evaluation_episodes":jeval};return json.loads(json.dumps(manifest)),json.loads(json.dumps(inputs))
def main():
 prior_path=ROOT/"data"/"round-322-delayed-label-commitment-ledger.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);manifest,inputs=fixtures();bundle=compile_no_code_calibration_bundle(manifest,inputs);verified=verify_no_code_calibration_bundle(bundle);permuted={key:value[::-1]for key,value in inputs.items()};reverse=compile_no_code_calibration_bundle(manifest,permuted);deterministic=bundle==compile_no_code_calibration_bundle(manifest,inputs)==reverse==verified
 orientation=bundle["sections"]["orientation_calibration"];unsupported=dispatch_orientation_noise_bound(orientation,"unknown","v9","impact");supported=all(value["status"]=="supported"for value in bundle["sections"]["safety_parameters"].values())
 malformed=0;fail_before_write=False
 with tempfile.TemporaryDirectory()as directory:
  root=Path(directory);bad_path=root/"bad.json";bad=copy.deepcopy(manifest);bad["frame"]="camera"
  try:compile_no_code_calibration_bundle_file(bad,inputs,bad_path)
  except ContractValidationError:malformed+=1
  fail_before_write=not bad_path.exists()and not bad_path.with_name("bad.json.tmp").exists();good_path=root/"bundle.json";written=compile_no_code_calibration_bundle_file(manifest,inputs,good_path);file_exact=good_path.read_bytes()==canonical(written)
 for transform in("units","roles","provenance"):
  bad=copy.deepcopy(manifest);bad_inputs=copy.deepcopy(inputs)
  if transform=="units":bad["angle_unit"]="degree"
  elif transform=="roles":bad["roles"]["jerk_evaluation"]="training"
  else:bad_inputs["orientation_calibration_records"][0]["reference_provenance"]="unknown-source"
  try:compile_no_code_calibration_bundle(bad,bad_inputs)
  except ContractValidationError:malformed+=1
 tampered=copy.deepcopy(bundle);first=next(iter(tampered["sections"]["safety_parameters"]));tampered["sections"]["safety_parameters"][first]["angular_jerk_bound"]+=1;tamper_rejected=False
 try:verify_no_code_calibration_bundle(tampered)
 except ContractValidationError:tamper_rejected=True
 arm=bundle["sections"]["safety_parameters"]["cam_a::pose_v1::fast"];world,_,_=r316.r.r.r.x.r.h.h.run();p0=world["observed_world"]["temporal_world"]["bodies"][0]["pose"]["position"];belief=r316.r.belief(p0+np.array([0,.02,0]),axes=(.04,.005,.003),omega=(0,0,0));belief["angular_acceleration_world"]=np.zeros(3);belief["angular_acceleration_covariance"]=np.zeros((3,3));belief["angular_jerk_bound"]=arm["angular_jerk_bound"];safety=r316.feedback(world,belief);consumed=belief["angular_jerk_bound"]==arm["angular_jerk_bound"]and safety["status"]in("certified_rotating_ellipsoid_feedback_proposal","abstained_no_joint_clf_rotating_ellipsoid_action","abstained_initial_rotating_ellipsoid_unsafe")
 section_names={"orientation_calibration","orientation_coverage","jerk_episode_reports","jerk_calibration","jerk_coverage","safety_parameters","coverage_monitor_initial_state","delayed_label_ledger_initial_state"};complete=set(bundle["sections"])==section_names and all(len(bundle["section_sha256"][name])==64 for name in section_names);bounded=len(canonical(bundle))<5_000_000 and len(bundle["sections"]["jerk_episode_reports"])==298;source_hash=hashlib.sha256((ROOT/"src"/"no_code_calibration_bundle.py").read_bytes()).hexdigest();nongrant=not bundle["status"]["execution_authorized"]and not safety["authority"]["execution_authorized"]
 gates=[("round322_delayed_label_evidence_is_preserved",prior["result"]=="PASS"and prior["summary"]["gates_passed"]==10),("json_only_inputs_compile_all_required_bundle_sections",complete),("deterministic_replay_record_permutation_and_file_bytes_are_exact",deterministic and file_exact),("unsupported_groups_abstain_and_supported_groups_are_explicit",unsupported["status"]=="abstained_unsupported_orientation_noise_group"and supported),("malformed_units_frames_roles_and_provenance_fail_before_write",malformed==4 and fail_before_write),("section_and_bundle_tampering_is_detected",tamper_rejected),("emitted_jerk_bound_reaches_round316_without_manual_transformation",consumed),("source_data_policy_hashes_and_claim_boundaries_are_complete",len(source_hash)==64 and len(bundle["manifest_sha256"])==64 and all(len(x)==64 for x in bundle["input_sha256"].values())and bundle["claim_boundaries"]==manifest["claim_boundaries"]),("memory_work_and_artifact_count_are_bounded",bounded),("bundle_monitor_ledger_and_safety_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":323,"title":"No-code JSON calibration bundle compiler","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"bundle_id":bundle["bundle_id"],"bundle_bytes":len(canonical(bundle)),"jerk_episode_reports":len(bundle["sections"]["jerk_episode_reports"]),"supported_groups":sum(value["status"]=="supported"for value in bundle["sections"]["safety_parameters"].values()),"arm_angular_jerk_bound":arm["angular_jerk_bound"],"safety_status":safety["status"],"source_sha256":source_hash,"round322_evidence_sha256":hashlib.sha256(prior_bytes).hexdigest(),"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"JSON-only data and policy compile deterministically into a tamper-evident, non-authorizing rotational calibration, monitoring, ledger, and bounded-safety bundle.","not_demonstrated":"Input truth, physical calibration quality, hardware safety, deployment approval, or authority."}}
 (ROOT/"data"/"round-323-no-code-calibration-bundle.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

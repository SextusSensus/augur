"""Round 320 sealed orientation-noise conformal calibration audit."""
import copy,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r319",ROOT/"experiments"/"319_sensor_derived_angular_jerk_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.certified_rotating_ellipsoid_feedback import rotation_exponential
from src.contracts import ContractValidationError
from src.orientation_noise_calibration import audit_orientation_noise_coverage,calibrate_orientation_noise,deserialize_orientation_noise_calibration,dispatch_orientation_noise_bound,geodesic_orientation_residual,quantize_orientation_residual_upward,serialize_orientation_noise_calibration
from src.sealed_evaluation import canonical
from src.sensor_angular_jerk import derive_sensor_angular_jerk_episode

def pairs(prefix,device,version,regime,provenance,quanta):
 axis=np.array([.3,-.4,.5]);axis/=np.linalg.norm(axis);out=[]
 for i,value in enumerate(quanta):
  reference=rotation_exponential(np.array([.01*i,-.003*i,.002*i]));observed=rotation_exponential(axis*value*1e-6)@reference;out.append({"pair_id":f"{prefix}-{i:03d}","sensor_device":device,"estimator_version":version,"motion_regime":regime,"reference_provenance":provenance,"reference_orientation_world":reference,"observed_orientation_world":observed})
 return out
def datasets():
 arm=list(range(100,541,10))+[550,560,570,580];mobile=list(range(50,491,10))+[500,510,520,530]
 cal=pairs("cal-arm","cam_a","pose_v1","fast","synthetic_truth",arm)+pairs("cal-mobile","imu_b","fusion_v2","smooth","motion_capture",mobile)
 evaluation=pairs("eval-arm","cam_a","pose_v1","fast","synthetic_truth",[530]*92+[700]*8)+pairs("eval-mobile","imu_b","fusion_v2","smooth","motion_capture",[480]*91+[650]*9)
 return cal,evaluation
def main():
 prior_path=ROOT/"data"/"round-319-sensor-derived-angular-jerk.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);cal,evaluation=datasets();model=calibrate_orientation_noise(cal,minimum_group_pairs=20);replay=calibrate_orientation_noise(cal,minimum_group_pairs=20);permuted=calibrate_orientation_noise(cal[::-1],minimum_group_pairs=20);restored=deserialize_orientation_noise_calibration(serialize_orientation_noise_calibration(model));audit=audit_orientation_noise_coverage(model,evaluation)
 axis=np.array([.2,-.3,.4]);axis/=np.linalg.norm(axis);reference=rotation_exponential(np.array([.4,-.2,.1]));positive=rotation_exponential(axis*.00123)@reference;negative=rotation_exponential(-axis*.00123)@reference;rp=geodesic_orientation_residual(reference,positive);rn=geodesic_orientation_residual(reference,negative);q=r.r.r.r.r.x.r.h.h.rot(32001);rf=geodesic_orientation_residual(q@reference,q@positive);geometry=abs(rp-.00123)<=1e-12 and abs(rn-rp)<=1e-12 and abs(rf-rp)<=1e-12;upward=quantize_orientation_residual_upward(10.2e-6)==11
 arm=model["groups"]["cam_a::pose_v1::fast"];rank=arm["rank_one_based"]==45;dispatch=dispatch_orientation_noise_bound(model,"cam_a","pose_v1","fast");unsupported=dispatch_orientation_noise_bound(model,"new_cam","pose_v9","impact");coverage=all(row["empirical_coverage"]>=.9 and row["clopper_pearson_interval"][0]<=row["empirical_coverage"]<=row["clopper_pearson_interval"][1]for row in audit["groups"].values());isolated=not set(model["fit_pair_ids"])&set(audit["evaluation_pair_ids"])
 times=np.array([0.,.031,.079,.142,.218,.31]);obs=r.observations(times,np.array([0.,0.,2.]));derived=derive_sensor_angular_jerk_episode(obs,orientation_noise_bound_rad=dispatch["orientation_noise_bound_rad"],minimum_time_span=.1);explicit=derive_sensor_angular_jerk_episode(obs,orientation_noise_bound_rad=arm["orientation_noise_bound_quanta"]*model["quantum_microrad"]*1e-6,minimum_time_span=.1);unchanged=derived["maximum_upper_jerk_norm"]==explicit["maximum_upper_jerk_norm"]and derived["maximum_angular_jerk_quanta"]==explicit["maximum_angular_jerk_quanta"]
 malformed=0
 bad=copy.deepcopy(cal);bad[0]["observed_orientation_world"][0,0]=2
 try:calibrate_orientation_noise(bad)
 except ContractValidationError:malformed+=1
 overlap=copy.deepcopy(evaluation);overlap[0]["pair_id"]=cal[0]["pair_id"]
 try:audit_orientation_noise_coverage(model,overlap)
 except ContractValidationError:malformed+=1
 mixed=copy.deepcopy(cal);mixed[0]["reference_provenance"]="metrology"
 try:calibrate_orientation_noise(mixed,minimum_group_pairs=20)
 except ContractValidationError:malformed+=1
 source_hash=hashlib.sha256((ROOT/"src"/"orientation_noise_calibration.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in(model,audit,dispatch,unsupported,derived,explicit));finite=len(model["fit_pair_ids"])==98 and len(audit["evaluation_pair_ids"])==200
 gates=[("round319_sensor_jerk_evidence_is_preserved",prior["result"]=="PASS"and prior["summary"]["gates_passed"]==10),("analytic_residual_sign_symmetry_and_global_frame_invariance_hold",geometry),("upward_microradian_quantization_and_rank_are_exact",upward and rank),("held_out_marginal_coverage_has_exact_binomial_intervals",coverage),("calibration_evaluation_isolation_and_integer_serialization_hold",isolated and model==replay==permuted==restored and isinstance(arm["orientation_noise_bound_quanta"],int)),("group_dispatch_is_exact_and_unknown_group_abstains",dispatch["orientation_noise_bound_quanta"]==arm["orientation_noise_bound_quanta"]and unsupported["status"]=="abstained_unsupported_orientation_noise_group"),("calibrated_noise_bound_propagates_through_round319_unchanged",unchanged),("reference_provenance_is_explicit_per_group",all(group["reference_provenance"]in("synthetic_truth","motion_capture")for group in model["groups"].values())),("malformed_rotations_overlap_mixed_provenance_hashes_and_work_hold",malformed==3 and len(source_hash)==64 and len(model["calibration_data_sha256"])==64 and finite),("all_calibration_audit_dispatch_and_jerk_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":320,"title":"Provenance-bound orientation-noise calibration","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"analytic_residual_rad":rp,"arm_rank":arm["rank_one_based"],"arm_noise_bound_quanta":arm["orientation_noise_bound_quanta"],"arm_noise_bound_rad":dispatch["orientation_noise_bound_rad"],"group_coverages":{k:v["empirical_coverage"]for k,v in audit["groups"].items()},"reference_provenances":{k:v["reference_provenance"]for k,v in model["groups"].items()},"jerk_upper_score":derived["maximum_upper_jerk_norm"],"source_sha256":source_hash,"calibration_data_sha256":model["calibration_data_sha256"],"round319_evidence_sha256":hashlib.sha256(prior_bytes).hexdigest(),"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Grouped conformal microradian bounds calibrate geodesic orientation residuals under explicit synthetic-truth or motion-capture provenance and propagate unchanged into jerk extraction.","not_demonstrated":"Reference truth, deployment exchangeability, partial-view validity, real hardware safety, or authority."}}
 (ROOT/"data"/"round-320-orientation-noise-bound-calibration.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

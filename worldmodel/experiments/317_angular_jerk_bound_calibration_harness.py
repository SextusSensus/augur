"""Round 317 sealed grouped angular-jerk conformal calibration audit."""
import copy, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r316",ROOT/"experiments"/"316_bounded_angular_jerk_reachable_set_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.angular_jerk_conformal_calibration import audit_grouped_angular_jerk_coverage,calibrate_grouped_angular_jerk,dispatch_angular_jerk_bound
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical

def records(prefix,embodiment,regime,values):
 return[{"episode_id":f"{prefix}-{i:03d}","embodiment":embodiment,"motion_regime":regime,"maximum_angular_jerk":float(value)}for i,value in enumerate(values)]
def datasets():
 calibration=records("cal-arm","arm_v1","aggressive",np.linspace(1e6,1e6+8.5e6/44*48,49))+records("cal-mobile","mobile_v1","smooth",np.linspace(2e5,2.4e6,49))
 evaluation=records("eval-arm","arm_v1","aggressive",[9e6]*92+[11e6]*8)+records("eval-mobile","mobile_v1","smooth",[2.2e6]*91+[3e6]*9)
 return calibration,evaluation
def main():
 prior_path=ROOT/"data"/"round-316-bounded-angular-jerk-reachable-set.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);calibration_records,evaluation_records=datasets()
 model=calibrate_grouped_angular_jerk(calibration_records,alpha=.1,minimum_group_episodes=20);replay=calibrate_grouped_angular_jerk(calibration_records,alpha=.1,minimum_group_episodes=20);permuted=calibrate_grouped_angular_jerk(calibration_records[::-1],alpha=.1,minimum_group_episodes=20);audit=audit_grouped_angular_jerk_coverage(model,evaluation_records,confidence=.95)
 arm=model["groups"]["arm_v1::aggressive"];exact_rank=arm["rank_one_based"]==45;exact_bound=abs(arm["angular_jerk_bound"]-9.5e6)<=1e-9
 low=calibrate_grouped_angular_jerk(calibration_records,alpha=.2,minimum_group_episodes=20);high=calibrate_grouped_angular_jerk(calibration_records,alpha=.05,minimum_group_episodes=20);monotone=all(low["groups"][key]["angular_jerk_bound"]<=model["groups"][key]["angular_jerk_bound"]<=high["groups"][key]["angular_jerk_bound"]for key in model["groups"])
 no_leak=all(x.startswith("cal-")for x in model["fit_episode_ids"])and not set(model["fit_episode_ids"])&set(audit["evaluation_episode_ids"]);coverage=all(row["empirical_coverage"]>=.9 and 0<=row["clopper_pearson_interval"][0]<=row["empirical_coverage"]<=row["clopper_pearson_interval"][1]<=1 for row in audit["groups"].values())
 supported=dispatch_angular_jerk_bound(model,"arm_v1","aggressive");unsupported=dispatch_angular_jerk_bound(model,"virtual_hand_v9","impact")
 world,_,_=r.r.r.r.x.r.h.h.run();p0=world["observed_world"]["temporal_world"]["bodies"][0]["pose"]["position"];fixture=r.r.belief(p0+np.array([0,.02,0]),axes=(.04,.005,.003),omega=(0,0,0));fixture["angular_acceleration_world"]=np.zeros(3);fixture["angular_acceleration_covariance"]=np.zeros((3,3));nominal=r.feedback(world,fixture);calibrated_belief=copy.deepcopy(fixture);calibrated_belief["angular_jerk_bound"]=supported["angular_jerk_bound"];calibrated_result=r.feedback(world,calibrated_belief);direct=copy.deepcopy(fixture);direct["angular_jerk_bound"]=9.5e6;direct_result=r.feedback(world,direct)
 malformed=0
 try:calibrate_grouped_angular_jerk(calibration_records,alpha=0)
 except ContractValidationError:malformed+=1
 bad=copy.deepcopy(calibration_records);bad[0]["maximum_angular_jerk"]=-1
 try:calibrate_grouped_angular_jerk(bad)
 except ContractValidationError:malformed+=1
 overlap=copy.deepcopy(evaluation_records);overlap[0]["episode_id"]=calibration_records[0]["episode_id"]
 try:audit_grouped_angular_jerk_coverage(model,overlap)
 except ContractValidationError:malformed+=1
 source_hash=hashlib.sha256((ROOT/"src"/"angular_jerk_conformal_calibration.py").read_bytes()).hexdigest();nongrant=not model["authority"]["execution_authorized"]and not audit["authority"]["execution_authorized"]and not supported["authority"]["execution_authorized"]and not unsupported["authority"]["execution_authorized"]and not calibrated_result["authority"]["execution_authorized"]
 gates=[("round316_positive_evidence_is_preserved",prior["result"]=="PASS"and prior["summary"]["gates_passed"]==10),("exact_finite_sample_rank_and_bound_hold",exact_rank and exact_bound),("held_out_marginal_coverage_and_exact_binomial_intervals_hold",coverage),("calibration_fit_never_reads_sealed_evaluation",no_leak),("bounds_are_monotone_with_requested_confidence",monotone),("group_dispatch_is_exact_and_unseen_groups_abstain",supported["angular_jerk_bound"]==arm["angular_jerk_bound"]and unsupported["status"]=="abstained_unsupported_angular_jerk_group"and unsupported["angular_jerk_bound"]is None),("calibrated_bound_reaches_round316_unchanged",nominal["selected_action"]is not None and calibrated_result["selected_action"]is None and calibrated_result["status"]==direct_result["status"]),("replay_and_permutation_invariance_are_exact",model==replay and model==permuted),("malformed_overlap_hashes_and_finite_work_hold",malformed==3 and len(source_hash)==64 and len(model["calibration_data_sha256"])==64 and len(audit["evaluation_data_sha256"])==64 and len(model["fit_episode_ids"])==98 and len(audit["evaluation_episode_ids"])==200),("all_calibration_audit_dispatch_and_safety_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":317,"title":"Grouped split-conformal angular-jerk bound calibration","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"arm_rank":arm["rank_one_based"],"arm_bound":arm["angular_jerk_bound"],"group_coverages":{k:v["empirical_coverage"]for k,v in audit["groups"].items()},"group_clopper_pearson_intervals":{k:v["clopper_pearson_interval"]for k,v in audit["groups"].items()},"unsupported_status":unsupported["status"],"nominal_status":nominal["status"],"calibrated_safety_status":calibrated_result["status"],"source_sha256":source_hash,"calibration_data_sha256":model["calibration_data_sha256"],"evaluation_data_sha256":audit["evaluation_data_sha256"],"round316_evidence_sha256":hashlib.sha256(prior_bytes).hexdigest(),"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Grouped split-conformal episode maxima calibrate finite-sample marginal angular-jerk bounds and dispatch them unchanged into bounded-jerk safety.","not_demonstrated":"Deployment exchangeability, universal conditional coverage, real-hardware calibration, adversarial robustness, safety approval, or authority."}}
 (ROOT/"data"/"round-317-angular-jerk-bound-calibration.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

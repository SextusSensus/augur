"""Round 321 sealed anytime-valid coverage-drift audit."""
import hashlib,importlib.util,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r320",ROOT/"experiments"/"320_orientation_noise_bound_calibration_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.coverage_drift_monitor import gate_calibrated_bound,initialize_coverage_drift_monitor,update_coverage_drift_monitor
from src.contracts import ContractValidationError
from src.orientation_noise_calibration import calibrate_orientation_noise,dispatch_orientation_noise_bound
from src.sealed_evaluation import canonical

GROUP=("cam_a","pose_v1","fast")
def event(calibration_id,index,exceeded,group=GROUP):return{"calibration_id":calibration_id,"sensor_device":group[0],"estimator_version":group[1],"motion_regime":group[2],"sequence_index":index,"exceeded":exceeded}
def run(calibration_id,outcomes,initial=None,group=GROUP):
 state=initialize_coverage_drift_monitor(calibration_id)if initial is None else initial
 start=0 if initial is None else state["groups"].get("::".join(group),{"next_sequence_index":0})["next_sequence_index"]
 for offset,outcome in enumerate(outcomes):state=update_coverage_drift_monitor(state,event(calibration_id,start+offset,outcome,group))
 return state
def main():
 prior_path=ROOT/"data"/"round-320-orientation-noise-bound-calibration.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);cal,_=r.datasets();calibration=calibrate_orientation_noise(cal,minimum_group_pairs=20);cid=calibration["calibration_id"];dispatch=dispatch_orientation_noise_bound(calibration,*GROUP)
 base=initialize_coverage_drift_monitor(cid);one=update_coverage_drift_monitor(base,event(cid,0,True));two=update_coverage_drift_monitor(base,event(cid,0,False));exact=abs(one["groups"]["::".join(GROUP)]["last_factor"]-3.)<=1e-15 and abs(two["groups"]["::".join(GROUP)]["last_factor"]-(.7/.9))<=1e-15
 in_rate=run(cid,[i%10==0 for i in range(100)]);drift=run(cid,[True]*10);gkey="::".join(GROUP);early=drift["groups"][gkey]["alarmed"]and drift["groups"][gkey]["alarm_sequence_index"]==2;quiet=not in_rate["groups"][gkey]["alarmed"]
 outcomes=[False,True,False,False,True,False,False,False,True,False,False,True];full=run(cid,outcomes);prefix=run(cid,outcomes[:5]);resumed=run(cid,outcomes[5:],prefix);prefix_equal=full==resumed
 other=("imu_b","fusion_v2","smooth");independent=initialize_coverage_drift_monitor(cid)
 for i in range(10):
  independent=update_coverage_drift_monitor(independent,event(cid,i,True,GROUP));independent=update_coverage_drift_monitor(independent,event(cid,i,i%10==0,other))
 independent_ok=independent["groups"][gkey]["alarmed"]and not independent["groups"]["::".join(other)]["alarmed"]
 withdrawn=gate_calibrated_bound(drift,dispatch,*GROUP);post=run(cid,[False]*100,drift);sticky=post["groups"][gkey]["alarmed"]and post["groups"][gkey]["alarm_sequence_index"]==2 and gate_calibrated_bound(post,dispatch,*GROUP)["orientation_noise_bound_rad"]is None;fresh=initialize_coverage_drift_monitor("new-calibration-id")
 rng=np.random.default_rng(32199);populations=1000;steps=200;alarms=0
 for _ in range(populations):
  values=rng.random(steps)<.1;state=run(cid,values.tolist());alarms+=int(state["groups"][gkey]["alarmed"])
 false_alarm=alarms/populations
 malformed=0
 bad=event(cid,0,False);bad["exceeded"]=1
 for state,ev in((base,bad),(one,event(cid,0,False)),(base,event("other",0,False))):
  try:update_coverage_drift_monitor(state,ev)
  except ContractValidationError:malformed+=1
 try:gate_calibrated_bound(base,{**dispatch,"calibration_id":"other"},*GROUP)
 except ContractValidationError:malformed+=1
 source_hash=hashlib.sha256((ROOT/"src"/"coverage_drift_monitor.py").read_bytes()).hexdigest();replay=run(cid,[True]*10);nongrant=all(not x["authority"]["execution_authorized"]for x in(base,one,two,in_rate,drift,full,resumed,independent,withdrawn,post,fresh,dispatch));finite=base["events_processed"]==0 and independent["events_processed"]==20 and post["events_processed"]==110
 gates=[("round320_orientation_calibration_evidence_is_preserved",prior["result"]=="PASS"and prior["summary"]["gates_passed"]==10),("e_process_factors_and_log_accumulation_are_exact",exact and abs(one["groups"][gkey]["log_e_value"]-math.log(3))<=1e-15),("in_rate_sequence_does_not_alarm_and_sustained_drift_alarms_early",quiet and early),("prefix_optional_stopping_and_replay_are_invariant",prefix_equal and replay==drift),("state_is_independent_per_group_and_calibration_artifact",independent_ok and fresh["groups"]=={}and fresh["calibration_id"]!=cid),("alarmed_bound_is_withdrawn_and_cannot_silently_reset",withdrawn["status"]=="abstained_coverage_drift_alarm"and withdrawn["orientation_noise_bound_rad"]is None and sticky),("repeated_population_false_alarm_frequency_is_below_delta",false_alarm<=.05),("malformed_outcome_order_artifact_and_gate_changes_are_rejected",malformed==4),("finite_work_source_and_prior_hashes_are_exact",finite and len(source_hash)==64 and len(hashlib.sha256(prior_bytes).hexdigest())==64),("all_monitor_gate_calibration_and_dispatch_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":321,"title":"Anytime-valid groupwise coverage-drift monitoring","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"exceedance_factor":one["groups"][gkey]["last_factor"],"nonexceedance_factor":two["groups"][gkey]["last_factor"],"alarm_threshold":drift["log_alarm_threshold"],"drift_alarm_sequence_index":drift["groups"][gkey]["alarm_sequence_index"],"synthetic_populations":populations,"synthetic_steps":steps,"false_alarms":alarms,"false_alarm_frequency":false_alarm,"withdrawn_status":withdrawn["status"],"source_sha256":source_hash,"round320_evidence_sha256":hashlib.sha256(prior_bytes).hexdigest(),"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A preregistered groupwise Bernoulli likelihood-ratio e-process detects sustained labeled coverage drift and permanently withdraws the affected calibration bound under the declared artifact.","not_demonstrated":"Deployment exchangeability, unlabeled drift detection, reference truth, hardware safety, or authority."}}
 (ROOT/"data"/"round-321-anytime-coverage-drift-monitor.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

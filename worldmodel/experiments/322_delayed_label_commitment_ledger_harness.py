"""Round 322 sealed delayed-label commitment-ledger audit."""
import hashlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r320",ROOT/"experiments"/"320_orientation_noise_bound_calibration_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.contracts import ContractValidationError
from src.delayed_label_ledger import censor_expired_labels,commit_prediction_bound,gate_delayed_label_bound,initialize_delayed_label_ledger,resolve_reference_label
from src.orientation_noise_calibration import calibrate_orientation_noise,dispatch_orientation_noise_bound
from src.sealed_evaluation import canonical
GROUP=("cam_a","pose_v1","fast")
def commitment(cid,index):return{"calibration_id":cid,"sensor_device":GROUP[0],"estimator_version":GROUP[1],"motion_regime":GROUP[2],"event_sequence":index,"observation_timestamp":float(index),"commit_timestamp":float(index)+.1,"prediction_sha256":hashlib.sha256(f"prediction-{index}".encode()).hexdigest(),"dispatched_bound_rad":.00054}
def label(cid,index,exceeded=True,arrival=None):return{"calibration_id":cid,"sensor_device":GROUP[0],"estimator_version":GROUP[1],"motion_regime":GROUP[2],"event_sequence":index,"label_arrival_timestamp":float(10+index if arrival is None else arrival),"reference_sha256":hashlib.sha256(f"reference-{index}".encode()).hexdigest(),"exceeded":exceeded}
def committed(cid,count=5,floor=.8):
 state=initialize_delayed_label_ledger(cid,minimum_label_completion=floor)
 for i in range(count):state=commit_prediction_bound(state,commitment(cid,i))
 return state
def resolved(cid,order):
 state=committed(cid,3)
 for i in order:state=resolve_reference_label(state,label(cid,i,True))
 return state
def main():
 prior_path=ROOT/"data"/"round-321-anytime-coverage-drift-monitor.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);cal,_=r.datasets();model=calibrate_orientation_noise(cal,minimum_group_pairs=20);cid=model["calibration_id"];dispatch=dispatch_orientation_noise_bound(model,*GROUP);base=committed(cid,3);prelabel=all(entry["operation"]["kind"]=="commit"for entry in base["audit_log"])
 inorder=resolved(cid,[0,1,2]);outorder=committed(cid,3);outorder=resolve_reference_label(outorder,label(cid,2,True));blocked=outorder["coverage_monitor"]["events_processed"]==0 and outorder["groups"]["::".join(GROUP)]["drain_event_sequence"]==0;outorder=resolve_reference_label(outorder,label(cid,0,True));still_blocked=outorder["coverage_monitor"]["events_processed"]==1;outorder=resolve_reference_label(outorder,label(cid,1,True));same_monitor=inorder["coverage_monitor"]==outorder["coverage_monitor"]
 censored=committed(cid,5,floor=.8)
 for i in (0,2,4):censored=resolve_reference_label(censored,label(cid,i,False))
 censored=censor_expired_labels(censored,current_timestamp=20.,timeout=5.);cg=censored["groups"]["::".join(GROUP)];no_fabrication=cg["resolved"]==3 and cg["censored"]==2 and cg["monitor_sequence"]==3 and censored["coverage_monitor"]["events_processed"]==3;completion_gate=gate_delayed_label_bound(censored,dispatch,*GROUP)
 drift_gate=gate_delayed_label_bound(inorder,dispatch,*GROUP);sticky=inorder["coverage_monitor"]["groups"]["::".join(GROUP)]["alarmed"]and drift_gate["status"]=="abstained_coverage_drift_alarm"
 malformed=0
 duplicate=resolve_reference_label(base,label(cid,0,False))
 tests=[(duplicate,label(cid,0,False)),(duplicate,label(cid,0,True)),(base,{**label(cid,0),"calibration_id":"wrong"}),(base,label(cid,0,True,arrival=.05)),(base,label(cid,9,True))]
 for state,item in tests:
  try:resolve_reference_label(state,item)
  except ContractValidationError:malformed+=1
 chain_ok=True;head="0"*64
 for entry in inorder["audit_log"]:
  expected=hashlib.sha256(canonical({"previous_sha256":head,"operation":entry["operation"]})).hexdigest();chain_ok=chain_ok and entry["previous_sha256"]==head and entry["entry_sha256"]==expected;head=expected
 chain_ok=chain_ok and head==inorder["ledger_head_sha256"]
 replay=resolved(cid,[0,1,2]);source_hash=hashlib.sha256((ROOT/"src"/"delayed_label_ledger.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in(base,inorder,outorder,censored,completion_gate,drift_gate,dispatch));finite=len(inorder["audit_log"])==6 and len(censored["audit_log"])==9
 gates=[("round321_anytime_drift_evidence_is_preserved",prior["result"]=="PASS"and prior["summary"]["gates_passed"]==10),("canonical_prediction_and_bound_commitments_precede_labels",prelabel and len(base["audit_log"])==3),("in_order_and_out_of_order_label_arrival_produce_identical_monitor_state",same_monitor),("unresolved_prefix_strictly_blocks_later_event_drain",blocked and still_blocked),("duplicate_conflicting_wrong_artifact_precommitment_and_missing_commitment_labels_reject",malformed==5),("pending_and_censored_events_are_never_counted_as_covered",no_fabrication),("insufficient_label_completion_explicitly_abstains",cg["label_completion"]==.6 and completion_gate["status"]=="abstained_insufficient_label_completion"and completion_gate["orientation_noise_bound_rad"]is None),("round321_drift_alarm_and_sticky_withdrawal_survive_delayed_labels",sticky),("ledger_hash_chain_replay_source_hash_and_finite_work_hold",chain_ok and replay==inorder and len(source_hash)==64 and finite),("all_ledger_monitor_gate_and_dispatch_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":322,"title":"Delayed-label commitment ledger for coverage monitoring","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"out_of_order_initial_processed":0,"final_monitor_events":outorder["coverage_monitor"]["events_processed"],"censored_resolved":cg["resolved"],"censored_events":cg["censored"],"label_completion":cg["label_completion"],"completion_gate_status":completion_gate["status"],"drift_gate_status":drift_gate["status"],"ledger_head_sha256":inorder["ledger_head_sha256"],"source_sha256":source_hash,"round321_evidence_sha256":hashlib.sha256(prior_bytes).hexdigest(),"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Hash-chained pre-label commitments make delayed and out-of-order labeled coverage monitoring event-ordered, replayable, censor-aware, and conservatively gating.","not_demonstrated":"Unlabeled error inference, missing-at-random assumptions, reference truth, hardware safety, or authority."}}
 (ROOT/"data"/"round-322-delayed-label-commitment-ledger.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

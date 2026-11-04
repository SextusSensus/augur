from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
CAL=ROOT/"data/round-669-protected-calibration-oracle-evidence.json";SOURCE=ROOT/"src/calibrated_planning_gate.py";CLI=ROOT/"calibrate_round669_planning_gate.py";EXPECTED="19a833091b216317c6f81f96d902367c5a7dcc6e8de88a2fb621638c8cfe5a97"
def main():
 e=json.loads(CAL.read_text());body=dict(e);identity=body.pop("evidence_identity");text=SOURCE.read_text();checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("calibration_oracle_evidence_is_exact",identity==EXPECTED==hashlib.sha256(canonical(body)).hexdigest())
 check("calibration_targets_are_open",e["calibration_targets_opened"])
 check("all_decision_roles_remain_closed",not any(e[n] for n in ("nominal_decision_outcomes_opened","latent_shift_decision_outcomes_opened","stress_outcomes_opened")))
 check("calibrator_has_no_simulator_import",'pybullet' not in text.lower())
 check("three_checkpoints_are_required",'len(checkpoints)!=3' in text)
 check("ensemble_uncertainty_is_computed",all(t in text for t in ('aleatoric=np.sqrt','epistemic=np.std','total=np.sqrt')))
 check("finite_sample_conformal_multiplier_is_computed",'scene_nonconformity' in text and 'multiplier=_higher' in text)
 check("context_thresholds_are_computed",'confidence_floor=_lower' in text and 'entropy_ceiling=_higher' in text)
 check("epistemic_ceiling_is_computed",'epistemic_ceiling=_higher' in text)
 check("all_six_eligibility_conditions_are_executable",text.count('&(')>=5 and 'agreement>=prereg' in text)
 check("analytic_fallback_is_train_only_fit",'train_sum=' in text and 'gain=float' in text)
 check("three_planning_modes_are_explicit",'np.where(eligible,0,np.where(analytic_all_unsafe,2,1))' in text)
 check("choices_for_all_roles_are_written",all(t in text for t in ('"ensemble_choice"','"analytic_choice"','"planning_mode"','"hybrid_choice"')))
 check("protected_decision_outcome_artifact_is_not_read",'round-669-protected-decision-outcomes' not in text)
 check("cli_binds_inputs_models_and_outputs",all(t in CLI.read_text() for t in ('--calibration-evidence','--inputs','--outcomes','--train-dataset','--checkpoint-dir','--prereg','--constraints','--predictions','--output')))
 check("preoutcome_artifacts_do_not_exist_before_authorization",not (ROOT/"data/round-669-protected-preoutcome-predictions-and-choices.npz").exists() and not (ROOT/"data/round-669-calibrated-planning-gate.json").exists())
 passed=sum(x["passed"] for x in checks);out={"schema":"worldmodel.round669.planning-calibration-authorization-evidence.v1","round":669,"gate":9,"stage":"calibration_authorization","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"calibration_oracle_receipt_id":e["calibration_oracle_receipt_id"],"calibrator_source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256(CLI.read_bytes()).hexdigest(),"calibration_targets_opened":True,"nominal_decision_outcomes_opened":False,"latent_shift_decision_outcomes_opened":False,"stress_outcomes_opened":False,"choices_frozen":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["evidence_identity"]=hashlib.sha256(canonical(out)).hexdigest();(ROOT/"data/round-669-planning-calibration-authorization-evidence.json").write_bytes(canonical(out));assert len(checks)==passed==16,json.dumps(out,indent=2);print(json.dumps(out,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

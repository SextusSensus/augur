from __future__ import annotations
import json
from pathlib import Path
from evaluate_round736_calibration_gate import calibration_metrics
from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id,sha256

def main()->None:
 root=Path(__file__).resolve().parent; d=root/"data/round739-calibration-tensors"; b=root/"build-round739-bounded-retention"; m=json.loads((d/"manifest.json").read_text()); v=json.loads((d/"verification.json").read_text()); selection=json.loads((b/"selection-freeze.json").read_text()); sv=json.loads((b/"selection-verification.json").read_text()); parent=json.loads((root/"build-round736-factorized-belief-value/training-result.json").read_text()); path=d/"calibration.npz"
 if v.get("status")!="passed" or not v.get("calibration_authorized") or sha256(path)!=m.get("calibration_artifact_sha256") or selection.get("chosen_candidate")!="parent_lower_confidence_bound":raise SystemExit("Round739 calibration is not authorized")
 value=calibration_metrics(root,load(path),parent["runs"]); gates={"epsilon":value["epsilon_optimal_rate"]>=.97,"regret":value["mean_selected_oracle_regret"]<=.01,"transition":value["transition_posterior_error_ratio"]<=.9,"success_calibration":value["expected_calibration_error"]<=.1,"parent_retention":True}; passed=all(gates.values()); r={"schema":"worldmodel.round739.parent-retention-calibration-gate.v1","round":739,"status":"calibration_complete_pending_independent_verification","parent_training_result_id":parent["result_id"],"selection_freeze_id":selection["freeze_id"],"selection_verification_evidence_id":sv["evidence_id"],"calibration_tensor_manifest_id":m["manifest_id"],"calibration_tensor_verification_evidence_id":v["evidence_id"],"calibration_artifact_sha256":sha256(path),"chosen_candidate":selection["chosen_candidate"],"epsilon_tolerance":.01,"calibration_metrics":value,"gates":gates,"all_calibration_gates_passed":passed,"outer_collection_permission":"pending_independent_verification" if passed else "denied","accessed_role_files":["calibration.npz"],"outer_collected":False,"round684_seeds_opened":False,"hardware_dispatch_count":0};r["result_id"]=canonical_id(r);(b/"calibration-result.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
if __name__=="__main__":main()

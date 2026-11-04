#!/usr/bin/env python3
"""Gate-8 ordered calibration and single-use final-test lifecycle audit."""
from __future__ import annotations
import argparse, copy, hashlib, json, shutil, sys, tempfile
from pathlib import Path
from typing import Any, Callable
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from src.body_conditioned_evaluation_lifecycle import apply_calibration, build_lifecycle_package, fixture_report, initial_lifecycle, inspect_lifecycle_package, open_final_test, validate_state
from src.contracts import ContractValidationError
SELECTION=ROOT/"packages/round-633-body-conditioned-validation-selection"; CHECKPOINT=ROOT/"packages/round-633-body-conditioned-initial-checkpoint"; PACKAGE=ROOT/"packages/round-633-body-conditioned-evaluation-lifecycle"
def refused(fn:Callable[[],Any])->bool:
    try: fn()
    except ContractValidationError:return True
    return False
def rehash(state):
    state["state_id"]=hashlib.sha256((json.dumps({k:v for k,v in state.items() if k!="state_id"},sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()).hexdigest(); return state
def main()->int:
    ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path);args=ap.parse_args()
    current=inspect_lifecycle_package(PACKAGE,SELECTION,CHECKPOINT); selected=current["selected"]; calibrated=current["calibrated"]; finalized=current["finalized"]; cal=current["calibration_report"]; test=current["test_report"]
    controls={"calibration_before_selection_refused":refused(lambda:apply_calibration({"phase":"none"},cal)),"test_before_calibration_refused":refused(lambda:open_final_test(selected,"0"*64,test)),"wrong_test_token_refused":refused(lambda:open_final_test(calibrated,"0"*64,test)),"calibration_reuse_refused":refused(lambda:apply_calibration(calibrated,cal)),"test_reuse_refused":refused(lambda:open_final_test(finalized,"0"*64,test))}
    for name,field,value in (("calibration_wrong_role_refused","role","test"),("calibration_target_leak_refused","raw_targets",[1]),("test_checkpoint_selection_refused","access",{**test["access"],"checkpoint_selection_allowed":True}),("test_extra_metric_refused","metrics",{**test["metrics"],"loss":0.0})):
        report=copy.deepcopy(cal if name.startswith("calibration") else test);report[field]=value;controls[name]=refused(lambda r=report: apply_calibration(selected,r) if name.startswith("calibration") else open_final_test(calibrated,calibrated["test_open_token"],r))
    for name,field in (("weight_change_refused","model_weights_changed"),("checkpoint_change_refused","checkpoint_changed"),("hyperparameter_change_refused","hyperparameters_changed"),("normalization_change_refused","normalization_changed"),("authority_escalation_refused","physical_execution_authorized")):
        bad=rehash({**copy.deepcopy(calibrated),field:True});controls[name]=refused(lambda b=bad:validate_state(b))
    with tempfile.TemporaryDirectory(dir=ROOT,prefix="round633-lifecycle-") as td:
        t=Path(td);a=build_lifecycle_package(SELECTION,CHECKPOINT,t/"a");b=build_lifecycle_package(SELECTION,CHECKPOINT,t/"b");deterministic=all((t/"a"/p.name).read_bytes()==(t/"b"/p.name).read_bytes()==(PACKAGE/p.name).read_bytes() for p in (t/"a").iterdir());damaged=t/"damaged";shutil.copytree(PACKAGE,damaged);(damaged/"finalized.json").write_text("{}\n");controls["payload_tamper_refused"]=refused(lambda:inspect_lifecycle_package(damaged,SELECTION,CHECKPOINT))
    checks={"selection_precedes_calibration":selected["phase"]=="selected" and calibrated["phase"]=="calibrated","calibration_parameters_only":set(calibrated["calibration_parameters"])=={"temperature","aleatoric_scale"},"selected_checkpoint_immutable":selected["selected_checkpoint_id"]==calibrated["selected_checkpoint_id"]==finalized["selected_checkpoint_id"],"configuration_immutable":all(not finalized[k] for k in ("model_weights_changed","checkpoint_changed","hyperparameters_changed","normalization_changed")),"test_single_use":finalized["phase"]=="finalized" and finalized["test_open_count"]==1 and finalized["test_open_token"] is None,"metric_reports_role_isolated":cal["role"]=="calibration" and test["role"]=="test","no_raw_predictions_or_targets":all(not r["access"][k] for r in (cal,test) for k in ("raw_predictions_returned","raw_targets_returned")),"fixtures_not_actual_evaluation":current["status"]["fixture_only"] and not current["status"]["actual_calibration_performed"] and not current["status"]["actual_final_test_opened"],"no_weights_packaged":not list(PACKAGE.glob("*.safetensors")) and not current["status"]["weights_present"],"zero_training_rows_steps":current["status"]["dataset_rows_consumed_for_training"]==current["status"]["optimizer_steps"]==0,"zero_physical_authority":not finalized["physical_execution_authorized"] and not current["status"]["physical_execution_authorized"],"all_order_authority_and_tamper_attacks_refused":all(controls.values()),"byte_deterministic_package":deterministic,"lineage_bound_to_selection":selected["selection_id"]==json.loads((SELECTION/"selection.json").read_text())["selection_id"],"final_report_cannot_change_selection":finalized["selected_checkpoint_id"]==selected["selected_checkpoint_id"]}
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round633.calibration-final-test-lifecycle-evidence.v1","status":"pass","seal_gate":8,"seal_gate_closed":True,"final_state_id":finalized["state_id"],"selection_id":selected["selection_id"],"controls":controls,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"actual_calibration_performed":False,"actual_final_test_opened":False,"dataset_rows_consumed_for_training":0,"optimizer_steps":0,"physical_execution_authorized":False};result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered)
    else:print(rendered,end="")
    return 0
if __name__=="__main__":raise SystemExit(main())

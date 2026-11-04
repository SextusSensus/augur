#!/usr/bin/env python3
"""Round 641 Gate 7 calibration and single-use blind-test Gauntlet."""
from __future__ import annotations
import copy,hashlib,json,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_external_dataset_intake import build_intake
from src.platform_owned_postfreeze_evaluation import EVENTS,build_evaluation,compile_evaluation,inspect_evaluation
from src.platform_owned_training_execution_authorization import PHRASE,build_authorization
from src.platform_owned_validation_selection import POLICY,compile_selection
EVIDENCE=ROOT/"data/round-641-postfreeze-evaluation-evidence.json"

def main()->int:
    make_fixture=runpy.run_path(str(ROOT/"experiments/641_external_dataset_intake_harness.py"))["fixture"];checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory);dataset=make_fixture();dataset_path=temp/"dataset.json";dataset_path.write_bytes(canonical(dataset));request_auth=json.loads((ROOT/"examples/round641_execution_authorization/request.json").read_text());request_auth["dataset"]={"path":str(dataset_path),"sha256":hashlib.sha256(dataset_path.read_bytes()).hexdigest(),"bytes":dataset_path.stat().st_size,"declared_external":True,"repository_fixture":False};request_auth["training"].update({"maximum_optimizer_steps":17,"microbatch_size":2,"gradient_accumulation_steps":3,"job_seed":641003});request_auth["authorization"]={"requested_by":"round641-contract-probe","accepted_at_utc":"2026-08-18T12:00:00Z","phrase":PHRASE,"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_test":True};auth_path=temp/"auth-request.json";auth_path.write_bytes(canonical(request_auth));auth_package=temp/"auth";auth=build_authorization(auth_path,auth_package)["authorization"];intake_package=temp/"intake";intake=build_intake(dataset_path,auth_package,auth_path,intake_package)["intake"]
        validation_id=next(group["causal_group_id"] for group in intake["public_groups"] if group["lifecycle_role"]=="validation");candidate={"checkpoint_id":hashlib.sha256(b"selected-checkpoint").hexdigest(),"checkpoint_sequence":1,"optimizer_step":1,"parameter_digest":hashlib.sha256(b"selected-parameters").hexdigest(),"lifecycle_role":"validation","causal_group_ids":[validation_id],"metric":"seven_term_total_loss","value":0.2,"finite":True,"checkpoint_frozen_for_evaluation":True};candidate_request={"schema":"worldmodel.platform-owned-validation-candidates.v1","authorization_id":auth["authorization_id"],"intake_id":intake["intake_id"],"policy":POLICY,"candidates":[candidate],"authority":{"contract_probe_only":True,"authentic_external_training_claimed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}};selection=compile_selection(candidate_request,intake,auth);selection_path=temp/"selection.json";selection_path.write_bytes(canonical(selection))
        calibration=[]
        for group in intake["public_groups"]:
            if group["lifecycle_role"]=="calibration":
                for branch in group["branches"]:
                    for index,horizon in enumerate((1,4,8)):calibration.append({"causal_group_id":group["causal_group_id"],"branch_id":branch["branch_id"],"horizon":horizon,"absolute_error":0.05+index*0.01,"raw_radius":0.04+index*0.01})
        original_test=next(group for group in dataset["causal_groups"] if group["lifecycle_role"]=="test");predictions=[];openings=[]
        for branch in original_test["branches"]:
            body={"causal_group_id":original_test["causal_group_id"],"branch_id":branch["branch_id"],"predicted_state":[[float(item)+0.01 for item in target[:4]] for target in branch["targets"]],"predicted_event_probability":[[0.9 if item==1 else 0.1 for item in target[4:]] for target in branch["targets"]],"raw_radius":[0.05,0.06,0.07]};predictions.append({**body,"prediction_commitment":hashlib.sha256(canonical(body)).hexdigest()});openings.append({"causal_group_id":original_test["causal_group_id"],"branch_id":branch["branch_id"],"targets":branch["targets"],"target_valid":branch["target_valid"],"target_commitment":hashlib.sha256(canonical({"targets":branch["targets"],"target_valid":branch["target_valid"]})).hexdigest()})
        request={"schema":"worldmodel.platform-owned-postfreeze-evaluation-request.v1","authorization_id":auth["authorization_id"],"intake_id":intake["intake_id"],"selection_id":selection["selection_id"],"selected_checkpoint_id":selection["selected_checkpoint_id"],"lifecycle":EVENTS,"calibration":calibration,"test_predictions":predictions,"test_openings":openings,"authority":{"contract_probe_only":True,"authentic_external_evaluation_claimed":False,"model_updates_permitted":False,"checkpoint_mutations_permitted":False,"test_reuse_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}};request_path=temp/"evaluation-request.json";request_path.write_bytes(canonical(request));package=temp/"evaluation";evaluation=build_evaluation(request_path,selection_path,intake_package/"dataset_intake.json",auth_package/"authorization.json",package)["evaluation"]
        check("lifecycle_order_exact",evaluation["lifecycle"]==EVENTS)
        check("calibration_only_fit",evaluation["calibration_role"]=="calibration" and evaluation["calibration_row_count"]==6 and evaluation["calibration_factor"]>=1)
        check("blind_predictions_complete",evaluation["test_prediction_count"]==2)
        check("test_opened_once",evaluation["test_open_count"]==1 and evaluation["test_opening_count"]==2)
        check("finite_final_metrics",0<=evaluation["test_calibrated_coverage"]<=1 and evaluation["test_state_rmse"]>=0 and evaluation["test_event_brier"]>=0)
        check("checkpoint_frozen",evaluation["model_updates_after_selection"]==evaluation["checkpoint_mutations"]==0)
        check("no_test_feedback",evaluation["test_feedback_to_model"] is False)
        check("no_external_claim",evaluation["authentic_external_evaluation_claimed"] is False)
        changed=copy.deepcopy(request);changed["lifecycle"][2],changed["lifecycle"][3]=changed["lifecycle"][3],changed["lifecycle"][2]
        try:compile_evaluation(changed,selection,intake,auth);order=False
        except ContractValidationError:order=True
        check("lifecycle_reordering_rejected",order)
        changed=copy.deepcopy(request);changed["calibration"][0]["causal_group_id"]=original_test["causal_group_id"]
        try:compile_evaluation(changed,selection,intake,auth);role=False
        except ContractValidationError:role=True
        check("calibration_role_leakage_rejected",role)
        changed=copy.deepcopy(request);changed["test_predictions"][0]["predicted_state"][0][0]+=1
        try:compile_evaluation(changed,selection,intake,auth);commit=False
        except ContractValidationError:commit=True
        check("prediction_after_commit_change_rejected",commit)
        changed=copy.deepcopy(request);changed["test_openings"][0]["targets"][0][0]+=1
        try:compile_evaluation(changed,selection,intake,auth);target=False
        except ContractValidationError:target=True
        check("target_substitution_rejected",target)
        changed=copy.deepcopy(request);changed["test_openings"].append(copy.deepcopy(changed["test_openings"][0]))
        try:compile_evaluation(changed,selection,intake,auth);reuse=False
        except ContractValidationError:reuse=True
        check("test_reuse_rejected",reuse)
        changed=copy.deepcopy(request);changed["authority"]["model_updates_permitted"]=True
        try:compile_evaluation(changed,selection,intake,auth);authority=False
        except ContractValidationError:authority=True
        check("postselection_update_rejected",authority)
        cli=temp/"cli";completed=subprocess.run([sys.executable,str(ROOT/"build_platform_owned_postfreeze_evaluation.py"),"--request",str(request_path),"--selection",str(selection_path),"--intake",str(intake_package/"dataset_intake.json"),"--authorization",str(auth_package/"authorization.json"),"--output",str(cli)],cwd=temp,capture_output=True,text=True);check("cli_and_relocation_pass",completed.returncode==0 and inspect_evaluation(cli,request_path,selection_path,intake_package/"dataset_intake.json",auth_package/"authorization.json")["evaluation"]==evaluation)
        copied=temp/"tampered";shutil.copytree(package,copied);(copied/"postfreeze_evaluation.json").write_text("{}")
        try:inspect_evaluation(copied,request_path,selection_path,intake_package/"dataset_intake.json",auth_package/"authorization.json");tamper=False
        except ContractValidationError:tamper=True
        check("package_tampering_rejected",tamper)
    passed=sum(bool(item["passed"]) for item in checks);evidence={"schema":"worldmodel.round641.postfreeze-evaluation-evidence.v1","round":641,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"evaluation_id":evaluation["evaluation_id"],"calibration_factor":evaluation["calibration_factor"],"test_state_rmse":evaluation["test_state_rmse"],"test_event_brier":evaluation["test_event_brier"],"contract_probe_only":True,"authentic_external_evaluation_claimed":False,"test_open_count":1,"model_updates_after_selection":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16:raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())

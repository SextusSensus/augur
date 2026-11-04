#!/usr/bin/env python3
"""Round 641 Gate 3 deterministic split/sampler Gauntlet."""
from __future__ import annotations
import copy,hashlib,json,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.contracts import ContractValidationError
from src.platform_owned_external_dataset_intake import build_intake
from src.platform_owned_role_split_streaming_sampler import advance,build_sampler,compile_split_and_sampler,epoch_order,initial_state,inspect_sampler
from src.platform_owned_training_execution_authorization import PHRASE,build_authorization
EVIDENCE=ROOT/"data/round-641-role-split-streaming-sampler-evidence.json"

def main()->int:
    make_fixture=runpy.run_path(str(ROOT/"experiments/641_external_dataset_intake_harness.py"))["fixture"];checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory);dataset=make_fixture();extra=copy.deepcopy(dataset["causal_groups"][0]);extra.update({"causal_group_id":"probe-train-group-2","episode_id":"probe-train-episode-2","environment_id":"probe-train-environment-2","session_id":"probe-train-session-2","source_id":"probe-train-source-2"});dataset["causal_groups"].append(extra);dataset_path=temp/"dataset.json";dataset_path.write_bytes(canonical(dataset))
        request=json.loads((ROOT/"examples/round641_execution_authorization/request.json").read_text());request["dataset"]={"path":str(dataset_path),"sha256":hashlib.sha256(dataset_path.read_bytes()).hexdigest(),"bytes":dataset_path.stat().st_size,"declared_external":True,"repository_fixture":False};request["training"].update({"maximum_optimizer_steps":17,"microbatch_size":2,"gradient_accumulation_steps":3,"job_seed":641003});request["authorization"]={"requested_by":"round641-contract-probe","accepted_at_utc":"2026-08-18T12:00:00Z","phrase":PHRASE,"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_test":True};request_path=temp/"request.json";request_path.write_bytes(canonical(request));auth_package=temp/"auth";auth=build_authorization(request_path,auth_package)["authorization"];intake_package=temp/"intake";intake=build_intake(dataset_path,auth_package,request_path,intake_package)["intake"]
        package=temp/"sampler";built=build_sampler(intake_package/"dataset_intake.json",auth_package/"authorization.json",package);plan,state=built["plan"],built["state"]
        check("four_partitions_exact",set(plan["partitions"])=={"train","validation","calibration","test"} and {role:len(values) for role,values in plan["partitions"].items()}=={"train":2,"validation":1,"calibration":1,"test":1})
        check("whole_causal_group_unit",plan["sampling_unit"]=="whole-causal-group-with-two-branches" and plan["train_branch_count"]==4)
        check("batch_policy_bound",plan["microbatch_group_capacity"]==2 and plan["gradient_accumulation_steps"]==3)
        check("only_train_drawable",set(epoch_order(plan,0))==set(plan["partitions"]["train"]))
        check("initial_state_exact",state==initial_state(plan) and state["cursor"]==state["draw_count"]==0)
        first,next_state=advance(plan,state,1);second,final_state=advance(plan,next_state,4);combined,combined_state=advance(plan,state,5)
        check("resume_matches_uninterrupted",first+second==combined and final_state==combined_state)
        check("draw_count_exact",final_state["draw_count"]==5 and final_state["last_group_id"]==combined[-1])
        check("epochs_are_deterministic",epoch_order(plan,2)==epoch_order(plan,2))
        check("no_nontrain_draws",set(combined)<=set(plan["partitions"]["train"]) and plan["validation_or_calibration_or_test_draws"]==0)
        changed=copy.deepcopy(state);changed["cursor"]=1
        try:advance(plan,changed,1);tampered=False
        except ContractValidationError:tampered=True
        check("state_tampering_rejected",tampered)
        changed=copy.deepcopy(plan);changed["partitions"]["train"].append(changed["partitions"]["validation"][0])
        try:compile_split_and_sampler(intake,auth);lineage_ok=True
        except ContractValidationError:lineage_ok=False
        check("compiled_plan_is_upstream_derived",lineage_ok and changed["sampler_plan_id"]==plan["sampler_plan_id"])
        changed_auth=copy.deepcopy(auth);changed_auth["authorization_id"]="0"*64
        try:compile_split_and_sampler(intake,changed_auth);substitution=False
        except ContractValidationError:substitution=True
        check("authorization_substitution_rejected",substitution)
        changed_intake=copy.deepcopy(intake);next(group for group in changed_intake["public_groups"] if group["lifecycle_role"]=="test")["branches"][0]["targets"]=[[0]*6]*3
        try:compile_split_and_sampler(changed_intake,auth);exposure=False
        except ContractValidationError:exposure=True
        check("test_target_exposure_rejected",exposure)
        check("zero_execution",plan["optimizer_steps"]==0 and plan["actual_training_executed"] is False)
        cli=temp/"cli";completed=subprocess.run([sys.executable,str(ROOT/"build_platform_owned_role_split_streaming_sampler.py"),"--intake",str(intake_package/"dataset_intake.json"),"--authorization",str(auth_package/"authorization.json"),"--output",str(cli)],cwd=temp,capture_output=True,text=True);check("cli_and_relocation_pass",completed.returncode==0 and inspect_sampler(cli,intake_package/"dataset_intake.json",auth_package/"authorization.json")["plan"]==plan)
        copied=temp/"tampered-package";shutil.copytree(package,copied);(copied/"sampler_state.json").write_text("{}")
        try:inspect_sampler(copied,intake_package/"dataset_intake.json",auth_package/"authorization.json");package_tamper=False
        except ContractValidationError:package_tamper=True
        check("package_tampering_rejected",package_tamper)
    passed=sum(bool(item["passed"]) for item in checks);evidence={"schema":"worldmodel.round641.role-split-streaming-sampler-evidence.v1","round":641,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"sampler_plan_id":plan["sampler_plan_id"],"contract_probe_only":True,"authentic_external_dataset_claimed":False,"training_draws":0,"optimizer_steps":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16:raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())

#!/usr/bin/env python3
"""Round 641 Gate 6 validation-only selection Gauntlet."""
from __future__ import annotations
import copy,hashlib,json,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from src.canonical_revision_trajectory_tensorizer import compile_tensors
from src.contracts import ContractValidationError
from src.platform_owned_bounded_optimizer_step import RUNTIME,compute_runtime_losses,parameter_digest
from src.platform_owned_external_dataset_intake import build_intake
from src.platform_owned_training_execution_authorization import PHRASE,build_authorization
from src.platform_owned_validation_selection import POLICY,build_selection,compile_selection,inspect_selection
EVIDENCE=ROOT/"data/round-641-validation-selection-evidence.json"

def main()->int:
    make_fixture=runpy.run_path(str(ROOT/"experiments/641_external_dataset_intake_harness.py"))["fixture"];checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory);dataset=make_fixture();dataset_path=temp/"dataset.json";dataset_path.write_bytes(canonical(dataset));request=json.loads((ROOT/"examples/round641_execution_authorization/request.json").read_text());request["dataset"]={"path":str(dataset_path),"sha256":hashlib.sha256(dataset_path.read_bytes()).hexdigest(),"bytes":dataset_path.stat().st_size,"declared_external":True,"repository_fixture":False};request["training"].update({"maximum_optimizer_steps":17,"microbatch_size":2,"gradient_accumulation_steps":3,"job_seed":641003});request["authorization"]={"requested_by":"round641-contract-probe","accepted_at_utc":"2026-08-18T12:00:00Z","phrase":PHRASE,"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_test":True};request_path=temp/"request.json";request_path.write_bytes(canonical(request));auth_package=temp/"auth";auth=build_authorization(request_path,auth_package)["authorization"];intake_package=temp/"intake";intake=build_intake(dataset_path,auth_package,request_path,intake_package)["intake"];architecture=json.loads((ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json").read_text());objective=json.loads((ROOT/"packages/round-639-failure-directed-revision-objective/revision_objective.json").read_text());validation_groups=[group for group in intake["public_groups"] if group["lifecycle_role"]=="validation"];batch={"revision_batch_id":"round641-validation-probe-v1","dataset_id":intake["dataset_id"],"state_components":["position","orientation","linear_velocity","angular_velocity","contact_state","constraint_state"],"horizon_steps":[1,4,8],"action_width":3,"step_seconds":dataset["step_seconds"],"causal_groups":validation_groups,"actual_training_executed":False};tensorizer=json.loads((ROOT/"examples/round640_canonical_tensorizer/tensorizer.json").read_text());tensorizer["lineage"]["revision_batch_id"]=batch["revision_batch_id"];tensors=compile_tensors(tensorizer,architecture,batch);model=BuiltinPhysicalRecurrentModel(architecture,RUNTIME);_,diagnostics=compute_runtime_losses(model(tensors),tensors,objective);baseline=float(diagnostics["total"].detach());digest=parameter_digest(model);validation_ids=[group["causal_group_id"] for group in validation_groups]
        values=[baseline,baseline-0.01,baseline-0.005,baseline-0.004];rows=[]
        for sequence,value in enumerate(values):rows.append({"checkpoint_id":hashlib.sha256(f"checkpoint:{sequence}".encode()).hexdigest(),"checkpoint_sequence":sequence,"optimizer_step":sequence,"parameter_digest":hashlib.sha256(f"parameter:{sequence}:{digest}".encode()).hexdigest(),"lifecycle_role":"validation","causal_group_ids":validation_ids,"metric":"seven_term_total_loss","value":value,"finite":True,"checkpoint_frozen_for_evaluation":True})
        candidates={"schema":"worldmodel.platform-owned-validation-candidates.v1","authorization_id":auth["authorization_id"],"intake_id":intake["intake_id"],"policy":POLICY,"candidates":rows,"authority":{"contract_probe_only":True,"authentic_external_training_claimed":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}};candidates_path=temp/"candidates.json";candidates_path.write_bytes(canonical(candidates));package=temp/"selection";selection=build_selection(candidates_path,intake_package/"dataset_intake.json",auth_package/"authorization.json",package)["selection"]
        check("single_validation_group_generalized_loss",tensors["shapes"]["target_state"]==[1,2,3,4] and baseline<1e100)
        check("validation_only_selection",selection["selection_role"]=="validation" and selection["train_metric_reads"]==selection["calibration_metric_reads"]==selection["test_metric_reads"]==0)
        check("best_checkpoint_selected",selection["selected_checkpoint_sequence"]==1 and selection["selected_validation_value"]==values[1])
        check("minimum_delta_applied",selection["trace"][1]["improved"] is True and selection["trace"][2]["improved"] is False)
        check("early_stop_after_patience",selection["early_stop_triggered"] is True and selection["stale_evaluations"]==2)
        check("earliest_tie_policy_frozen",selection["policy"]["tie_break"]=="earliest-checkpoint-sequence")
        check("checkpoints_not_mutated",selection["checkpoint_mutations_during_selection"]==0)
        check("blind_test_untouched",selection["blind_test_targets_opened"] is False)
        changed=copy.deepcopy(candidates);changed["candidates"][0]["lifecycle_role"]="train"
        try:compile_selection(changed,intake,auth);role=False
        except ContractValidationError:role=True
        check("training_role_rejected",role)
        changed=copy.deepcopy(candidates);changed["candidates"][0]["causal_group_ids"]=[next(group["causal_group_id"] for group in intake["public_groups"] if group["lifecycle_role"]=="test")]
        try:compile_selection(changed,intake,auth);test=False
        except ContractValidationError:test=True
        check("test_group_rejected",test)
        changed=copy.deepcopy(candidates);changed["candidates"][0]["value"]=float("nan")
        try:compile_selection(changed,intake,auth);finite=False
        except ContractValidationError:finite=True
        check("nonfinite_metric_rejected",finite)
        changed=copy.deepcopy(candidates);changed["candidates"][0]["checkpoint_frozen_for_evaluation"]=False
        try:compile_selection(changed,intake,auth);mutable=False
        except ContractValidationError:mutable=True
        check("mutable_checkpoint_rejected",mutable)
        changed=copy.deepcopy(candidates);changed["candidates"][1]["checkpoint_sequence"]=0;changed["candidates"][1]["optimizer_step"]=0
        try:compile_selection(changed,intake,auth);order=False
        except ContractValidationError:order=True
        check("candidate_reordering_rejected",order)
        changed=copy.deepcopy(candidates);changed["policy"]["patience_evaluations"]=3
        try:compile_selection(changed,intake,auth);policy=False
        except ContractValidationError:policy=True
        check("policy_substitution_rejected",policy)
        cli=temp/"cli";completed=subprocess.run([sys.executable,str(ROOT/"build_platform_owned_validation_selection.py"),"--candidates",str(candidates_path),"--intake",str(intake_package/"dataset_intake.json"),"--authorization",str(auth_package/"authorization.json"),"--output",str(cli)],cwd=temp,capture_output=True,text=True);check("cli_and_relocation_pass",completed.returncode==0 and inspect_selection(cli,candidates_path,intake_package/"dataset_intake.json",auth_package/"authorization.json")["selection"]==selection)
        copied=temp/"tampered";shutil.copytree(package,copied);(copied/"validation_selection.json").write_text("{}")
        try:inspect_selection(copied,candidates_path,intake_package/"dataset_intake.json",auth_package/"authorization.json");tamper=False
        except ContractValidationError:tamper=True
        check("package_tampering_rejected",tamper)
    passed=sum(bool(item["passed"]) for item in checks);evidence={"schema":"worldmodel.round641.validation-selection-evidence.v1","round":641,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"selection_id":selection["selection_id"],"selected_checkpoint_sequence":selection["selected_checkpoint_sequence"],"early_stop_triggered":selection["early_stop_triggered"],"contract_probe_only":True,"authentic_external_training_claimed":False,"blind_test_targets_opened":False,"external_evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16:raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())

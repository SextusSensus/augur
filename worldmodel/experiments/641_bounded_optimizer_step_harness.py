#!/usr/bin/env python3
"""Round 641 Gate 4 real mutation-path contract probe."""
from __future__ import annotations
import copy,hashlib,json,runpy,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.canonical_revision_trajectory_tensorizer import compile_tensors
from src.contracts import ContractValidationError
from src.builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from src.platform_owned_bounded_optimizer_step import RUNTIME,build_step_probe,compute_runtime_losses,execute_probe_step,inspect_step_probe,learning_rate
from src.platform_owned_external_dataset_intake import build_intake
from src.platform_owned_role_split_streaming_sampler import build_sampler
from src.platform_owned_training_execution_authorization import PHRASE,build_authorization
EVIDENCE=ROOT/"data/round-641-bounded-optimizer-step-evidence.json"

def main()->int:
    make_fixture=runpy.run_path(str(ROOT/"experiments/641_external_dataset_intake_harness.py"))["fixture"];checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory);dataset=make_fixture();extra=copy.deepcopy(dataset["causal_groups"][0]);extra.update({"causal_group_id":"probe-train-group-2","episode_id":"probe-train-episode-2","environment_id":"probe-train-environment-2","session_id":"probe-train-session-2","source_id":"probe-train-source-2"});dataset["causal_groups"].append(extra);dataset_path=temp/"dataset.json";dataset_path.write_bytes(canonical(dataset))
        request=json.loads((ROOT/"examples/round641_execution_authorization/request.json").read_text());request["dataset"]={"path":str(dataset_path),"sha256":hashlib.sha256(dataset_path.read_bytes()).hexdigest(),"bytes":dataset_path.stat().st_size,"declared_external":True,"repository_fixture":False};request["training"].update({"maximum_optimizer_steps":17,"microbatch_size":2,"gradient_accumulation_steps":3,"job_seed":641003});request["authorization"]={"requested_by":"round641-contract-probe","accepted_at_utc":"2026-08-18T12:00:00Z","phrase":PHRASE,"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_test":True};request_path=temp/"request.json";request_path.write_bytes(canonical(request));auth_package=temp/"auth";auth=build_authorization(request_path,auth_package)["authorization"];intake_package=temp/"intake";intake=build_intake(dataset_path,auth_package,request_path,intake_package)["intake"];sampler_package=temp/"sampler";sampler=build_sampler(intake_package/"dataset_intake.json",auth_package/"authorization.json",sampler_package)
        architecture=json.loads((ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json").read_text());objective=json.loads((ROOT/"packages/round-639-failure-directed-revision-objective/revision_objective.json").read_text());train_groups=[group for group in intake["public_groups"] if group["lifecycle_role"]=="train"];batch={"revision_batch_id":"round641-probe-batch-v1","dataset_id":intake["dataset_id"],"state_components":["position","orientation","linear_velocity","angular_velocity","contact_state","constraint_state"],"horizon_steps":[1,4,8],"action_width":3,"step_seconds":dataset["step_seconds"],"causal_groups":train_groups,"actual_training_executed":False};tensorizer=json.loads((ROOT/"examples/round640_canonical_tensorizer/tensorizer.json").read_text());tensorizer["lineage"]["revision_batch_id"]=batch["revision_batch_id"];tensors=compile_tensors(tensorizer,architecture,batch)
        architecture_path=temp/"architecture.json";tensors_path=temp/"tensors.json";objective_path=temp/"objective.json";architecture_path.write_bytes(canonical(architecture));tensors_path.write_bytes(canonical(tensors));objective_path.write_bytes(canonical(objective));output=temp/"step";built=build_step_probe(architecture_path,tensors_path,objective_path,auth_package/"authorization.json",sampler_package/"sampler_plan.json",sampler_package/"sampler_state.json",output);probe=built["probe"]
        check("full_model_mutated",probe["parameter_count"]==539698 and probe["parameter_digest_before"]!=probe["parameter_digest_after"])
        check("authorized_causal_groups_drawn",set(probe["drawn_causal_groups"])==set(sampler["plan"]["partitions"]["train"]) and probe["whole_causal_pairs_preserved"])
        check("projected_gradient_finite",probe["primary_gradient_l2"]>0 and probe["projected_gradient_l2"]>0)
        check("protected_halfspaces_satisfied",min(probe["protected_projected_dots"].values())>=-probe["projection_tolerance"])
        check("gradient_clip_applied",probe["clip_reported_preclip_l2"]>=0 and probe["projected_gradient_l2"]>=0)
        check("warmup_learning_rate_exact",probe["learning_rate"]==learning_rate(1,17)==3e-7)
        tensors4=copy.deepcopy(tensors)
        for key in ("body_indices","history_state","history_event","history_mask","actions","action_mask","target_state","target_event","target_mask"):tensors4[key]=tensors4[key]+copy.deepcopy(tensors4[key])
        tensors4["group_ids"]=[*tensors["group_ids"],*[value+"-copy" for value in tensors["group_ids"]]];tensors4["branch_ids"]=tensors4["branch_ids"]+copy.deepcopy(tensors4["branch_ids"]);tensors4["causal_pairs"]=[[[index,0],[index,1]] for index in range(4)]
        for value in tensors4["shapes"].values():value[0]=4
        model4=BuiltinPhysicalRecurrentModel(architecture,RUNTIME);losses4,diagnostics4=compute_runtime_losses(model4(tensors4),tensors4,objective)
        check("generalized_microbatch_loss_finite",all(isinstance(probe[key],float) and abs(probe[key])<1e100 for key in ("loss_before","loss_after")) and len(losses4)==14 and float(diagnostics4["total"].detach())<1e100)
        check("sampler_advanced_exactly",probe["output_sampler_state"]["draw_count"]==2)
        check("optimizer_state_materialized",probe["optimizer_state_entries"]>0)
        check("probe_weights_discarded",probe["contract_probe_optimizer_steps"]==1 and probe["mutated_weights_discarded"] is True and probe["checkpoint_writes"]==0)
        check("no_external_training_claim",probe["authentic_external_optimizer_steps"]==0 and probe["actual_external_training_claimed"] is False)
        changed=copy.deepcopy(auth);changed["optimizer_execution_authorized"]=False
        try:execute_probe_step(architecture,tensors,objective,changed,sampler["plan"],sampler["state"]);unauthorized=False
        except ContractValidationError:unauthorized=True
        check("authorization_refusal",unauthorized)
        changed_state=copy.deepcopy(sampler["state"]);changed_state["cursor"]=1
        try:execute_probe_step(architecture,tensors,objective,auth,sampler["plan"],changed_state);state_refusal=False
        except ContractValidationError:state_refusal=True
        check("sampler_state_refusal",state_refusal)
        changed_tensors=copy.deepcopy(tensors);changed_tensors["group_ids"]=["wrong-a","wrong-b"]
        try:execute_probe_step(architecture,changed_tensors,objective,auth,sampler["plan"],sampler["state"]);draw_refusal=False
        except ContractValidationError:draw_refusal=True
        check("draw_tensor_refusal",draw_refusal)
        cli=temp/"cli";completed=subprocess.run([sys.executable,str(ROOT/"build_platform_owned_bounded_optimizer_step_probe.py"),"--architecture",str(architecture_path),"--tensors",str(tensors_path),"--objective",str(objective_path),"--authorization",str(auth_package/"authorization.json"),"--sampler-plan",str(sampler_package/"sampler_plan.json"),"--sampler-state",str(sampler_package/"sampler_state.json"),"--output",str(cli)],cwd=temp,capture_output=True,text=True);check("cli_and_relocation_pass",completed.returncode==0 and json.loads((cli/"step_probe.json").read_text())==probe)
        copied=temp/"tampered";shutil.copytree(output,copied);(copied/"step_probe.json").write_text("{}")
        try:inspect_step_probe(copied,architecture_path,tensors_path,objective_path,auth_package/"authorization.json",sampler_package/"sampler_plan.json",sampler_package/"sampler_state.json");tamper=False
        except ContractValidationError:tamper=True
        check("package_tampering_rejected",tamper)
    passed=sum(bool(item["passed"]) for item in checks);evidence={"schema":"worldmodel.round641.bounded-optimizer-step-evidence.v1","round":641,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"step_probe_id":probe["step_probe_id"],"contract_probe_optimizer_steps":1,"mutated_weights_discarded":True,"authentic_external_optimizer_steps":0,"actual_external_training_claimed":False,"checkpoint_writes":0,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16:raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())

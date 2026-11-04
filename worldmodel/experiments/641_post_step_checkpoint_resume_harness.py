#!/usr/bin/env python3
"""Round 641 Gate 5 atomic checkpoint and exact resume Gauntlet."""
from __future__ import annotations
import copy,hashlib,json,runpy,shutil,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_causal_episode_manifest import canonical
from src.canonical_revision_trajectory_tensorizer import compile_tensors
from src.contracts import ContractValidationError
from src.platform_owned_bounded_optimizer_step import parameter_digest,perform_step
from src.platform_owned_external_dataset_intake import build_intake
from src.platform_owned_post_step_checkpoint import INITIAL_CHECKPOINT_ID,build_checkpoint,inspect_checkpoint,optimizer_digest
from src.platform_owned_role_split_streaming_sampler import build_sampler
from src.platform_owned_training_execution_authorization import PHRASE,build_authorization
EVIDENCE=ROOT/"data/round-641-post-step-checkpoint-resume-evidence.json"
PACKAGE=ROOT/"packages/round-641-post-step-checkpoint"

def main()->int:
    make_fixture=runpy.run_path(str(ROOT/"experiments/641_external_dataset_intake_harness.py"))["fixture"];checks=[]
    def check(name,passed):checks.append({"name":name,"passed":bool(passed)})
    with tempfile.TemporaryDirectory() as directory:
        temp=Path(directory);dataset=make_fixture();extra=copy.deepcopy(dataset["causal_groups"][0]);extra.update({"causal_group_id":"probe-train-group-2","episode_id":"probe-train-episode-2","environment_id":"probe-train-environment-2","session_id":"probe-train-session-2","source_id":"probe-train-source-2"});dataset["causal_groups"].append(extra);dataset_path=temp/"dataset.json";dataset_path.write_bytes(canonical(dataset));request=json.loads((ROOT/"examples/round641_execution_authorization/request.json").read_text());request["dataset"]={"path":str(dataset_path),"sha256":hashlib.sha256(dataset_path.read_bytes()).hexdigest(),"bytes":dataset_path.stat().st_size,"declared_external":True,"repository_fixture":False};request["training"].update({"maximum_optimizer_steps":17,"microbatch_size":2,"gradient_accumulation_steps":3,"job_seed":641003});request["authorization"]={"requested_by":"round641-contract-probe","accepted_at_utc":"2026-08-18T12:00:00Z","phrase":PHRASE,"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_test":True};request_path=temp/"request.json";request_path.write_bytes(canonical(request));auth_package=temp/"auth";auth=build_authorization(request_path,auth_package)["authorization"];intake_package=temp/"intake";intake=build_intake(dataset_path,auth_package,request_path,intake_package)["intake"];sampler_package=temp/"sampler";sampler=build_sampler(intake_package/"dataset_intake.json",auth_package/"authorization.json",sampler_package);architecture=json.loads((ROOT/"packages/round-640-builtin-physical-recurrent-architecture/builtin_architecture.json").read_text());objective=json.loads((ROOT/"packages/round-639-failure-directed-revision-objective/revision_objective.json").read_text());train_groups=[group for group in intake["public_groups"] if group["lifecycle_role"]=="train"];batch={"revision_batch_id":"round641-probe-batch-v1","dataset_id":intake["dataset_id"],"state_components":["position","orientation","linear_velocity","angular_velocity","contact_state","constraint_state"],"horizon_steps":[1,4,8],"action_width":3,"step_seconds":dataset["step_seconds"],"causal_groups":train_groups,"actual_training_executed":False};tensorizer=json.loads((ROOT/"examples/round640_canonical_tensorizer/tensorizer.json").read_text());tensorizer["lineage"]["revision_batch_id"]=batch["revision_batch_id"];tensors=compile_tensors(tensorizer,architecture,batch)
        first_a,model_a,opt_a=perform_step(architecture,tensors,objective,auth,sampler["plan"],sampler["state"],1,persist_mutation=True);second_a,model_a,opt_a=perform_step(architecture,tensors,objective,auth,sampler["plan"],first_a["output_sampler_state"],2,model_a,opt_a,True);final_model_a=parameter_digest(model_a);final_opt_a=optimizer_digest(model_a,opt_a)
        first_b,model_b,opt_b=perform_step(architecture,tensors,objective,auth,sampler["plan"],sampler["state"],1,persist_mutation=True);checkpoint=PACKAGE;restored=build_checkpoint(model_b,opt_b,first_b,architecture,auth,sampler["plan"],checkpoint);restored_optimizer_digest=optimizer_digest(restored["model"],restored["optimizer"]);second_b,model_b,opt_b=perform_step(architecture,tensors,objective,auth,sampler["plan"],restored["sampler_state"],2,restored["model"],restored["optimizer"],True);final_model_b=parameter_digest(model_b);final_opt_b=optimizer_digest(model_b,opt_b);metadata=restored["metadata"]
        check("atomic_nonexecutable_payloads",set(path.name for path in checkpoint.iterdir())=={"model.safetensors","optimizer.safetensors","optimizer.json","sampler.json","rng.json","checkpoint.json","artifact_manifest.json"})
        check("sequence_and_parent_exact",metadata["checkpoint_sequence"]==metadata["optimizer_step"]==1 and metadata["parent_checkpoint_id"]==INITIAL_CHECKPOINT_ID)
        check("model_restore_exact",metadata["parameter_digest"]==first_b["parameter_digest_after"] and restored["resume_exact"])
        check("optimizer_restore_exact",metadata["optimizer_digest"]==restored_optimizer_digest)
        check("sampler_restore_exact",restored["sampler_state"]==first_b["output_sampler_state"])
        check("uninterrupted_resumed_model_equal",final_model_a==final_model_b)
        check("uninterrupted_resumed_optimizer_equal",final_opt_a==final_opt_b)
        check("uninterrupted_resumed_sampler_equal",second_a["output_sampler_state"]==second_b["output_sampler_state"])
        check("uninterrupted_resumed_losses_equal",second_a["loss_before"]==second_b["loss_before"] and second_a["loss_after"]==second_b["loss_after"])
        check("scheduler_position_exact",second_b["optimizer_step_index"]==2 and second_b["learning_rate"]>first_b["learning_rate"])
        check("probe_checkpoint_accounting",metadata["contract_probe_checkpoint_writes"]==1 and metadata["authentic_external_checkpoint_writes"]==0)
        check("no_external_training_claim",metadata["actual_external_training_claimed"] is False and metadata["physical_execution_authorized"] is False)
        try:inspect_checkpoint(checkpoint,architecture,auth,sampler["plan"],minimum_sequence=2);rollback=False
        except ContractValidationError:rollback=True
        check("rollback_rejected",rollback)
        changed_auth=copy.deepcopy(auth);changed_auth["authorization_id"]="0"*64
        try:inspect_checkpoint(checkpoint,architecture,changed_auth,sampler["plan"]);lineage=False
        except ContractValidationError:lineage=True
        check("authorization_substitution_rejected",lineage)
        copied=temp/"tampered";shutil.copytree(checkpoint,copied);payload=bytearray((copied/"model.safetensors").read_bytes());payload[-1]^=1;(copied/"model.safetensors").write_bytes(payload)
        try:inspect_checkpoint(copied,architecture,auth,sampler["plan"]);tamper=False
        except ContractValidationError:tamper=True
        check("payload_tampering_rejected",tamper)
        replay=temp/"replay";fresh=inspect_checkpoint(checkpoint,architecture,auth,sampler["plan"]);build_checkpoint(fresh["model"],fresh["optimizer"],first_b,architecture,auth,sampler["plan"],replay);check("checkpoint_replay_byte_exact",all((checkpoint/name).read_bytes()==(replay/name).read_bytes() for name in ("model.safetensors","optimizer.safetensors","optimizer.json","sampler.json","rng.json","checkpoint.json","artifact_manifest.json")))
    passed=sum(bool(item["passed"]) for item in checks);evidence={"schema":"worldmodel.round641.post-step-checkpoint-resume-evidence.v1","round":641,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"checkpoint_id":metadata["checkpoint_id"],"final_resumed_parameter_digest":final_model_b,"exact_resume_verified":final_model_a==final_model_b and final_opt_a==final_opt_b,"contract_probe_optimizer_steps":2,"contract_probe_checkpoint_writes":1,"authentic_external_optimizer_steps":0,"authentic_external_checkpoint_writes":0,"actual_external_training_claimed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence))
    if passed!=16:raise SystemExit(json.dumps(evidence,indent=2))
    return 0
if __name__=="__main__":raise SystemExit(main())

"""Audit positive-step execution infrastructure without calling optimizer.step."""
from __future__ import annotations

import ast
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import torch

from src.round672_development_training_execution import (
    CHECKPOINT_INTERVAL,
    Round672TrainingExecutionError,
    _optimizer_payload,
    _restore_optimizer,
    execute_run,
    learning_rate,
    parameter_digest,
    restore_checkpoint,
    write_checkpoint,
)
from src.round672_development_training_runner import initialized_model
from src.variable_scene_reasoning_contract import canonical


class Round672ExecutionPreflightError(ValueError):
    pass


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(root: Path, policy_path: Path) -> dict:
    policy = json.loads(policy_path.read_text())
    if policy.get("schema") != "worldmodel.round672.training-execution-zero-step-preflight-policy.v1" or policy.get("status") != "frozen-for-zero-step-execution-preflight":
        raise Round672ExecutionPreflightError("execution policy differs")
    for key in ("predecessor","training_core","execution_source"):
        if _sha(root / policy[key]["path"]) != policy[key]["sha256"]:
            raise Round672ExecutionPreflightError(f"{key} custody differs")
    predecessor = json.loads((root / policy["predecessor"]["path"]).read_text())
    if predecessor.get("evidence_identity") != policy["predecessor"]["evidence_identity"] or predecessor.get("status") != "pass":
        raise Round672ExecutionPreflightError("runner evidence differs")
    if policy["optimizer_steps_completed"] or policy["training_executed"] or policy["checkpoints_persisted"]:
        raise Round672ExecutionPreflightError("premature execution state differs")
    checks=[]
    def check(name, passed, detail): checks.append({"name":name,"passed":bool(passed),"detail":detail})
    rates = [learning_rate(1,4000),learning_rate(200,4000),learning_rate(4000,4000)]
    check("scheduler_boundaries", all(abs(a-b)<1e-12 for a,b in zip(rates,[1.5e-6,3e-4,3e-5])), rates)
    curve = [learning_rate(step,4000) for step in (200,500,1000,2000,3000,4000)]
    check("scheduler_post_warmup_monotone", all(a>=b for a,b in zip(curve,curve[1:])), curve)
    source = (root / policy["execution_source"]["path"]).read_text()
    tree = ast.parse(source)
    step_scopes=[]
    for node in ast.walk(tree):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=="step":
            parent="unknown"
            for candidate in tree.body:
                if isinstance(candidate,(ast.FunctionDef,ast.AsyncFunctionDef)) and candidate.lineno <= node.lineno <= getattr(candidate,"end_lineno",candidate.lineno): parent=candidate.name
            step_scopes.append(parent)
    check("optimizer_step_confined", step_scopes==["execute_run"], step_scopes)
    with tempfile.TemporaryDirectory(prefix="round672-execution-preflight-") as td:
        temp=Path(td); package=temp/"checkpoint"
        model=initialized_model(672501); optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-5)
        tensors,metadata=_optimizer_payload(model,optimizer)
        check("initialized_optimizer_empty", tensors=={} and metadata["states"]=={}, len(tensors))
        checkpoint=write_checkpoint(model,optimizer,package,{"authorization_sha256":"a"*64,"run_id":"zero-step-probe","seed":672501,"variant":"primary","optimizer_step":0,"maximum_steps":4000,"parent_checkpoint_id":"0"*64,"planned_boundary":True,"terminal":False,"metrics_sha256":"0"*64})
        check("atomic_package_complete", set(path.name for path in package.iterdir())=={"model.safetensors","optimizer.safetensors","optimizer.json","checkpoint.json","manifest.json"}, sorted(path.name for path in package.iterdir()))
        restored_model,restored_optimizer,restored=restore_checkpoint(package,672501,"cpu",{"authorization_sha256":"a"*64,"run_id":"zero-step-probe","seed":672501,"variant":"primary"})
        check("model_restore_exact",parameter_digest(model)==parameter_digest(restored_model),parameter_digest(restored_model))
        check("optimizer_restore_exact",len(restored_optimizer.state)==0 and restored_optimizer.param_groups[0]["weight_decay"]==1e-5,len(restored_optimizer.state))
        check("checkpoint_identity",restored["checkpoint_id"]==checkpoint["checkpoint_id"],checkpoint["checkpoint_id"])
        tampered=temp/"tampered";shutil.copytree(package,tampered);payload=tampered/"model.safetensors";raw=bytearray(payload.read_bytes());raw[-1]^=1;payload.write_bytes(raw)
        try: restore_checkpoint(tampered,672501,"cpu",{"authorization_sha256":"a"*64,"run_id":"zero-step-probe","seed":672501,"variant":"primary"}); rejected=False
        except Round672TrainingExecutionError: rejected=True
        check("payload_tamper_rejected",rejected,"model byte mutation")
        malformed=temp/"authorization.json";malformed.write_bytes(canonical({"schema":"wrong"}))
        try: execute_run(root,malformed,"unknown",temp/"run"); authorization_rejected=False
        except Round672TrainingExecutionError: authorization_rejected=True
        check("missing_authorization_rejected",authorization_rejected,"no output")
        check("no_run_output_created",not (temp/"run").exists(),False)
    check("checkpoint_interval",CHECKPOINT_INTERVAL==policy["expected"]["checkpoint_interval"],CHECKPOINT_INTERVAL)
    check("positive_failure_policy",policy["expected"]["unexpected_positive_step_failure_final"] and policy["expected"]["planned_resume_only_at_checkpoint_boundary"],"no retry")
    check("zero_step_boundary",policy["optimizer_steps_completed"]==0 and not policy["training_executed"],0)
    check("protected_boundary",not any(policy[k] for k in ("external_seed_committed","targets_created","targets_opened")),"closed")
    check("authority_boundary",not any(policy[k] for k in ("hardware_dispatch_performed","deployment_approved","physical_execution_authorized")),"closed")
    passed=sum(item["passed"] for item in checks)
    result={"schema":"worldmodel.round672.training-execution-zero-step-certificate.v1","round":672,"gate":6,"status":"pass" if passed==len(checks) else "fail","policy_sha256":_sha(policy_path),"execution_source_sha256":policy["execution_source"]["sha256"],"runner_evidence_identity":policy["predecessor"]["evidence_identity"],"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_objects_constructed":2,"optimizer_steps_completed":0,"training_executed":False,"persisted_checkpoints":0,"progress_change_allowed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["execution_preflight_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result


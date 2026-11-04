"""Zero-step audit of the Round 673 corrected execution wrapper."""
from __future__ import annotations
import ast,hashlib,json,shutil,tempfile
from pathlib import Path
import torch
import src.round673_development_training_execution as execution
from src.round672_development_training_execution import learning_rate,parameter_digest,restore_checkpoint,write_checkpoint
from src.round672_development_training_runner import initialized_model
from src.round673_development_training_execution import Round673TrainingExecutionError,execute_run
from src.variable_scene_reasoning_contract import canonical
class Round673ExecutionPreflightError(ValueError):pass
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def audit(root:Path,policy_path:Path):
 p=json.loads(policy_path.read_text())
 if p.get("status")!="frozen-for-corrected-execution-zero-step-preflight":raise Round673ExecutionPreflightError("execution policy differs")
 for key in ("predecessor","execution_source","functional_rollout","serialization_primitives"):
  if sha(root/p[key]["path"])!=p[key]["sha256"]:raise Round673ExecutionPreflightError(f"{key} custody differs")
 pred=json.loads((root/p["predecessor"]["path"]).read_text())
 if pred.get("evidence_identity")!=p["predecessor"]["evidence_identity"] or pred.get("status")!="pass":raise Round673ExecutionPreflightError("Gate 3 lineage differs")
 source=(root/p["execution_source"]["path"]).read_text();tree=ast.parse(source);imports=[]
 for node in ast.walk(tree):
  if isinstance(node,ast.ImportFrom) and node.module=="round672_development_training_execution":imports.extend(x.name for x in node.names)
 step_scopes=[]
 for node in ast.walk(tree):
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=="step":
   scope=next((x.name for x in tree.body if isinstance(x,ast.FunctionDef) and x.lineno<=node.lineno<=x.end_lineno),"unknown");step_scopes.append(scope)
 checks=[]
 def check(name,passed,detail):checks.append({"name":name,"passed":bool(passed),"detail":detail})
 check("serialization_import_allowlist",sorted(imports)==sorted(p["serialization_primitives"]["allowed_imports"]),sorted(imports));check("old_execute_run_not_imported","execute_run" not in imports,imports);check("optimizer_step_confined",step_scopes==["execute_run"],step_scopes);check("corrected_load_tasks_resolved",execution.load_tasks.__module__==p["expected"]["corrected_load_tasks_module"],execution.load_tasks.__module__);check("corrected_rollout_loss_resolved",execution.rollout_loss.__module__==p["expected"]["corrected_rollout_loss_module"],execution.rollout_loss.__module__);check("scheduler_boundaries",abs(learning_rate(1,4000)-1.5e-6)<1e-12 and abs(learning_rate(4000,4000)-3e-5)<1e-12,[learning_rate(1,4000),learning_rate(4000,4000)])
 with tempfile.TemporaryDirectory(prefix="round673-execution-zero-step-") as td:
  temp=Path(td);package=temp/"checkpoint";model=initialized_model(673001);optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-5);checkpoint=write_checkpoint(model,optimizer,package,{"authorization_sha256":"a"*64,"run_id":"round673-zero-step","seed":673001,"variant":"primary","optimizer_step":0,"maximum_steps":4000,"parent_checkpoint_id":"0"*64,"planned_boundary":True,"terminal":False,"metrics_sha256":"0"*64,"round":673,"functional_rollout_sha256":p["functional_rollout"]["sha256"],"round672_state_imported":False});clone,opt,restored=restore_checkpoint(package,673001,"cpu",{"authorization_sha256":"a"*64,"run_id":"round673-zero-step","seed":673001,"variant":"primary","round":673,"round672_state_imported":False});check("zero_step_checkpoint_exact",parameter_digest(model)==parameter_digest(clone) and len(opt.state)==0,checkpoint["checkpoint_id"]);tampered=temp/"tampered";shutil.copytree(package,tampered);payload=tampered/"model.safetensors";raw=bytearray(payload.read_bytes());raw[-1]^=1;payload.write_bytes(raw)
  try:restore_checkpoint(tampered,673001,"cpu",{"authorization_sha256":"a"*64,"run_id":"round673-zero-step","seed":673001,"variant":"primary"});rejected=False
  except Exception:rejected=True
  check("payload_tamper_rejected",rejected,"model byte mutation");bad=temp/"bad-auth.json";bad.write_bytes(canonical({"schema":"wrong"}))
  try:execute_run(root,bad,"unknown",temp/"run");auth_rejected=False
  except Round673TrainingExecutionError:auth_rejected=True
  check("malformed_authorization_rejected",auth_rejected,"before output");check("no_probe_output",not (temp/"run").exists(),False)
 check("round672_failure_preserved",sha(root/"data/round-672-positive-step-training-failure-evidence.json")=="bae6ee8db299c419914eb572e8f73f85da92c189f4e779da916ee5269cd8f5fd","immutable");check("zero_step_boundary",p["optimizer_steps_allowed"]==0 and not p["training_allowed"],0);check("round672_no_state_import",not p["round672_state_import_allowed"],False);check("protected_authority_boundary",not p["external_seed_committed"] and not p["targets_opened"] and not p["hardware_dispatch_performed"] and not p["deployment_approved"] and not p["physical_execution_authorized"],"closed")
 passed=sum(x["passed"] for x in checks);r={"schema":"worldmodel.round673.corrected-execution-zero-step-certificate.v1","round":673,"gate":4,"status":"pass" if passed==len(checks) else "fail","gate3_evidence_identity":p["predecessor"]["evidence_identity"],"execution_source_sha256":p["execution_source"]["sha256"],"functional_rollout_sha256":p["functional_rollout"]["sha256"],"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_objects_constructed":2,"optimizer_steps_completed":0,"training_executed":False,"persisted_checkpoints":0,"round672_state_imported":False,"progress_change_allowed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};r["execution_preflight_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r

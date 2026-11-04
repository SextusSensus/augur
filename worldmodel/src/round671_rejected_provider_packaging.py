"""Content-address the Round 671 rejected research provider."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from .variable_scene_reasoning_contract import canonical
class Round671RejectedProviderPackagingError(ValueError):pass
def _sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def execute(root,policy_path,gate9_evidence_path,output):
 if output.exists():raise Round671RejectedProviderPackagingError("Round 671 package already exists")
 policy=json.loads(policy_path.read_text());gate9=json.loads(gate9_evidence_path.read_text());u=dict(gate9);stored=u.pop("evidence_identity",None)
 if stored!=hashlib.sha256(canonical(u)).hexdigest() or stored!=policy["gate9_evidence_identity"] or _sha(gate9_evidence_path)!=policy["gate9_evidence_sha256"] or gate9["evaluation_accepted"] is not False:raise Round671RejectedProviderPackagingError("Gate 9 rejection lineage differs")
 for row in policy["sources"].values():
  if _sha(root/row["path"])!=row["sha256"]:raise Round671RejectedProviderPackagingError("package source differs")
 tensor_root=root/"data/round671-development-tensors";model_root=root/"data/round671-multitask-models";tensor=json.loads((tensor_root/"manifest.json").read_text());training=json.loads((model_root/"training-certificate.json").read_text());models={x["model_id"]:x for x in training["models"]};cal=json.loads((root/policy["sources"]["calibration_certificate"]["path"]).read_text())
 with tempfile.TemporaryDirectory(dir=output.parent,prefix="round671-package-") as td:
  temp=Path(td);(temp/"runtime").mkdir();(temp/"models").mkdir();(temp/"metadata").mkdir();(temp/"evidence").mkdir();(temp/"runtime/__init__.py").write_text("\n",encoding="utf-8")
  copies=[(root/policy["sources"]["provider"]["path"],temp/"runtime/round671_rejected_multitask_provider.py"),(root/policy["sources"]["architecture"]["path"],temp/"runtime/typed_token_dynamics_v2.py"),(root/policy["sources"]["analytic_prior_runtime"]["path"],temp/"runtime/panda_push_analytic_prior.py"),(root/policy["sources"]["representation"]["path"],temp/"metadata/native-shared-representation.json"),(root/policy["sources"]["ontology"]["path"],temp/"metadata/task-goal-ontology.json"),(root/policy["sources"]["panda_analytic_prior"]["path"],temp/"metadata/panda-analytic-prior.json"),(gate9_evidence_path,temp/"evidence/gate9-rejected-decision-evidence.json")]
  for source,destination in copies:shutil.copyfile(source,destination)
  for mid in policy["included_models"]:
   row=models[mid];source=model_root/row["checkpoint"]
   if _sha(source)!=row["checkpoint_sha256"]:raise Round671RejectedProviderPackagingError("checkpoint differs")
   shutil.copyfile(source,temp/"models"/source.name)
  suffixes=("input_mean","input_scale","target_mean","target_scale","descriptor_codes","valid_mask","action_mask","continuous_target_mask")
  for task in policy["supported_prediction_tasks"]:
   prefix=task.replace("-","_")
   for suffix in suffixes:
    name=f"{prefix}-{suffix}.npy";source=tensor_root/name;expected=tensor["artifacts"][name]["sha256"]
    if _sha(source)!=expected:raise Round671RejectedProviderPackagingError("tensor metadata differs")
    shutil.copyfile(source,temp/"metadata"/name)
  artifacts=[]
  for path in sorted(x for x in temp.rglob("*") if x.is_file()):
   rel=path.relative_to(temp).as_posix();artifacts.append({"path":rel,"sha256":_sha(path),"bytes":path.stat().st_size})
  if any(any(forbidden in x["path"] for forbidden in policy["training_artifacts_forbidden"]) for x in artifacts):raise Round671RejectedProviderPackagingError("training artifact entered package")
  manifest={"schema":"worldmodel.round671.rejected-multitask-provider-package.v1","round":671,"gate":10,"status":"packaged_rejected_research_candidate","campaign_verdict":"rejected","gate9_evidence_identity":gate9["evidence_identity"],"provider_interface":policy["interface"],"supported_prediction_tasks":policy["supported_prediction_tasks"],"mandatory_refused_tasks":policy["mandatory_refused_tasks"],"calibration_thresholds":{task:{"epistemic_threshold":cal["tasks"][task]["epistemic_threshold"]} for task in policy["supported_prediction_tasks"]},"included_model_ids":policy["included_models"],"artifact_count":len(artifacts),"package_bytes":sum(x["bytes"] for x in artifacts),"artifacts":artifacts,"formal_coverage_claim":False,"proposal_only":True,"action_selection_authorized":False,"raw_training_calibration_or_protected_targets_included":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};manifest["package_receipt_id"]=hashlib.sha256(canonical(manifest)).hexdigest();(temp/"manifest.json").write_bytes(canonical(manifest));shutil.copytree(temp,output)
 return json.loads((output/"manifest.json").read_text())
__all__=["Round671RejectedProviderPackagingError","execute"]

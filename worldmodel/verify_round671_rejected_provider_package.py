from __future__ import annotations
import hashlib,json,shutil,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PACKAGE=ROOT/"data/round671-rejected-provider-package";EVIDENCE=ROOT/"data/round-671-rejected-provider-package-evidence.json";POLICY=ROOT/"specs/round671_gate10_rejected_provider_package_policy.json"
from src.round671_rejected_provider_packaging import Round671RejectedProviderPackagingError,execute
from src.variable_scene_reasoning_contract import canonical
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 manifest=json.loads((PACKAGE/"manifest.json").read_text());u=dict(manifest);stored=u.pop("package_receipt_id",None);checks=[]
 def c(n,v):checks.append({"name":n,"passed":bool(v)})
 c("manifest_is_content_addressed",stored==hashlib.sha256(canonical(u)).hexdigest());c("all_35_artifacts_match",manifest["artifact_count"]==35 and all((PACKAGE/x["path"]).is_file() and sha(PACKAGE/x["path"])==x["sha256"] and (PACKAGE/x["path"]).stat().st_size==x["bytes"] for x in manifest["artifacts"]));c("package_size_recomputes",manifest["package_bytes"]==sum(x["bytes"] for x in manifest["artifacts"]));c("three_primary_models_are_exact",set(x["path"] for x in manifest["artifacts"] if x["path"].startswith("models/"))=={f"models/primary-67150{i}.safetensors" for i in (1,2,3)});c("no_training_or_target_arrays_are_packaged",manifest["raw_training_calibration_or_protected_targets_included"] is False and not any("-input.npy" in x["path"] or "-target.npy" in x["path"] or "metadata.npy" in x["path"] for x in manifest["artifacts"]));sys.path.insert(0,str(PACKAGE))
 try:
  from runtime.round671_rejected_multitask_provider import AUTHORITY,Round671RejectedProviderError,predict
  modalities={"image_input":False,"image_output":False,"video_input":False,"video_output":False};output={"include_members":True,"include_uncertainty":True,"include_fallback":True}
  req=lambda task,state,action:{"schema":"worldmodel.round671.typed-transition-request.v1","operation":"predict_transition","task_id":task,"state":state,"action":action,"output":output,"modalities":modalities,"authority":AUTHORITY}
  cases={"aloha-transfer-cube":([0.]*14,[0.]*14),"droid-instruction-conditioned":([0.]*7,[0.]*7),"panda-contact-push":([.5,0,.05,.55,0,.025,0,0,0,.65,0,.025,0],[0.,0.,0.])};responses={task:predict(PACKAGE,req(task,*values)) for task,values in cases.items()}
  c("three_supported_tasks_execute",all(x["task_id"]==task and len(x["member_next_state"])==3 and x["decision"] is None for task,x in responses.items()));c("supported_outputs_are_finite",all(json.dumps(x,allow_nan=False) for x in responses.values()));c("inference_is_deterministic",canonical(responses["panda-contact-push"])==canonical(predict(PACKAGE,req("panda-contact-push",*cases["panda-contact-push"]))));refused={task:predict(PACKAGE,req(task,[0.]*14 if task.startswith("aloha") else [0.]*8,[0.]*14 if task.startswith("aloha") else [0.]*7)) for task in ("aloha-insertion","xarm-pick-place")};c("rejected_task_and_embodiment_are_refused",all(x["status"]=="refused_rejected_generalization_scope" and x["prediction"] is None for x in refused.values()));c("authority_is_proposal_only",all(x["authority"]==AUTHORITY and not x["authority"]["action_selection_authorized"] and not x["authority"]["hardware_dispatch_authorized"] for x in list(responses.values())+list(refused.values())));bad=False
  try:predict(PACKAGE,{**req("aloha-transfer-cube",*cases["aloha-transfer-cube"]),"operation":"dispatch"})
  except Round671RejectedProviderError:bad=True
  c("malformed_or_dispatch_request_fails_closed",bad)
  with tempfile.TemporaryDirectory() as td:
   copy=Path(td)/"package";shutil.copytree(PACKAGE,copy);target=copy/"metadata/aloha_transfer_cube-valid_mask.npy";payload=bytearray(target.read_bytes());payload[-1]^=1;target.write_bytes(payload);tamper=False
   try:predict(copy,req("aloha-transfer-cube",*cases["aloha-transfer-cube"]))
   except Round671RejectedProviderError:tamper=True
   c("artifact_tampering_fails_before_inference",tamper)
 finally:
  sys.path.remove(str(PACKAGE))
 c("rejected_verdict_and_no_formal_coverage_are_explicit",manifest["campaign_verdict"]=="rejected" and manifest["formal_coverage_claim"] is False and manifest["status"]=="packaged_rejected_research_candidate");c("gate9_rejection_is_embedded",(PACKAGE/"evidence/gate9-rejected-decision-evidence.json").is_file() and json.loads((PACKAGE/"evidence/gate9-rejected-decision-evidence.json").read_text())["evaluation_accepted"] is False);second=False
 try:execute(ROOT,POLICY,ROOT/"data/round-671-panda-protected-decision-evaluation-evidence.json",PACKAGE)
 except Round671RejectedProviderPackagingError as x:second=str(x)=="Round 671 package already exists"
 c("second_packaging_attempt_fails_fast",second);c("no_training_or_physical_authority",manifest["training_executed"] is False and manifest["hardware_dispatch_performed"] is False and manifest["deployment_approved"] is False and manifest["physical_execution_authorized"] is False);e={"schema":"worldmodel.round671.rejected-provider-package-evidence.v1","round":671,"gate":10,"stage":"package","status":"pass" if all(x["passed"] for x in checks) else "fail","campaign_verdict":"rejected","gate9_evidence_identity":manifest["gate9_evidence_identity"],"package_receipt_id":manifest["package_receipt_id"],"manifest_sha256":sha(PACKAGE/"manifest.json"),"package_bytes":manifest["package_bytes"],"artifact_count":manifest["artifact_count"],"policy_sha256":sha(POLICY),"provider_source_sha256":sha(ROOT/"src/round671_rejected_multitask_provider.py"),"packaging_source_sha256":sha(ROOT/"src/round671_rejected_provider_packaging.py"),"checks":checks,"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();EVIDENCE.write_bytes(canonical(e));print(json.dumps(e,indent=2));return 0 if e["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())

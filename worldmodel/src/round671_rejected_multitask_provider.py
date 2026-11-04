"""Proposal-only runtime for the rejected Round 671 multi-task research candidate."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import numpy as np

SUPPORTED={"aloha-transfer-cube":(14,14),"droid-instruction-conditioned":(7,7),"panda-contact-push":(13,3)}
REJECTED={"aloha-insertion":"protected zero-shot task transfer rejected","xarm-pick-place":"protected zero-shot embodiment transfer rejected"}
AUTHORITY={"proposal_only":True,"action_selection_authorized":False,"hardware_dispatch_authorized":False,"deployment_authorized":False,"physical_execution_authorized":False}
class Round671RejectedProviderError(ValueError):pass
def _canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def _sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def _verify_package(root):
 manifest=json.loads((root/"manifest.json").read_text());u=dict(manifest);stored=u.pop("package_receipt_id",None)
 if stored!=hashlib.sha256(_canonical(u)).hexdigest() or manifest.get("schema")!="worldmodel.round671.rejected-multitask-provider-package.v1":raise Round671RejectedProviderError("package manifest differs")
 for row in manifest["artifacts"]:
  p=root/row["path"]
  if not p.is_file() or _sha(p)!=row["sha256"] or p.stat().st_size!=row["bytes"]:raise Round671RejectedProviderError("package artifact differs")
 return manifest
def _request(request):
 expected={"schema","operation","task_id","state","action","output","modalities","authority"}
 if set(request)!=expected or request["schema"]!="worldmodel.round671.typed-transition-request.v1" or request["operation"]!="predict_transition" or request["output"]!={"include_members":True,"include_uncertainty":True,"include_fallback":True} or request["modalities"]!={"image_input":False,"image_output":False,"video_input":False,"video_output":False} or request["authority"]!=AUTHORITY:raise Round671RejectedProviderError("request contract differs")
 task=request["task_id"]
 if task in REJECTED:return task,None,None
 if task not in SUPPORTED:raise Round671RejectedProviderError("unsupported task")
 sd,ad=SUPPORTED[task];state=np.asarray(request["state"],np.float64);action=np.asarray(request["action"],np.float64)
 if state.shape!=(sd,) or action.shape!=(ad,) or not np.isfinite(state).all() or not np.isfinite(action).all():raise Round671RejectedProviderError("state/action differs")
 return task,state,action
def predict(package_root:Path,request:dict):
 root=Path(package_root);manifest=_verify_package(root);task,state,action=_request(request)
 if state is None:return {"schema":"worldmodel.round671.typed-transition-response.v1","status":"refused_rejected_generalization_scope","task_id":task,"reason":REJECTED[task],"campaign_verdict":"rejected","prediction":None,"authority":AUTHORITY}
 import torch
 from safetensors.torch import load_file
 from .typed_token_dynamics_v2 import build_typed_token_dynamics_v2
 prefix=task.replace("-","_");meta=root/"metadata";load=lambda name:np.load(meta/f"{prefix}-{name}.npy",allow_pickle=False);mean=load("input_mean");scale=load("input_scale");tm=load("target_mean");ts=load("target_scale");codes=torch.from_numpy(load("descriptor_codes").astype(np.float32));valid=torch.from_numpy(load("valid_mask"));actions=torch.from_numpy(load("action_mask"));continuous=load("continuous_target_mask");value=np.zeros((1,28),np.float32);sd,ad=SUPPORTED[task];value[0,:sd]=state;value[0,14:14+ad]=action;value=(value-mean)/scale;value[:,~valid.numpy()]=0;xt=torch.from_numpy(value);c=codes.unsqueeze(0);v=valid.unsqueeze(0);a=actions.unsqueeze(0);res=[]
 for name in ("primary-671501.safetensors","primary-671502.safetensors","primary-671503.safetensors"):
  model=build_typed_token_dynamics_v2(state_only=False);model.load_state_dict(load_file(str(root/"models"/name)));model.eval()
  with torch.inference_mode():raw=model(xt,c,v,a).numpy()[0]
  res.append(tm+np.tanh(raw)*ts)
 residual=np.asarray(res);members=[]
 if task=="panda-contact-push":
  from .panda_push_analytic_prior import analytic_predict
  prior=json.loads((root/"metadata/panda-analytic-prior.json").read_text());base,contact=analytic_predict(state[None,:],action[None,:],np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"])
  for r in residual:
   nxt=np.empty(13);nxt[:12]=base[0];nxt[:9]+=r[:9];nxt[9:12]=state[9:12];nxt[12]=contact[0];members.append(nxt)
 else:
  for r in residual:
   nxt=state+r[:sd]
   if task.startswith("droid"):nxt[3:6]=np.arctan2(np.sin(nxt[3:6]),np.cos(nxt[3:6]))
   members.append(nxt)
 members=np.asarray(members);scaled_std=residual[:,continuous].std(0)/ts[continuous];epistemic=float(scaled_std.max());threshold=float(manifest["calibration_thresholds"][task]["epistemic_threshold"]);fallback=epistemic>threshold
 return {"schema":"worldmodel.round671.typed-transition-response.v1","status":"research_prediction_with_fallback_required" if fallback else "research_prediction","task_id":task,"campaign_verdict":"rejected","member_next_state":members.tolist(),"mean_next_state":members.mean(0).tolist(),"maximum_normalized_epistemic":epistemic,"epistemic_threshold":threshold,"fallback_required":fallback,"formal_coverage_claim":False,"decision":None,"authority":AUTHORITY}
__all__=["AUTHORITY","Round671RejectedProviderError","predict"]

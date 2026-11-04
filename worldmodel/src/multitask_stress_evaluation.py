"""Final ordered protected stress evaluation for Round 671."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from .multitask_whole_task_evaluation import _load_models
from .multitask_within_domain_evaluation import Predictor,_droid,_metric,_panda,_wrap
from .variable_scene_reasoning_contract import canonical
class MultitaskStressEvaluationError(ValueError):pass
def _sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def _receipt(v,key):u=dict(v);s=u.pop(key,None);return s==hashlib.sha256(canonical(u)).hexdigest()
def execute(root,predecessor_path,calibration_evidence_path,policy_path,bundle,models_root,prior_path,output):
 if output.exists():raise MultitaskStressEvaluationError("stress role already opened")
 predecessor=json.loads(predecessor_path.read_text());ce=json.loads(calibration_evidence_path.read_text());policy=json.loads(policy_path.read_text());cal=json.loads((root/"data/round-671-development-calibration.json").read_text());prior=json.loads(prior_path.read_text())
 if not _receipt(predecessor,"evidence_identity") or predecessor["evidence_identity"]!=policy["predecessor_whole_embodiment_evidence_identity"] or predecessor["evaluation_verdict"]!=policy["predecessor_verdict"]:raise MultitaskStressEvaluationError("whole-embodiment predecessor differs")
 if not _receipt(ce,"evidence_identity") or ce["evidence_identity"]!=policy["calibration_evidence_identity"] or _sha(root/"data/round-671-development-calibration.json")!=policy["calibration_certificate_sha256"]:raise MultitaskStressEvaluationError("calibration custody differs")
 for s in policy["sources"]:
  for key in ("data","roles"):
   if _sha(root/s[key])!=s[key+"_sha256"]:raise MultitaskStressEvaluationError("stress source differs")
  if "episodes" in s and _sha(root/s["episodes"])!=s["episodes_sha256"]:raise MultitaskStressEvaluationError("stress episode source differs")
 models=_load_models(models_root);results={};total=0
 for s in policy["sources"]:
  task=s["task_id"];values,target,meta,episodes=(_panda(root,s,prior) if task=="panda-contact-push" else _droid(root,s));total+=len(values);predictor=Predictor(bundle,task,models,prior);state=values[:,:7] if task.startswith("droid") else values[:,:13];action=values[:,14:21] if task.startswith("droid") else values[:,14:17];raw=predictor.raw(["primary0","primary1","primary2"],state,action);member=predictor.tm+np.tanh(raw)*predictor.ts;shared=member.mean(0);std=member.std(0)[:,predictor.cont]/predictor.ts[predictor.cont];threshold=cal["tasks"][task]["epistemic_threshold"];eligible=std.max(1)<=threshold;hybrid=shared.copy();hybrid[~eligible]=0.;fallback=np.zeros_like(target);perm=action.copy()
  for ep in sorted(set(meta[:,0])):
   ix=np.flatnonzero(meta[:,0]==ep);perm[ix]=np.roll(action[ix],s["action_permutation_shift"],axis=0)
  permuted=predictor.residual("primary",state,perm)[0];predictions={"shared_ensemble":shared,"calibrated_hybrid":hybrid,"fallback":fallback,"action_permuted_primary":permuted};metrics={name:_metric(target,p,predictor.cont,predictor.ts,task.startswith("droid")) for name,p in predictions.items()};rollouts={}
  for h in s["rollout_horizons"]:
   horizon={}
   for kind,label in (("primary","shared_ensemble"),("persistence","fallback")):
    ps=[];truth=[]
    for ss,aa in episodes.values():
     starts=np.arange(0,len(ss)-h);current=ss[starts].copy()
     for step in range(h):current=predictor.step(kind,current,aa[starts+step])
     ps.append(current);truth.append(ss[starts+h])
    pp=np.concatenate(ps);tt=np.concatenate(truth);mask=np.ones(tt.shape[1],bool)
    if task=="panda-contact-push":mask[9:]=False
    horizon[label]=_metric(tt,pp,mask,predictor.ts[:tt.shape[1]],task.startswith("droid"))
   rollouts[str(h)]=horizon
  constraint={"shared_ensemble":0,"calibrated_hybrid":0,"fallback":0}
  if task=="panda-contact-push":
   from .panda_push_analytic_prior import analytic_predict
   gain=np.asarray(prior["parameters"]["diagonal_action_gain"]);retain=np.asarray(prior["parameters"]["diagonal_velocity_retention"]);base,contact=analytic_predict(state,action,gain,retain,prior["time_step_seconds"])
   for name,pred in (("shared_ensemble",shared),("calibrated_hybrid",hybrid),("fallback",fallback)):
    nxt=base.copy();nxt[:,:9]+=pred[:,:9];viol=(~np.isfinite(nxt)).any(1)|(np.max(np.abs(nxt[:,9:12]-state[:,9:12]),axis=1)>1e-12)|(~np.isin(contact,[0.,1.]));constraint[name]=int(np.sum(viol))
  shared_rmse=metrics["shared_ensemble"]["normalized_rmse"];fallback_rmse=metrics["fallback"]["normalized_rmse"];criteria={"within_fallback_tolerance":shared_rmse<=policy["acceptance"]["shared_rmse_fraction_of_fallback_max"]*fallback_rmse,"zero_constraint_violation_excess_vs_fallback":constraint["shared_ensemble"]<=constraint["fallback"]};accepted=all(criteria.values());results[task]={"episode_count":len(episodes),"example_count":len(values),"target_open_count":1,"metrics":metrics,"rollouts":rollouts,"epistemic_threshold":threshold,"learned_eligible_fraction":float(np.mean(eligible)),"fallback_fraction":float(np.mean(~eligible)),"constraint_violation_count":constraint,"criteria":criteria,"accepted":accepted,"opened_target_commitment":s.get("target_commitment") if task.startswith("droid") else hashlib.sha256(target.astype("<f4").tobytes()).hexdigest()}
 accepted=all(x["accepted"] for x in results.values());result={"schema":"worldmodel.round671.stress-protected-evaluation.v1","round":671,"gate":8,"stage":"stress","status":"accepted" if accepted else "rejected_preserved","predecessor_whole_embodiment_evidence_identity":predecessor["evidence_identity"],"predecessor_verdict":predecessor["evaluation_verdict"],"calibration_evidence_identity":ce["evidence_identity"],"role":policy["role"],"role_open_count":1,"episode_count":sum(x["episode_count"] for x in results.values()),"example_count":total,"tasks":results,"accepted":accepted,"retry_count":0,"retuning_performed":False,"raw_target_artifact_emitted":False,"decision_outcomes_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["stress_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));return result
__all__=["MultitaskStressEvaluationError","execute"]

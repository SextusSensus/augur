"""Freeze Round 671 Panda choices without opening protected outcomes."""
from __future__ import annotations
import hashlib,json,tempfile
from pathlib import Path
import numpy as np
from .multitask_whole_task_evaluation import _load_models
from .multitask_within_domain_evaluation import Predictor
from .panda_push_analytic_prior import analytic_predict
from .variable_scene_reasoning_contract import canonical
class MultitaskPandaDecisionChoicesError(ValueError):pass
def _sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def _receipt(v,key):u=dict(v);s=u.pop(key,None);return s==hashlib.sha256(canonical(u)).hexdigest()
def _array_hash(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def execute(root,gate8_evidence_path,calibration_evidence_path,policy_path,bundle,models_root,prior_path,output_npz,output_json):
 if output_npz.exists() or output_json.exists():raise MultitaskPandaDecisionChoicesError("Round 671 Panda choices already frozen")
 gate8=json.loads(gate8_evidence_path.read_text());ce=json.loads(calibration_evidence_path.read_text());policy=json.loads(policy_path.read_text());prior=json.loads(prior_path.read_text())
 if not _receipt(gate8,"evidence_identity") or gate8["evidence_identity"]!=policy["gate8_stress_evidence_identity"] or gate8["evaluation_accepted"] is not False:raise MultitaskPandaDecisionChoicesError("Gate 8 lineage differs")
 if not _receipt(ce,"evidence_identity") or ce["evidence_identity"]!=policy["calibration_evidence_identity"]:raise MultitaskPandaDecisionChoicesError("calibration lineage differs")
 inp=policy["protected_inputs"]
 if _sha(root/inp["certificate"])!=inp["certificate_sha256"] or _sha(root/inp["artifact"])!=inp["artifact_sha256"]:raise MultitaskPandaDecisionChoicesError("protected input custody differs")
 input_certificate=json.loads((root/inp["certificate"]).read_text());z=np.load(root/inp["artifact"])
 for name,row in input_certificate["artifact"]["arrays"].items():
  if list(z[name].shape)!=row["shape"] or str(z[name].dtype)!=row["dtype"] or _array_hash(z[name])!=row["sha256"]:raise MultitaskPandaDecisionChoicesError("protected input array differs")
 role=z["role_code"];mask=np.isin(role,[1,2,3]);seeds=z["episode_seed"][mask].astype(np.int64);roles=role[mask].astype(np.int64);initial=z["decision_state"][mask].astype(np.float64);goal=z["goal"][mask].astype(np.float64);actions=z["candidate_action_sequences"][mask].astype(np.float64)
 if len(initial)!=policy["scene_count"] or actions.shape!=(256,16,80,3) or not np.array_equal(initial[:,9:12],goal):raise MultitaskPandaDecisionChoicesError("decision input population differs")
 models=_load_models(models_root);predictor=Predictor(bundle,"panda-contact-push",models,prior);names=["primary0","primary1","primary2"];n=256*16;member=np.repeat(initial[:,None,:],16,axis=1).reshape(n,13);member=np.repeat(member[None,:,:],3,axis=0);analytic=np.repeat(initial[:,None,:],16,axis=1).reshape(n,13);max_epistemic=np.zeros(n,np.float64);gain=np.asarray(prior["parameters"]["diagonal_action_gain"]);retain=np.asarray(prior["parameters"]["diagonal_velocity_retention"]);dt=prior["time_step_seconds"]
 for step in range(80):
  action=actions[:,:,step,:].reshape(n,3);residuals=[];next_members=[]
  for index,name in enumerate(names):
   raw=predictor.raw([name],member[index],action)[0];res=predictor.tm+np.tanh(raw)*predictor.ts;base,contact=analytic_predict(member[index],action,gain,retain,dt);nxt=np.empty_like(member[index]);nxt[:,:12]=base;nxt[:,:9]+=res[:,:9];nxt[:,9:12]=member[index,:,9:12];nxt[:,12]=contact;residuals.append(res);next_members.append(nxt)
  residuals=np.stack(residuals);scaled_std=residuals[:,:,predictor.cont].std(0)/predictor.ts[predictor.cont];max_epistemic=np.maximum(max_epistemic,scaled_std.max(1));member=np.stack(next_members);base,contact=analytic_predict(analytic,action,gain,retain,dt);analytic_next=np.empty_like(analytic);analytic_next[:,:12]=base;analytic_next[:,9:12]=analytic[:,9:12];analytic_next[:,12]=contact;analytic=analytic_next
 member=member.reshape(3,256,16,13);analytic=analytic.reshape(256,16,13);member_distance=np.linalg.norm(member[:,:,:,3:6]-goal[None,:,None,:],axis=3);shared_distance=np.linalg.norm(member.mean(0)[:,:,3:6]-goal[:,None,:],axis=2);analytic_distance=np.linalg.norm(analytic[:,:,3:6]-goal[:,None,:],axis=2);member_choice=np.argmin(member_distance,axis=2).T.astype(np.int64);shared_choice=np.argmin(shared_distance,axis=1).astype(np.int64);analytic_choice=np.argmin(analytic_distance,axis=1).astype(np.int64);agreement=np.asarray([max(np.mean(row==choice) for choice in set(row.tolist())) for row in member_choice]);max_epi=max_epistemic.reshape(256,16).max(1);finite=np.isfinite(shared_distance).all(1)&np.isfinite(analytic_distance).all(1)&np.isfinite(max_epi);eligible=finite&(max_epi<=policy["learned_eligibility"]["maximum_normalized_epistemic_at_every_rollout_step"])&(agreement>=policy["learned_eligibility"]["minimum_member_terminal_choice_agreement"]);hybrid=np.where(eligible,shared_choice,analytic_choice).astype(np.int64);abstain=~np.isfinite(analytic_distance).any(1);hybrid[abstain]=-1
 arrays={"episode_seed":seeds,"role_code":roles,"shared_choice":shared_choice,"analytic_choice":analytic_choice,"hybrid_choice":hybrid,"learned_eligible":eligible,"abstained":abstain,"maximum_rollout_epistemic":max_epi,"member_choice":member_choice,"member_choice_agreement":agreement,"shared_terminal_distance":shared_distance,"analytic_terminal_distance":analytic_distance}
 output_npz.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=output_npz.parent,suffix=".npz",delete=False) as tmp:tmp_path=Path(tmp.name)
 try:np.savez(tmp_path,**arrays);tmp_path.replace(output_npz)
 finally:
  if tmp_path.exists():tmp_path.unlink()
 artifacts={name:{"shape":list(a.shape),"dtype":str(a.dtype),"sha256":_array_hash(a)} for name,a in arrays.items()};result={"schema":"worldmodel.round671.panda-preoutcome-choices.v1","round":671,"gate":9,"stage":"choices_frozen","status":"choices_frozen_before_round671_outcome_open","gate8_stress_evidence_identity":gate8["evidence_identity"],"calibration_evidence_identity":ce["evidence_identity"],"policy_sha256":_sha(policy_path),"protected_input_receipt_id":input_certificate["protected_input_receipt_id"],"input_artifact_sha256":inp["artifact_sha256"],"outcome_artifact_read":False,"preoutcome_preflight_failure_count":1,"scene_count":len(initial),"candidate_count":16,"horizon_steps":80,"role_counts":{name:int(np.sum(roles==row["code"])) for name,row in policy["roles"].items()},"learned_eligible_count":int(eligible.sum()),"analytic_fallback_count":int((~eligible&~abstain).sum()),"abstention_count":int(abstain.sum()),"learned_eligible_fraction":float(eligible.mean()),"choice_artifact":{"path":output_npz.name,"sha256":_sha(output_npz),"bytes":output_npz.stat().st_size,"arrays":artifacts},"choices_frozen":True,"outcomes_opened":False,"training_executed":False,"retry_count":0,"retuning_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["panda_preoutcome_choice_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_json.write_bytes(canonical(result));return result
__all__=["MultitaskPandaDecisionChoicesError","execute"]

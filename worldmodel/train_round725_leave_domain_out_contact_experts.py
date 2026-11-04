from __future__ import annotations
import json,random,time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from src.round680_decision_head import canonical_id,sha256
from src.round719_contact_residual_ranker import ContactResidualSetRanker
from train_round719_contact_residual_ranker import parameter_hash


def main()->None:
 root=Path(__file__).resolve().parent;source=root/"data/round725-multidomain-contact-features/features.npz";manifest=json.loads((source.parent/"manifest.json").read_text());verification=json.loads((source.parent/"verification.json").read_text())
 if verification.get("status")!="passed" or not verification.get("leave_domain_out_training_authorized") or manifest.get("tensor_sha256")!=sha256(source):raise ValueError("Round725 features not verified")
 with np.load(source,allow_pickle=False) as data:raw=data["raw_features"].astype(np.float32);utility=data["utility_target"].astype(np.float32);domain=data["domain_id"].astype(np.int64);roles=data["role"]
 if raw.shape!=(1440,8,477) or set(roles.tolist())!={"train"}:raise ValueError("Round725 training inventory differs")
 build=root/"build-round725-leave-domain-out-contact-training";build.mkdir(exist_ok=True);runs=[]
 for heldout in range(3):
  seed=72501+heldout;train=domain!=heldout;valid=domain==heldout;observed=raw[:,:,:227];base=raw[:,:,475];residual=utility-base;fit=observed[train].reshape(-1,227).astype(np.float64);mean=fit.mean(0);scale=fit.std(0);scale[scale<1e-8]=1.;residual_mean=float(residual[train].mean(dtype=np.float64));residual_scale=float(residual[train].std(dtype=np.float64));utility_mean=float(utility[train].mean(dtype=np.float64));utility_scale=float(utility[train].std(dtype=np.float64));x=torch.from_numpy(((observed[train]-mean)/scale).astype(np.float32));y=torch.from_numpy(((residual[train]-residual_mean)/residual_scale).astype(np.float32));base_t=torch.from_numpy(((base[train]-utility_mean)/utility_scale).astype(np.float32));true_t=torch.from_numpy(((utility[train]-utility_mean)/utility_scale).astype(np.float32));random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);model=ContactResidualSetRanker().cuda();optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-4);generator=torch.Generator().manual_seed(seed);started=time.perf_counter();terminal={}
  for step in range(1,4001):
   idx=torch.randint(0,len(x),(64,),generator=generator);xb,yb=x[idx].cuda(),y[idx].cuda();pred=model(xb);regression=F.smooth_l1_loss(pred,yb);corrected=base_t[idx].cuda()+pred*(residual_scale/utility_scale);target=true_t[idx].cuda();dp=corrected[:,:,None]-corrected[:,None,:];dt=target[:,:,None]-target[:,None,:];mask=torch.triu(torch.ones(8,8,dtype=torch.bool,device="cuda"),diagonal=1)[None];ranking=F.softplus(-torch.sign(dt)*dp)[mask.expand_as(dp)].mean();loss=regression+ranking;optimizer.zero_grad(set_to_none=True);loss.backward();grad=float(torch.nn.utils.clip_grad_norm_(model.parameters(),1.));optimizer.step()
   if step==4000:terminal={"step":step,"loss":float(loss.detach()),"regression":float(regression.detach()),"ranking":float(ranking.detach()),"gradient_norm_before_clip":grad}
  checkpoint=build/f"member-heldout-{heldout}-terminal.pt";payload={"model_state_dict":{k:v.detach().cpu() for k,v in model.state_dict().items()},"feature_mean":torch.from_numpy(mean),"feature_scale":torch.from_numpy(scale),"residual_mean":residual_mean,"residual_scale":residual_scale,"source_manifest_id":manifest["manifest_id"],"seed":seed,"heldout_domain":heldout,"optimizer_steps":4000};torch.save(payload,checkpoint)
  vx=((observed[valid]-mean)/scale).astype(np.float32);predictions=[];model.eval()
  with torch.inference_mode():
   for row in vx:predictions.append(model.forward_exact(torch.from_numpy(row)[None].cuda()).cpu().numpy())
  corrected_scores=base[valid]+np.asarray(predictions)*residual_scale+residual_mean;selected=np.argmax(corrected_scores,axis=1);truth=utility[valid];regret=truth.max(1)-truth[np.arange(len(truth)),selected];validation={"state_count":int(valid.sum()),"epsilon_optimal_rate":float(np.mean(regret<=.005)),"mean_selected_oracle_regret":float(np.mean(regret)),"maximum_selected_oracle_regret":float(np.max(regret)),"mean_selected_true_advantage":float(np.mean(truth[np.arange(len(truth)),selected]-truth[:,0]))}
  runs.append({"heldout_domain":heldout,"seed":seed,"training_state_count":int(train.sum()),"validation_state_count":int(valid.sum()),"optimizer_steps":4000,"checkpoint_path":checkpoint.relative_to(root).as_posix(),"checkpoint_sha256":sha256(checkpoint),"parameter_hash":parameter_hash(model),"wall_time_seconds":time.perf_counter()-started,"terminal_metrics":terminal,"heldout_validation":validation})
 release=all(r["heldout_validation"]["epsilon_optimal_rate"]>=.95 and r["heldout_validation"]["mean_selected_oracle_regret"]<=.005 for r in runs);report={"schema":"worldmodel.round725.leave-domain-out-contact-training-result.v1","round":725,"status":"terminal_training_complete_pending_independent_verification","source_manifest_id":manifest["manifest_id"],"source_verification_evidence_id":verification["evidence_id"],"preregistration_sha256":sha256(root/"specs/round725_multidomain_contact_generalization_preregistration.json"),"member_count":3,"total_optimizer_steps":12000,"feature_width":227,"predicted_successor_features_used":False,"runs":runs,"all_leave_domain_out_release_gates_passed":release,"fresh_closed_loop_permission":"pending_independent_verification" if release else "denied","rejected_development_data_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0};report["result_id"]=canonical_id(report);(build/"training-result.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps({"status":report["status"],"total_optimizer_steps":12000,"all_leave_domain_out_release_gates_passed":release,"heldout_validations":[r["heldout_validation"] for r in runs],"result_id":report["result_id"]},indent=2))


if __name__=="__main__":main()

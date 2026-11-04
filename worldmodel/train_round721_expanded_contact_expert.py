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
 root=Path(__file__).resolve().parent;source=root/"data/round721-expanded-contact-features/features.npz";manifest=json.loads((source.parent/"manifest.json").read_text());verification=json.loads((source.parent/"verification.json").read_text())
 if verification.get("status")!="passed" or not verification.get("round721_training_authorized") or manifest.get("tensor_sha256")!=sha256(source):raise ValueError("Round721 expanded features not verified")
 with np.load(source,allow_pickle=False) as data:raw=data["raw_features"].astype(np.float32);utility=data["utility_target"].astype(np.float32);roles=data["role"]
 if raw.shape!=(864,8,477) or set(roles.tolist())!={"train"}:raise ValueError("Round721 training inventory differs")
 observed=raw[:,:,:227];base=raw[:,:,475];residual=utility-base;mean=observed.reshape(-1,227).mean(0,dtype=np.float64);scale=observed.reshape(-1,227).std(0,dtype=np.float64);scale[scale<1e-8]=1.;residual_mean=float(residual.mean(dtype=np.float64));residual_scale=float(residual.std(dtype=np.float64));utility_mean=float(utility.mean(dtype=np.float64));utility_scale=float(utility.std(dtype=np.float64));x=torch.from_numpy(((observed-mean)/scale).astype(np.float32));y=torch.from_numpy(((residual-residual_mean)/residual_scale).astype(np.float32));base_t=torch.from_numpy(((base-utility_mean)/utility_scale).astype(np.float32));true_t=torch.from_numpy(((utility-utility_mean)/utility_scale).astype(np.float32));build=root/"build-round721-expanded-contact-training";build.mkdir(exist_ok=True);runs=[]
 for seed in (72101,72102,72103):
  random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);model=ContactResidualSetRanker().cuda();optimizer=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-4);generator=torch.Generator().manual_seed(seed);started=time.perf_counter();terminal={}
  for step in range(1,4001):
   idx=torch.randint(0,len(x),(64,),generator=generator);xb,yb=x[idx].cuda(),y[idx].cuda();pred=model(xb);regression=F.smooth_l1_loss(pred,yb);corrected=base_t[idx].cuda()+pred*(residual_scale/utility_scale);target=true_t[idx].cuda();dp=corrected[:,:,None]-corrected[:,None,:];dt=target[:,:,None]-target[:,None,:];mask=torch.triu(torch.ones(8,8,dtype=torch.bool,device="cuda"),diagonal=1)[None];ranking=F.softplus(-torch.sign(dt)*dp)[mask.expand_as(dp)].mean();loss=regression+ranking;optimizer.zero_grad(set_to_none=True);loss.backward();grad=float(torch.nn.utils.clip_grad_norm_(model.parameters(),1.));optimizer.step()
   if step==4000:terminal={"step":step,"loss":float(loss.detach()),"regression":float(regression.detach()),"ranking":float(ranking.detach()),"gradient_norm_before_clip":grad}
  checkpoint=build/f"member-{seed}-terminal.pt";payload={"model_state_dict":{k:v.detach().cpu() for k,v in model.state_dict().items()},"feature_mean":torch.from_numpy(mean),"feature_scale":torch.from_numpy(scale),"residual_mean":residual_mean,"residual_scale":residual_scale,"source_manifest_id":manifest["manifest_id"],"seed":seed,"optimizer_steps":4000};torch.save(payload,checkpoint);runs.append({"seed":seed,"optimizer_steps":4000,"checkpoint_path":checkpoint.relative_to(root).as_posix(),"checkpoint_sha256":sha256(checkpoint),"parameter_hash":parameter_hash(model),"wall_time_seconds":time.perf_counter()-started,"terminal_metrics":terminal})
 report={"schema":"worldmodel.round721.expanded-contact-training-result.v1","round":721,"status":"terminal_training_complete_future_development_unopened","source_manifest_id":manifest["manifest_id"],"source_verification_evidence_id":verification["evidence_id"],"preregistration_sha256":sha256(root/"specs/round721_expanded_contact_expert_preregistration.json"),"Peg_training_state_count":864,"member_count":3,"total_optimizer_steps":12000,"feature_width":227,"predicted_successor_features_used":False,"residual_mean":residual_mean,"residual_scale":residual_scale,"runs":runs,"rejected_development_data_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0};report["result_id"]=canonical_id(report);(build/"training-result.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps({k:report[k] for k in ("status","Peg_training_state_count","total_optimizer_steps","member_count","result_id")},indent=2))


if __name__=="__main__":main()

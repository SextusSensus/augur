"""Final train-only history-conditioned value ensemble for Round 669."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from .history_conditioned_value_cross_validation import _features
from .panda_push_typed_transitions import _write
from .variable_scene_reasoning_contract import canonical
class FinalHistoryValueEnsembleError(ValueError):pass
def _valid(v):u=dict(v);i=u.pop("evidence_identity",None);return i==hashlib.sha256(canonical(u)).hexdigest()
def execute(authorization_path:Path,gate3_path:Path,prereg_path:Path,dataset_path:Path,checkpoint_dir:Path,output_path:Path)->dict[str,Any]:
 auth=json.loads(authorization_path.read_text());gate3=json.loads(gate3_path.read_text());prereg=json.loads(prereg_path.read_text())
 if not _valid(auth) or auth.get("status")!="pass" or auth.get("trainer_source_sha256")!=hashlib.sha256(Path(__file__).read_bytes()).hexdigest():raise FinalHistoryValueEnsembleError("authorization differs")
 if not _valid(gate3) or gate3.get("evidence_identity")!="b02e190cc97b78cd3a770ecd94783527c13da3d2d9cf6639df9fcf593f244895":raise FinalHistoryValueEnsembleError("Gate 3 lineage differs")
 if gate3.get("decision_dataset_receipt_id")!="e58fd3d1a5cb99540a67b2961807594587011f3b21d576ab142a1412bb6e75e4":raise FinalHistoryValueEnsembleError("training dataset differs")
 try:import torch;import torch.nn as nn;import torch.nn.functional as F
 except ImportError as error:raise FinalHistoryValueEnsembleError("PyTorch unavailable") from error
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 with np.load(dataset_path,allow_pickle=False) as archive:data={name:archive[name] for name in archive.files}
 scenes,candidates=data["goal_distance"].shape;flat=_features(data,history=True).reshape(scenes*candidates,-1);mean=flat.mean(0);scale=flat.std(0);scale[scale<1e-8]=1.;x=((flat-mean)/scale).astype(np.float32);distance=data["goal_distance"].reshape(-1);target_mean=float(distance.mean());target_scale=max(float(distance.std()),1e-6);y=((distance-target_mean)/target_scale).astype(np.float32);success=data["success"].reshape(-1).astype(np.float32);violation=data["constraint_violation"].reshape(-1).astype(np.float32);regime=np.repeat(data["regime"],candidates);pair_scene,pair_i,pair_j,pair_pref=(data[n] for n in ("pair_scene","pair_i","pair_j","pair_preference"));config=prereg["final_ensemble"];weights=prereg["loss"]
 class Model(nn.Module):
  def __init__(self):super().__init__();self.trunk=nn.Sequential(nn.Linear(x.shape[1],128),nn.SiLU(),nn.Linear(128,128),nn.SiLU());self.value=nn.Linear(128,4);self.context=nn.Linear(128,3)
  def forward(self,z):h=self.trunk(z);return self.value(h),self.context(h)
 checkpoint_dir.mkdir(parents=True,exist_ok=True);records=[];runtime=0;all_indices=np.arange(len(x));all_pairs=np.arange(len(pair_scene))
 for member,seed in enumerate(config["seeds"]):
  rng=np.random.default_rng(seed);torch.manual_seed(seed);model=Model();optimizer=torch.optim.AdamW(model.parameters(),lr=config["learning_rate"],weight_decay=config["weight_decay"]);initial=None;final=None
  for step in range(config["optimizer_steps_per_member"]):
   chosen=rng.choice(all_indices,size=config["candidate_minibatch_size"],replace=True);pairs=rng.choice(all_pairs,size=config["pair_minibatch_size"],replace=True);value,context=model(torch.from_numpy(x[chosen]));mu=value[:,0];logvar=torch.clamp(value[:,1],*weights["log_variance_clamp"]);loss=.5*weights["Gaussian terminal-distance NLL"]*torch.mean(logvar+(mu-torch.from_numpy(y[chosen]))**2*torch.exp(-logvar));loss+=weights["binary success log loss"]*F.binary_cross_entropy_with_logits(value[:,2],torch.from_numpy(success[chosen]));loss+=weights["binary constraint log loss"]*F.binary_cross_entropy_with_logits(value[:,3],torch.from_numpy(violation[chosen]));left=pair_scene[pairs]*candidates+pair_i[pairs];right=pair_scene[pairs]*candidates+pair_j[pairs];pair_value,_=model(torch.from_numpy(x[np.concatenate((left,right))]));pref=torch.from_numpy(pair_pref[pairs].astype(np.float32));loss+=weights["pairwise logistic preference"]*torch.mean(F.softplus(pref*(pair_value[:len(pairs),0]-pair_value[len(pairs):,0])));loss+=weights["context-regime cross entropy"]*F.cross_entropy(context,torch.from_numpy(regime[chosen]));optimizer.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),config["gradient_clip_norm"]);optimizer.step();runtime+=1;scalar=float(loss.detach());initial=scalar if initial is None else initial;final=scalar
  arrays={"feature_mean":mean,"feature_scale":scale,"target_mean":np.asarray([target_mean]),"target_scale":np.asarray([target_scale])}
  for name,tensor in model.state_dict().items():arrays["parameter__"+name.replace(".","__")]=tensor.detach().cpu().numpy()
  artifact=_write(checkpoint_dir/f"history-member{member}.npz",arrays,list(arrays));records.append({"member":member,"seed":seed,"steps":config["optimizer_steps_per_member"],"initial_loss":initial,"final_loss":final,"artifact":artifact})
 result={"schema":"worldmodel.round669.final-history-value-ensemble-training.v1","round":669,"gate":6,"status":"trained_before_calibration","authorization_evidence_identity":auth["evidence_identity"],"runtime_optimizer_steps":runtime,"member_count":len(records),"checkpoint_records":records,"all_checkpoints_precede_calibration":True,"protected_roles_assigned":True,"protected_inputs_materialized":False,"calibration_targets_opened":False,"protected_decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["final_training_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FinalHistoryValueEnsembleError","execute"]

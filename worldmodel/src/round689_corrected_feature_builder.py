from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from .round688_residual_dynamics import ResidualSuccessorModel,normalize_actor_quaternions,task_utility
class CorrectedFeatureBuilder:
 def __init__(self,root:Path):
  self.root=Path(root);tr=json.loads((self.root/"build-round688-residual-dynamics-training/training-result.json").read_text());tv=json.loads((self.root/"build-round688-residual-dynamics-training/training-verification.json").read_text())
  if tv.get("status")!="passed":raise ValueError("residual dynamics training differs")
  self.members=[]
  for row in tr["runs"]:
   c=torch.load(self.root/row["checkpoint_path"],map_location="cpu",weights_only=False);m=ResidualSuccessorModel();m.load_state_dict(c["model_state_dict"],strict=True);m.eval();self.members.append((m,c["input_mean"].numpy(),c["input_scale"].numpy(),c["residual_mean"].numpy(),c["residual_scale"].numpy()))
  self.artifact_id=tr["result_id"]
 def transform(self,raw_set:np.ndarray)->tuple[np.ndarray,np.ndarray,np.ndarray]:
  raw=np.asarray(raw_set,dtype=np.float32)
  if raw.shape!=(8,477):raise ValueError("candidate feature set differs")
  frozen=raw[:,227:351].reshape(8,4,31);current=np.repeat(raw[0,:124].reshape(1,4,31),8,axis=0);geometry=np.repeat(raw[0,212:218][None,:],8,axis=0);task=int(np.argmax(raw[0,224:227]));tasks=np.full(8,task,dtype=np.int64);states=[];utilities=[]
  with torch.inference_mode():
   for model,mean,scale,rm,rs in self.members:
    corrected=[]
    for i in range(8):
     x=torch.from_numpy(((raw[i].astype(np.float64)-mean)/scale).astype(np.float32))[None,:];z=model(x).numpy()[0];state=torch.from_numpy(frozen[i]+(z*rs+rm).reshape(4,31))[None,:,:];corrected.append(normalize_actor_quaternions(state).numpy()[0])
    state=np.asarray(corrected,dtype=np.float32);states.append(state);utilities.append(task_utility(torch.from_numpy(state),torch.from_numpy(current),torch.from_numpy(geometry),torch.from_numpy(tasks)).numpy())
  states=np.asarray(states);utilities=np.asarray(utilities);result=raw.copy();result[:,227:351]=states.mean(0).reshape(8,124);result[:,351:475]=states.std(0).reshape(8,124);result[:,475]=utilities.mean(0);result[:,476]=utilities.std(0);return result,states,utilities
__all__=["CorrectedFeatureBuilder"]

from __future__ import annotations
from pathlib import Path
import numpy as np
from materialize_round727_recurrent_dynamics_tensors import request_at
from run_round740_catastrophic_tail_diagnostic import native_predictions
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter

def role_arrays(root:Path,source:dict[str,np.ndarray],block:int,parent_runs:list[dict])->dict[str,np.ndarray]:
 ix=np.flatnonzero(source["seed_block"]==block);lookup={(int(source["episode_seed"][i]),int(source["step_index"][i])):i for i in range(len(source["state"]))};count=len(ix);h=np.zeros((count,8,204),np.float32);lengths=source["step_index"][ix]+1;q=np.zeros((count,8,20),np.float32);base=np.zeros((count,8,124),np.float32);adapter=FrozenRound676EnsembleAdapter(root)
 for local,i in enumerate(ix):
  for step in range(int(lengths[local])):
   j=lookup[(int(source["episode_seed"][i]),step)];h[local,step]=np.concatenate([source["state"][j].reshape(-1),source["edge_features"][j].reshape(-1),source["previous_action"][j]])
  geometry=np.concatenate([source["task_geometry"][i],source["task_geometry_mask"][i].astype(np.float32)]);q[local]=np.concatenate([source["candidate_actions"][i],np.broadcast_to(geometry,(8,12))],axis=1);base[local]=adapter.predict_members(request_at(source,int(i))).mean(0).reshape(8,124)
 target=source["candidate_successor_states"][ix].reshape(count,8,124).astype(np.float32);mask=np.broadcast_to(source["node_feature_mask"][ix,None].reshape(count,1,124),target.shape).copy();temporary={"history":h,"history_length":lengths,"query":q,"base_successor":base,"target_successor":target,"target_mask":mask};member,success,information,successors=native_predictions(root,temporary,parent_runs);candidate=np.concatenate([member.transpose(1,2,0),member.mean(0)[...,None],member.std(0)[...,None],q,successors.mean(0),successors.std(0)],axis=2).astype(np.float32);utility=source["candidate_utilities"][ix].astype(np.float32);regret=utility.max(1)[:,None]-utility
 return {"history":h,"history_length":lengths,"candidate_features":candidate,"parent_member_utility":member.astype(np.float32),"parent_success_probability":success.astype(np.float32),"parent_information_gain":information.astype(np.float32),"parent_successors":successors.astype(np.float32),"base_successor":base,"target_successor":target,"target_mask":mask,"target_utility":utility,"target_regret":regret.astype(np.float32),"target_catastrophic":(regret>.1).astype(np.float32),"episode_seed":source["episode_seed"][ix],"step_index":source["step_index"][ix],"seed_block":source["seed_block"][ix],"original_index":ix}

__all__=["role_arrays"]

"""Bounded candidate generation and ranking for planar receding-horizon audits."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .dimensioned_mechanism_ranker import ACTIVE,DimensionedMechanismRanker,score
@dataclass(frozen=True,slots=True)
class RankingDecision:
    retained:bool;sequence_id:str;first_actions:tuple[str,...];confidence:float;scores:tuple[tuple[str,float],...];hazards:tuple[str,...]
def rank_candidates(model:DimensionedMechanismRanker,sequences:Mapping[str,Sequence[str]],action_order:Sequence[str],goal_relative_m:Sequence[float],episode_latent:Sequence[float],goal_bounds:Sequence[Sequence[float]],latent_bounds:Sequence[Sequence[float]],prefix_length:int,residual_q90:float,confidence_threshold:float)->RankingDecision:
    if len(sequences)!=12 or len(action_order)!=7 or len(set(action_order))!=7 or not 1<=prefix_length<=10:raise ContractValidationError('candidate library differs')
    if any(len(v)!=10 or any(a not in action_order for a in v)for v in sequences.values()):raise ContractValidationError('candidate program differs')
    g=np.asarray(goal_relative_m,float);z=np.asarray(episode_latent,float);gb=np.asarray(goal_bounds,float);lb=np.asarray(latent_bounds,float)
    if g.shape!=(2,)or z.shape!=(16,)or gb.shape!=(2,2)or lb.shape!=(len(ACTIVE),2)or not np.isfinite(np.r_[g,z,gb.ravel(),lb.ravel(),residual_q90,confidence_threshold]).all()or residual_q90<=0 or confidence_threshold<0:raise ContractValidationError('ranking support contract differs')
    hazards=[]
    if np.any(g<gb[:,0]-1e-12)or np.any(g>gb[:,1]+1e-12):hazards.append('goal_support')
    active=z[list(ACTIVE)]
    if np.any(active<lb[:,0]-1e-12)or np.any(active>lb[:,1]+1e-12):hazards.append('latent_support')
    eye=np.eye(len(action_order));index={a:i for i,a in enumerate(action_order)};ids=sorted(sequences);payloads=[{'ordered_actions':[eye[index[a]].tolist()for a in sequences[sid]],'goal_relative_m':g.tolist(),'episode_latent':z.tolist()}for sid in ids];values=score(model,payloads);ordered=sorted(zip(ids,values),key=lambda x:(x[1],x[0]));best,second=ordered[:2];confidence=float((second[1]-best[1])/residual_q90);retained=not hazards and confidence>=confidence_threshold;chosen=best[0]if retained else'idle_constant';return RankingDecision(retained,chosen,tuple(sequences[chosen][:prefix_length]),confidence,tuple((sid,float(v))for sid,v in ordered),tuple(hazards))
__all__=['RankingDecision','rank_candidates']

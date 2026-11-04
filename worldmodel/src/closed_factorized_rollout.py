"""Closed one-child update for the factorized transition runtime."""
from __future__ import annotations
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .factorized_latent_transition import FactorizedTransition,predict,predict_baseline

def advance_robot(position:Sequence[float],action:Sequence[float],duration_s:float)->list[float]:
    p=np.asarray(position,float);a=np.asarray(action,float)
    if p.shape!=(2,)or a.shape!=(2,)or not np.isfinite(np.r_[p,a,duration_s]).all()or duration_s<=0:raise ContractValidationError('robot kinematic update differs')
    return(p+duration_s*a).tolist()

def child_input(parent:Mapping[str,Any],executed_action:Sequence[float],next_action:Sequence[float],prediction:Mapping[str,Any],duration_s:float,history_depth:int)->dict[str,Any]:
    if not isinstance(parent,Mapping)or set(parent)!={'robot_position_m','object_position_m','object_velocity_m_s'}or not isinstance(prediction,Mapping)or any(k not in prediction for k in('object_displacement_m','next_object_velocity_m_s'))or history_depth!=2:raise ContractValidationError('closed child contract differs')
    obj=np.asarray(parent['object_position_m'],float)+np.asarray(prediction['object_displacement_m'],float);vel=np.asarray(prediction['next_object_velocity_m_s'],float)
    if obj.shape!=(2,)or vel.shape!=(2,)or not np.isfinite(np.r_[obj,vel]).all():raise ContractValidationError('closed child state differs')
    nxt=np.asarray(next_action,float)
    if nxt.shape!=(2,)or not np.isfinite(nxt).all():raise ContractValidationError('next action differs')
    return{'pre_state':{'robot_position_m':advance_robot(parent['robot_position_m'],executed_action,duration_s),'object_position_m':obj.tolist(),'object_velocity_m_s':vel.tolist()},'action_vector_m_s':nxt.tolist(),'history_depth':history_depth}

def step(model:FactorizedTransition,row:Mapping[str,Any],latent:Sequence[float],baseline:bool=False):return(predict_baseline if baseline else predict)(model,[row],[latent])[0]

__all__=['advance_robot','child_input','step']

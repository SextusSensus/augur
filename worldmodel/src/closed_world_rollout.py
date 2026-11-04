"""Support-aware recursive state and memory construction."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .bounded_velocity_residual import BoundedVelocityResidual,predict
from .contracts import ContractValidationError
from .recursive_authority import RecursiveSupportContract,classify

@dataclass(frozen=True,slots=True)
class ClosedState:
    robot_position_m: tuple[float,float]
    object_position_m: tuple[float,float]
    object_velocity_m_s: tuple[float,float]
    memory: Mapping[str,Any]
    def __post_init__(self):
        values=np.asarray((*self.robot_position_m,*self.object_position_m,*self.object_velocity_m_s),float)
        if values.shape!=(6,)or not np.isfinite(values).all()or not isinstance(self.memory,Mapping):raise ContractValidationError('closed state is invalid')

def root_state(robot_position_m:Sequence[float],object_position_m:Sequence[float],object_velocity_m_s:Sequence[float])->ClosedState:
    memory={'history_initialized':False,'prior_action_velocity_m_s':[0.,0.],'prior_object_displacement_m':[0.,0.],'prior_object_velocity_change_m_s':[0.,0.],'prior_force_contact':False,'prior_normal_impulse_n_s':0.}
    return ClosedState(tuple(map(float,robot_position_m)),tuple(map(float,object_position_m)),tuple(map(float,object_velocity_m_s)),memory)

def input_payload(state:ClosedState,action_velocity_m_s:Sequence[float],duration_s:float)->dict[str,Any]:
    action=np.asarray(action_velocity_m_s,float)
    if action.shape!=(2,)or not np.isfinite(action).all()or not math.isfinite(duration_s)or duration_s<=0:raise ContractValidationError('closed action is invalid')
    return{'robot_position_m':list(state.robot_position_m),'object_position_m':list(state.object_position_m),'object_velocity_m_s':list(state.object_velocity_m_s),'action_velocity_m_s':action.tolist(),'duration_s':float(duration_s),**state.memory}

def step(model:BoundedVelocityResidual,support:RecursiveSupportContract,state:ClosedState,action_velocity_m_s:Sequence[float],duration_s:float):
    payload=input_payload(state,action_velocity_m_s,duration_s);base={k:payload[k] for k in('robot_position_m','object_position_m','object_velocity_m_s','action_velocity_m_s','duration_s')};status=classify(support,base)
    if not status['supported']:return None,None,status
    output,_=predict(model,[payload]);out=output[0];action=np.asarray(action_velocity_m_s,float);robot=np.asarray(state.robot_position_m)+action*duration_s;position=np.asarray(out['next_object_position_m'],float);velocity=np.asarray(out['next_object_velocity_m_s'],float);old_position=np.asarray(state.object_position_m);old_velocity=np.asarray(state.object_velocity_m_s);memory={'history_initialized':True,'prior_action_velocity_m_s':action.tolist(),'prior_object_displacement_m':(position-old_position).tolist(),'prior_object_velocity_change_m_s':(velocity-old_velocity).tolist(),'prior_force_contact':bool(out['force_contact']),'prior_normal_impulse_n_s':float(out['normal_impulse_n_s'])};next_state=ClosedState(tuple(robot),tuple(position),tuple(velocity),memory);return next_state,out,status

__all__=['ClosedState','input_payload','root_state','step']

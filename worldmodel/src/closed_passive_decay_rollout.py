"""Closed 4/8/10 rollout with passive decay on quiescent chunks."""
from __future__ import annotations
from typing import Mapping, Sequence
import numpy as np
from .closed_inertial_rollout import ClosedInertialBoundary
from .contracts import ContractValidationError
from .passive_decay_transition import PassiveDecayTransition, predict


def rollout(model:PassiveDecayTransition,actions:Sequence[str],action_order:Sequence[str],action_vectors:Mapping[str,Sequence[float]],robot_object_relative_m:Sequence[float],object_velocity_m_s:Sequence[float],episode_latent:Sequence[float],boundaries:Sequence[int]=(4,8,10))->tuple[ClosedInertialBoundary,...]:
    if len(actions)!=10 or len(action_order)!=7 or len(set(action_order))!=7 or set(action_vectors)!=set(action_order) or any(a not in action_order for a in actions) or tuple(boundaries)!=(4,8,10): raise ContractValidationError("closed passive decay program differs")
    relative=np.asarray(robot_object_relative_m,float); velocity=np.asarray(object_velocity_m_s,float); latent=np.asarray(episode_latent,float); vectors={k:np.asarray(v,float) for k,v in action_vectors.items()}
    if relative.shape!=(2,) or velocity.shape!=(2,) or latent.shape!=(16,) or any(v.shape!=(2,) for v in vectors.values()) or not np.isfinite(np.r_[relative,velocity,latent]).all(): raise ContractValidationError("closed passive decay state differs")
    eye=np.eye(len(action_order)); index={a:i for i,a in enumerate(action_order)}; displacement=np.zeros(2); impulse=0.0; result=[]
    for start,terminal in zip((0,4,8),boundaries):
        chunk=tuple(actions[start:terminal]); padded=chunk+("idle",)*(10-len(chunk)); payload={"robot_object_relative_m":relative.tolist(),"object_velocity_m_s":velocity.tolist(),"progress":start/10.0,"ordered_actions":[eye[index[a]].tolist() for a in padded],"episode_latent":latent.tolist(),"valid_chunk_length":len(chunk)}; outcome=predict(model,[payload])[0]; delta=outcome[:2]; robot_delta=sum((vectors[a]*model.duration_s for a in chunk),np.zeros(2)); relative=relative+robot_delta-delta; displacement+=delta; velocity=outcome[2:4]; impulse+=float(outcome[4])
        if not np.isfinite(np.r_[relative,displacement,velocity,impulse]).all() or impulse<0: raise ContractValidationError("closed passive decay boundary is invalid")
        result.append(ClosedInertialBoundary(terminal,tuple(float(x) for x in displacement),tuple(float(x) for x in velocity),float(impulse),tuple(float(x) for x in relative)))
    return tuple(result)


__all__=["rollout"]

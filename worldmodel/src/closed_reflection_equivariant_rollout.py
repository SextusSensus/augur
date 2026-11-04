"""Closed 4/8/10 rollout using the reflection-group-averaged transition."""
from __future__ import annotations
from typing import Mapping,Sequence
import numpy as np
from .closed_inertial_rollout import ClosedInertialBoundary
from .contracts import ContractValidationError
from .reflection_equivariant_transition import ReflectionEquivariantTransition,predict


def rollout(model:ReflectionEquivariantTransition,actions:Sequence[str],action_order:Sequence[str],action_vectors:Mapping[str,Sequence[float]],relative:Sequence[float],velocity:Sequence[float],latent:Sequence[float],boundaries:Sequence[int]=(4,8,10))->tuple[ClosedInertialBoundary,...]:
    if len(actions)!=10 or len(action_order)!=7 or len(set(action_order))!=7 or set(action_vectors)!=set(action_order) or any(a not in action_order for a in actions) or tuple(boundaries)!=(4,8,10):raise ContractValidationError("closed equivariant program differs")
    rel=np.asarray(relative,float);vel=np.asarray(velocity,float);lat=np.asarray(latent,float);vectors={k:np.asarray(v,float) for k,v in action_vectors.items()}
    if rel.shape!=(2,) or vel.shape!=(2,) or lat.shape!=(16,) or any(v.shape!=(2,) for v in vectors.values()) or not np.isfinite(np.r_[rel,vel,lat]).all():raise ContractValidationError("closed equivariant state differs")
    eye=np.eye(7);index={a:i for i,a in enumerate(action_order)};displacement=np.zeros(2);impulse=0.0;result=[]
    for start,terminal in zip((0,4,8),boundaries):
        chunk=tuple(actions[start:terminal]);padded=chunk+("idle",)*(10-len(chunk));payload={"robot_object_relative_m":rel.tolist(),"object_velocity_m_s":vel.tolist(),"progress":start/10,"ordered_actions":[eye[index[a]].tolist() for a in padded],"episode_latent":lat.tolist(),"valid_chunk_length":len(chunk)};out=predict(model,[payload])[0];delta=out[:2];robot_delta=sum((vectors[a]*model.duration_s for a in chunk),np.zeros(2));rel=rel+robot_delta-delta;displacement+=delta;vel=out[2:4];impulse+=float(out[4])
        if not np.isfinite(np.r_[rel,displacement,vel,impulse]).all() or impulse<0:raise ContractValidationError("closed equivariant boundary is invalid")
        result.append(ClosedInertialBoundary(terminal,tuple(float(x) for x in displacement),tuple(float(x) for x in vel),float(impulse),tuple(float(x) for x in rel)))
    return tuple(result)


__all__=["rollout"]

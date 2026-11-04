"""Z2 group averaging of the passive-decay physical transition."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .passive_decay_transition import PassiveDecayTransition,from_dict as passive_from_dict,predict as passive_predict


@dataclass(frozen=True,slots=True)
class ReflectionEquivariantTransition:
    model:PassiveDecayTransition
    def __post_init__(self):
        if not isinstance(self.model,PassiveDecayTransition):raise ContractValidationError("reflection-equivariant transition differs")
    @property
    def duration_s(self)->float:return self.model.duration_s
    def to_dict(self)->dict[str,Any]:return{"schema_version":"worldmodel-reflection-equivariant-transition/1.0","model":self.model.to_dict()}


def action_index_map(model:ReflectionEquivariantTransition)->tuple[int,...]:
    vectors=np.asarray(model.model.model.model.action_vectors,float);result=[]
    for vector in vectors:
        target=np.asarray([vector[0],-vector[1]]);matches=np.flatnonzero(np.all(vectors==target,axis=1))
        if len(matches)!=1:raise ContractValidationError("action-vector reflection is not unique")
        result.append(int(matches[0]))
    return tuple(result)


def reflect_payload(model:ReflectionEquivariantTransition,payload:Mapping[str,Any])->dict[str,Any]:
    if not isinstance(payload,Mapping):raise ContractValidationError("reflection payload differs")
    result=dict(payload);relative=np.asarray(payload["robot_object_relative_m"],float);velocity=np.asarray(payload["object_velocity_m_s"],float);actions=np.asarray(payload["ordered_actions"],float);latent=np.asarray(payload["episode_latent"],float)
    if relative.shape!=(2,) or velocity.shape!=(2,) or actions.shape!=(10,7) or latent.shape!=(16,) or not np.isfinite(np.r_[relative,velocity,actions.ravel(),latent]).all():raise ContractValidationError("reflection payload shape differs")
    reflected=np.zeros_like(actions);reflected[:,action_index_map(model)]=actions;result["robot_object_relative_m"]=[float(relative[0]),-float(relative[1])];result["object_velocity_m_s"]=[float(velocity[0]),-float(velocity[1])];result["ordered_actions"]=reflected.tolist();result["episode_latent"]=latent.tolist();return result


def reflect_output(values:np.ndarray)->np.ndarray:
    result=np.asarray(values,float).copy()
    if result.ndim!=2 or result.shape[1]!=5:raise ContractValidationError("reflection output differs")
    result[:,1]*=-1;result[:,3]*=-1;return result


def predict(model:ReflectionEquivariantTransition,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError("reflection-equivariant inference is empty")
    direct=passive_predict(model.model,payloads);mirrored=passive_predict(model.model,[reflect_payload(model,p) for p in payloads]);values=0.5*(direct+reflect_output(mirrored));values[:,4]=np.maximum(0.0,values[:,4])
    if not np.isfinite(values).all():raise ContractValidationError("reflection-equivariant prediction is invalid")
    return values


def from_dict(value:Mapping[str,Any])->ReflectionEquivariantTransition:
    if not isinstance(value,Mapping) or set(value)!={"schema_version","model"} or value.get("schema_version")!="worldmodel-reflection-equivariant-transition/1.0":raise ContractValidationError("reflection-equivariant schema differs")
    return ReflectionEquivariantTransition(passive_from_dict(value["model"]))


__all__=["ReflectionEquivariantTransition","action_index_map","from_dict","predict","reflect_output","reflect_payload"]

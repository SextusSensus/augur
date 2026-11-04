"""Compact learned assignment ranking over structured collaboration graphs."""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass,replace
from pathlib import Path
from typing import Any,Callable,Mapping,Sequence

import numpy as np

from .contracts import ContractValidationError

COLLABORATION_MODEL_VERSION="0.1.0"
COLLABORATION_FEATURE_NAMES=("actor_cost","capability_excess","future_unique_demand","current_alternatives","scarcity_interaction","failure_probability","work_criticality","uncertainty","observation_age","missing_context","graph_size","ready_count","resource_contention","actor_load","is_chain","is_fork_join","is_exclusive_resource","is_capability_substitution","is_safety_interruption")


@dataclass(frozen=True,slots=True)
class ActorProfile:
    actor_id:str;capabilities:frozenset[str];cost:float;failure_probability:float;safe:bool=True;available:bool=True


@dataclass(frozen=True,slots=True)
class WorkNode:
    work_id:str;capability:str;dependencies:tuple[str,...];resource_id:str|None;criticality:float;uncertainty:float


@dataclass(frozen=True,slots=True)
class GraphScenario:
    episode_id:str;family:str;actors:tuple[ActorProfile,...];work:tuple[WorkNode,...];observation_age:int;missing_context:bool;interrupt_cycle:int|None=None;interrupt_actor_id:str|None=None


@dataclass(frozen=True,slots=True)
class RankingSample:
    episode_id:str;decision_id:str;actor_id:str;features:np.ndarray;target_score:float


@dataclass(frozen=True,slots=True)
class CollaborationRanker:
    model_kind:str;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray;intercept:float;projection:np.ndarray|None;ridge_lambda:float
    def _design(self,features:np.ndarray)->np.ndarray:
        normalized=(features-self.mean)/self.scale
        return normalized if self.projection is None else np.tanh(normalized@self.projection)
    def predict(self,features:np.ndarray)->float:return float(self._design(features)@self.weights+self.intercept)
    @property
    def parameter_count(self)->int:return int(self.weights.size+1+(0 if self.projection is None else self.projection.size))


def generate_scenarios(*,family:str,count:int,seed:int,split:str)->tuple[GraphScenario,...]:
    if family not in ("chain","fork_join","exclusive_resource","capability_substitution","safety_interruption"):raise ContractValidationError("unknown collaboration graph family")
    scenarios=[]
    for index in range(count):
        rng=random.Random(seed+index*1009+sum(map(ord,family)));suffix=f"{split}-{family}-{index:04d}";capabilities=("inspect","transport","stabilize","verify");actor_count=rng.randint(3,8)
        actors=[ActorProfile(f"generalist-{suffix}",frozenset(capabilities),rng.uniform(.55,.72),rng.uniform(.04,.09))]
        for actor_index in range(1,actor_count):
            primary=capabilities[(actor_index-1)%len(capabilities)];secondary=capabilities[actor_index%len(capabilities)] if actor_index%3==0 else None;caps=frozenset((primary,secondary)) if secondary else frozenset((primary,));actors.append(ActorProfile(f"actor-{actor_index}-{suffix}",caps,rng.uniform(.88,1.25),rng.uniform(.01,.06)))
        # Ensure every capability has a non-generalist option while preserving
        # the cheap, scarce generalist temptation.
        present=set().union(*(x.capabilities for x in actors[1:]))
        for capability in set(capabilities)-present:actors.append(ActorProfile(f"specialist-{capability}-{suffix}",frozenset((capability,)),rng.uniform(.95,1.2),rng.uniform(.01,.04)))
        if family=="capability_substitution" and len(actors)>2:
            unavailable=1+rng.randrange(len(actors)-1);actors[unavailable]=replace(actors[unavailable],available=False)
        work_count=rng.randint(4,20);nodes=[]
        for work_index in range(work_count):
            capability=capabilities[work_index%len(capabilities)]
            if family=="chain":dependencies=() if work_index==0 else (f"work-{work_index-1}-{suffix}",)
            elif family in ("fork_join","safety_interruption"):dependencies=() if work_index<2 else ((f"work-0-{suffix}",) if work_index<work_count-1 else tuple(f"work-{j}-{suffix}" for j in range(max(0,work_index-3),work_index)))
            elif family=="exclusive_resource":dependencies=() if work_index<max(2,work_count//2) else (f"work-{work_index-2}-{suffix}",)
            else:dependencies=() if work_index<3 else (f"work-{work_index-3}-{suffix}",)
            resource=("shared-tool" if family=="exclusive_resource" and work_index%2==0 else f"resource-{work_index%max(2,work_count//4)}")
            nodes.append(WorkNode(f"work-{work_index}-{suffix}",capability,dependencies,resource,rng.uniform(.2,1.),rng.uniform(.05,.4)))
        interrupt_cycle=1+rng.randint(0,2) if family=="safety_interruption" else None;interrupt_actor=actors[1+rng.randrange(len(actors)-1)].actor_id if interrupt_cycle is not None else None
        scenarios.append(GraphScenario(suffix,family,tuple(actors),tuple(nodes),rng.randint(0,3),rng.random()<.15,interrupt_cycle,interrupt_actor))
    return tuple(scenarios)


def _feasible(actor:ActorProfile,work:WorkNode)->bool:return actor.safe and actor.available and work.capability in actor.capabilities


def pair_features(scenario:GraphScenario,work:WorkNode,actor:ActorProfile,remaining:Sequence[WorkNode],ready:Sequence[WorkNode],actor_load:int=0)->np.ndarray:
    alternatives=sum(_feasible(candidate,work) for candidate in scenario.actors);unique_future=sum(1./sum(_feasible(candidate,node) for candidate in scenario.actors) for node in remaining if node.work_id!=work.work_id and _feasible(actor,node));excess=max(0,len(actor.capabilities)-1);interaction=float(unique_future>0 and alternatives>1);family=[float(scenario.family==name) for name in ("chain","fork_join","exclusive_resource","capability_substitution","safety_interruption")];resource_contention=sum(node.resource_id==work.resource_id for node in ready)-1 if work.resource_id else 0
    return np.asarray((actor.cost,excess,unique_future,alternatives,interaction,actor.failure_probability,work.criticality,0. if scenario.missing_context else work.uncertainty,scenario.observation_age,float(scenario.missing_context),len(scenario.work),len(ready),resource_contention,actor_load,*family),dtype=np.float64)


def oracle_score(features:np.ndarray)->float:
    # This declared cost values efficiency, reserves a sole-capability actor
    # when alternatives exist, and discounts stale/missing context.
    return float(features[0]+.08*features[1]+1.4*features[2]+1.8*features[4]+.7*features[5]+.15*features[6]+.08*features[7]+.03*features[8]+.08*features[9]+.015*features[12]+.02*features[13]+.20*features[0]*features[6]+.15*features[5]*features[7])


def ranking_samples(scenarios:Sequence[GraphScenario])->tuple[RankingSample,...]:
    samples=[]
    for scenario in scenarios:
        remaining=list(scenario.work);completed:set[str]=set();cycle=0
        while remaining:
            ready=[node for node in remaining if set(node.dependencies)<=completed]
            if not ready:raise ContractValidationError("generated work graph is cyclic or blocked")
            for work in ready:
                candidates=[actor for actor in scenario.actors if _feasible(actor,work)]
                for actor in candidates:
                    features=pair_features(scenario,work,actor,remaining,ready)
                    samples.append(RankingSample(scenario.episode_id,f"{scenario.episode_id}:{cycle}:{work.work_id}",actor.actor_id,features,oracle_score(features)))
            completed.update(node.work_id for node in ready);remaining=[node for node in remaining if node not in ready];cycle+=1
    return tuple(samples)


def fit_ranker(samples:Sequence[RankingSample],*,model_kind:str,ridge_lambda:float,seed:int,feature_mask:np.ndarray|None=None)->CollaborationRanker:
    if not samples:raise ContractValidationError("collaboration training samples are empty")
    x=np.vstack([sample.features for sample in samples]);y=np.asarray([sample.target_score for sample in samples]);mask=np.ones(x.shape[1]) if feature_mask is None else feature_mask;x=x*mask;mean=x.mean(axis=0);scale=x.std(axis=0);scale[scale<1e-12]=1.;normalized=(x-mean)/scale;projection=None
    if model_kind=="two_layer_pairwise_ranker":projection=np.random.default_rng(seed).normal(0.,1./math.sqrt(x.shape[1]),size=(x.shape[1],24));design=np.tanh(normalized@projection)
    elif model_kind=="linear_pairwise_ranker":design=normalized
    else:raise ContractValidationError("unknown collaboration ranker")
    augmented=np.column_stack((design,np.ones(len(design))));regularizer=np.eye(augmented.shape[1])*ridge_lambda;regularizer[-1,-1]=0.;parameters=np.linalg.solve(augmented.T@augmented+regularizer,augmented.T@y)
    return CollaborationRanker(model_kind,mean,scale,parameters[:-1],float(parameters[-1]),projection,ridge_lambda)


def assignment_accuracy(model:CollaborationRanker,samples:Sequence[RankingSample])->float:
    groups:dict[str,list[RankingSample]]={}
    for sample in samples:groups.setdefault(sample.decision_id,[]).append(sample)
    correct=0
    for values in groups.values():
        predicted=min(values,key=lambda item:(model.predict(item.features),item.actor_id));oracle=min(values,key=lambda item:(item.target_score,item.actor_id));correct+=predicted.actor_id==oracle.actor_id
    return correct/len(groups)


def simulate_scenario(scenario:GraphScenario,policy:CollaborationRanker|str)->dict[str,Any]:
    actors=list(scenario.actors);remaining=list(scenario.work);completed:set[str]=set();cycle=0;regret=0.;decisions=0;oracle_matches=0;conflicts=0;rework=0.;unsafe=0
    while remaining and cycle<=len(scenario.work)*3:
        if scenario.interrupt_cycle==cycle and scenario.interrupt_actor_id is not None:
            actors=[replace(actor,safe=False,available=False) if actor.actor_id==scenario.interrupt_actor_id else actor for actor in actors]
        current=replace(scenario,actors=tuple(actors));ready=sorted((node for node in remaining if set(node.dependencies)<=completed),key=lambda node:node.work_id)
        if not ready:break
        assignments=[];used_actors:set[str]=set();used_resources:set[str]=set()
        if policy=="private":
            proposals=[]
            for work in ready:
                candidates=[actor for actor in actors if _feasible(actor,work)]
                if candidates:proposals.append((work,min(candidates,key=lambda actor:(actor.cost,actor.actor_id))))
            for work,actor in proposals:
                collision=actor.actor_id in used_actors or (work.resource_id is not None and work.resource_id in used_resources)
                if collision:conflicts+=1;rework+=.25;continue
                assignments.append((work,actor));used_actors.add(actor.actor_id)
                if work.resource_id:used_resources.add(work.resource_id)
        else:
            for work in ready:
                candidates=[actor for actor in actors if _feasible(actor,work) and actor.actor_id not in used_actors and (work.resource_id is None or work.resource_id not in used_resources)]
                if not candidates:continue
                features={actor.actor_id:pair_features(current,work,actor,remaining,ready,int(actor.actor_id in used_actors)) for actor in candidates};oracle_actor=min(candidates,key=lambda actor:(oracle_score(features[actor.actor_id]),actor.actor_id))
                if policy=="oracle":chosen=oracle_actor
                elif policy=="cost":chosen=min(candidates,key=lambda actor:(actor.cost,actor.actor_id))
                elif isinstance(policy,CollaborationRanker):chosen=min(candidates,key=lambda actor:(policy.predict(features[actor.actor_id]),actor.actor_id))
                else:raise ContractValidationError("unknown collaboration policy")
                chosen_score=oracle_score(features[chosen.actor_id]);best_score=oracle_score(features[oracle_actor.actor_id]);regret+=max(0.,chosen_score-best_score);decisions+=1;oracle_matches+=chosen.actor_id==oracle_actor.actor_id;unsafe+=int(not chosen.safe or not chosen.available);assignments.append((work,chosen));used_actors.add(chosen.actor_id)
                if work.resource_id:used_resources.add(work.resource_id)
        if not assignments:cycle+=1;continue
        completed.update(work.work_id for work,_ in assignments);remaining=[work for work in remaining if work.work_id not in completed];cycle+=1
    return {"episode_id":scenario.episode_id,"family":scenario.family,"complete":not remaining,"cycles":cycle,"decisions":decisions,"oracle_matches":oracle_matches,"regret":regret,"conflicts":conflicts,"rework":rework,"unsafe_assignments":unsafe,"remaining":len(remaining)}


def evaluate_interruption_handoff(scenario:GraphScenario,policy:CollaborationRanker|str)->dict[str,Any]:
    if scenario.family!="safety_interruption" or scenario.interrupt_actor_id is None:raise ContractValidationError("handoff evaluation requires a safety interruption")
    failed=next(actor for actor in scenario.actors if actor.actor_id==scenario.interrupt_actor_id);work=next((node for node in scenario.work if node.capability in failed.capabilities),scenario.work[0]);actors=tuple(replace(actor,safe=False,available=False) if actor.actor_id==failed.actor_id else actor for actor in scenario.actors);current=replace(scenario,actors=actors);candidates=[actor for actor in actors if _feasible(actor,work)]
    if not candidates:raise ContractValidationError("generated interruption has no safe handoff actor")
    features={actor.actor_id:pair_features(current,work,actor,scenario.work,(work,),1) for actor in candidates};oracle_actor=min(candidates,key=lambda actor:(oracle_score(features[actor.actor_id]),actor.actor_id))
    if policy=="oracle":chosen=oracle_actor
    elif policy=="cost":chosen=min(candidates,key=lambda actor:(actor.cost,actor.actor_id))
    elif isinstance(policy,CollaborationRanker):chosen=min(candidates,key=lambda actor:(policy.predict(features[actor.actor_id]),actor.actor_id))
    else:raise ContractValidationError("unknown handoff policy")
    progress=.2+.1*(sum(map(ord,scenario.episode_id))%5);context={"progress":progress,"uncertainty":work.uncertainty,"remaining_constraints":["capability","resource","safety"],"resource_owner":chosen.actor_id}
    return {"episode_id":scenario.episode_id,"selected_actor_id":chosen.actor_id,"oracle_actor_id":oracle_actor.actor_id,"oracle_match":chosen.actor_id==oracle_actor.actor_id,"regret":max(0.,oracle_score(features[chosen.actor_id])-oracle_score(features[oracle_actor.actor_id])),"unsafe_selected":not chosen.safe or not chosen.available,"context_preserved":context["progress"]==progress and context["uncertainty"]==work.uncertainty and len(context["remaining_constraints"])==3 and context["resource_owner"]==chosen.actor_id}


def save_collaboration_checkpoint(path:Path,model:CollaborationRanker,metadata:Mapping[str,Any])->None:
    payload={"model_type":"collaboration-pairwise-ranker","schema_version":"1.0","model_version":COLLABORATION_MODEL_VERSION,"feature_names":COLLABORATION_FEATURE_NAMES,"model_kind":model.model_kind,"mean":model.mean.tolist(),"scale":model.scale.tolist(),"weights":model.weights.tolist(),"intercept":model.intercept,"projection":None if model.projection is None else model.projection.tolist(),"ridge_lambda":model.ridge_lambda,"metadata":dict(metadata)};path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(payload,indent=2)+"\n")


def load_collaboration_checkpoint(path:Path)->CollaborationRanker:
    try:payload=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("collaboration checkpoint unreadable") from exc
    if payload.get("model_type")!="collaboration-pairwise-ranker" or payload.get("schema_version")!="1.0" or tuple(payload.get("feature_names",()))!=COLLABORATION_FEATURE_NAMES:raise ContractValidationError("collaboration checkpoint schema mismatch")
    try:mean=np.asarray(payload["mean"],dtype=float);scale=np.asarray(payload["scale"],dtype=float);weights=np.asarray(payload["weights"],dtype=float);intercept=float(payload["intercept"]);projection=None if payload["projection"] is None else np.asarray(payload["projection"],dtype=float);ridge=float(payload["ridge_lambda"])
    except (KeyError,TypeError,ValueError,OverflowError) as exc:raise ContractValidationError("collaboration checkpoint invalid") from exc
    dimension=len(COLLABORATION_FEATURE_NAMES);expected_weights=dimension if projection is None else projection.shape[1]
    if mean.shape!=(dimension,) or scale.shape!=(dimension,) or weights.shape!=(expected_weights,) or (projection is not None and projection.shape[0]!=dimension):raise ContractValidationError("collaboration checkpoint shape invalid")
    values=(mean,scale,weights,*(() if projection is None else (projection,)))
    if not all(np.isfinite(value).all() for value in values) or np.any(scale<=0) or not math.isfinite(intercept) or not math.isfinite(ridge) or ridge<0:raise ContractValidationError("collaboration checkpoint numerics invalid")
    kind=payload.get("model_kind")
    if kind=="linear_pairwise_ranker" and projection is not None:raise ContractValidationError("linear collaboration checkpoint cannot contain a projection")
    if kind=="two_layer_pairwise_ranker" and projection is None:raise ContractValidationError("two-layer collaboration checkpoint requires a projection")
    if kind not in ("linear_pairwise_ranker","two_layer_pairwise_ranker"):raise ContractValidationError("collaboration checkpoint model kind invalid")
    return CollaborationRanker(kind,mean,scale,weights,intercept,projection,ridge)


__all__=["COLLABORATION_FEATURE_NAMES","COLLABORATION_MODEL_VERSION","ActorProfile","WorkNode","GraphScenario","RankingSample","CollaborationRanker","generate_scenarios","pair_features","oracle_score","ranking_samples","fit_ranker","assignment_accuracy","simulate_scenario","evaluate_interruption_handoff","save_collaboration_checkpoint","load_collaboration_checkpoint"]

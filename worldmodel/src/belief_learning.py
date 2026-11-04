"""Learned temporal state inference from corrupted structured observations."""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from .contracts import ContractValidationError
from .datasets import ReplayDataset, Trajectory
from .learning import FeatureNormalizer, _action_vector, _position

BELIEF_MODEL_VERSION="0.1.0"
BELIEF_FEATURE_NAMES=tuple(
    name for lag in range(3) for name in (
        f"controlled_x_lag{lag}",f"controlled_y_lag{lag}",f"controlled_present_lag{lag}",
        f"reported_std_lag{lag}",f"age_steps_lag{lag}",f"confidence_lag{lag}",
        f"robot_x_lag{lag}",f"robot_y_lag{lag}")
)+("previous_command_dx","previous_command_dy","second_previous_command_dx","second_previous_command_dy","is_push","actuator_gain","payload_ratio","analytical_x_m","analytical_y_m")


@dataclass(frozen=True,slots=True)
class BeliefSample:
    episode_id:str; step_index:int; task_family:str; regime:str
    features:np.ndarray; target_position_m:tuple[float,float]
    last_observation_position_m:tuple[float,float]
    analytical_position_m:tuple[float,float]
    goal_position_m:tuple[float,float]
    risk_floor_m:float


@dataclass(frozen=True,slots=True)
class TemporalBeliefModel:
    weights:np.ndarray; intercept:np.ndarray; normalizer:FeatureNormalizer
    ridge_lambda:float; dataset_sha256:str

    @property
    def parameter_count(self)->int:return int(self.weights.size+self.intercept.size)
    def predict(self,sample:BeliefSample)->tuple[float,float]:
        residual=self.normalizer.transform(sample.features)@self.weights+self.intercept
        return float(sample.analytical_position_m[0]+residual[0]),float(sample.analytical_position_m[1]+residual[1])


@dataclass(frozen=True,slots=True)
class CalibratedBeliefEnsemble:
    members:tuple[TemporalBeliefModel,...]; conformal_multiplier:float
    target_coverage:float; dataset_sha256:str; ridge_lambda:float

    @property
    def parameter_count(self)->int:return sum(x.parameter_count for x in self.members)
    def predict(self,sample:BeliefSample)->dict[str,Any]:
        values=np.asarray([member.predict(sample) for member in self.members]);mean=values.mean(axis=0)
        disagreement=float(np.sqrt(np.var(values,axis=0,ddof=1).sum())) if len(values)>1 else 0.0
        raw=max(sample.risk_floor_m,disagreement,1e-6);radius=self.conformal_multiplier*raw
        return {"mean_position_m":(float(mean[0]),float(mean[1])),"disagreement_m":disagreement,"interval_radius_m":radius}


def _regime_measurements(trajectory:Trajectory,regime:str,seed:int)->list[dict[str,Any]]:
    rng=random.Random(seed);task=trajectory.task_family;controlled="object" if task=="push" else "robot"
    truths=[_position(step.prior_state,controlled) for step in trajectory.steps];robots=[_position(step.prior_state,"robot") for step in trajectory.steps];result=[]
    for index in range(len(trajectory.steps)):
        missing=False;delay=0;std=.004;confidence=.95;conflict=False
        if regime in ("train-mixed","validation-mixed"):
            std=rng.uniform(.002,.022);missing=rng.random()<.20;draw=rng.random();delay=2 if draw<.15 else (1 if draw<.32 else 0);conflict=rng.random()<.10;confidence=.5 if conflict else (.6 if missing else .88)
        elif regime=="clean-noise":std=.015;confidence=.9
        elif regime=="burst-missing":std=.006;missing=index%6 in (2,3);confidence=.55 if missing else .9
        elif regime=="delay-two":std=.008;delay=2;confidence=.75
        elif regime=="conflict":std=.008;conflict=index%4==1;confidence=.45 if conflict else .9
        elif regime=="combined":std=.02;missing=index%7 in (3,4);delay=2 if index%5 in (1,2) else 0;conflict=index%6==2;confidence=.4 if (missing or conflict) else .75
        else:raise ContractValidationError(f"unknown belief corruption regime {regime}")
        source=max(0,index-delay);position=None
        if not missing:
            base=truths[source];position=(base[0]+rng.gauss(0,std),base[1]+rng.gauss(0,std))
            if conflict:position=(position[0]+.075,position[1]-.05)
        robot=(robots[index][0]+rng.gauss(0,std*.35),robots[index][1]+rng.gauss(0,std*.35))
        result.append({"controlled":position,"robot":robot,"std":std,"age":index-source,"confidence":confidence,"missing":missing,"conflict":conflict})
    return result


def belief_samples(trajectories:Sequence[Trajectory],regime:str,*,seed:int)->tuple[BeliefSample,...]:
    samples=[]
    for trajectory_index,trajectory in enumerate(trajectories):
        measurements=_regime_measurements(trajectory,regime,seed+trajectory_index*1009);step0=trajectory.steps[0]
        gain=float(step0.embodiment.metadata["actuator_gain"]);payload=float(step0.embodiment.metadata["payload_ratio"]);is_push=float(trajectory.task_family=="push")
        controlled_id="object" if is_push else "robot";truths=[_position(step.prior_state,controlled_id) for step in trajectory.steps]
        for index,step in enumerate(trajectory.steps):
            values=[];available=[];maximum_std=0.;maximum_age=0;minimum_confidence=1.;missing_count=0
            for lag in range(3):
                source=max(0,index-lag);measurement=measurements[source];position=measurement["controlled"]
                present=float(position is not None);x,y=position if position is not None else (0.,0.)
                values.extend((x,y,present,measurement["std"],measurement["age"],measurement["confidence"],*measurement["robot"]))
                if position is not None:available.append((source,position))
                else:missing_count+=1
                maximum_std=max(maximum_std,measurement["std"]);maximum_age=max(maximum_age,measurement["age"]);minimum_confidence=min(minimum_confidence,measurement["confidence"])
            commands=[]
            for lag in (1,2):
                action_step=trajectory.steps[max(0,index-lag)];velocity,duration=_action_vector(action_step.action);commands.extend((velocity[0]*duration,velocity[1]*duration))
            last_index,last_position=max(available,key=lambda x:x[0]) if available else (0,truths[0])
            analytical=list(last_position)
            efficiency=1.0 if not is_push else .68
            for action_index in range(last_index,index):
                velocity,duration=_action_vector(trajectory.steps[action_index].action);analytical[0]+=velocity[0]*duration*gain*efficiency;analytical[1]+=velocity[1]*duration*gain*efficiency
            values.extend((*commands,is_push,gain,payload,analytical[0],analytical[1]))
            goal=step.goal["target_position"].si_value()
            risk=max(maximum_std,.014*missing_count,.020*maximum_age,.030*(1-minimum_confidence),1e-5)
            samples.append(BeliefSample(trajectory.episode_id,index,trajectory.task_family,regime,np.asarray(values,dtype=np.float64),truths[index],last_position,(analytical[0],analytical[1]),(goal[0],goal[1]),risk))
    return tuple(samples)


def online_belief_sample(*,episode_id:str,step_index:int,task_family:str,measurements:Sequence[Mapping[str,Any]],command_history:Sequence[tuple[float,float]],actuator_gain:float,payload_ratio:float,goal_position_m:tuple[float,float],target_position_m:tuple[float,float]=(0.,0.))->BeliefSample:
    """Tensorize a live observation/action history without privileged state."""
    if not measurements or step_index!=len(measurements)-1 or len(command_history)!=step_index:
        raise ContractValidationError("online belief history is misaligned")
    values=[];available=[];maximum_std=0.;maximum_age=0;minimum_confidence=1.;missing_count=0
    for lag in range(3):
        history_index=max(0,step_index-lag);measurement=measurements[history_index];position=measurement.get("controlled");robot=measurement.get("robot")
        if not isinstance(robot,(tuple,list)) or len(robot)!=2:raise ContractValidationError("online robot observation must be a 2-vector")
        present=float(position is not None);x,y=position if position is not None else (0.,0.);std=float(measurement["std"]);age=int(measurement["age"]);confidence=float(measurement["confidence"])
        values.extend((x,y,present,std,age,confidence,float(robot[0]),float(robot[1])))
        if position is not None:available.append((max(0,history_index-age),(float(position[0]),float(position[1]))))
        else:missing_count+=1
        maximum_std=max(maximum_std,std);maximum_age=max(maximum_age,age);minimum_confidence=min(minimum_confidence,confidence)
    commands=[]
    for lag in (1,2):
        command=command_history[max(0,step_index-lag)] if command_history else (0.,0.);commands.extend(command)
    source,last_position=max(available,key=lambda item:item[0]) if available else (0,(float(measurements[0]["robot"][0]),float(measurements[0]["robot"][1])))
    efficiency=1.0 if task_family=="reach" else .68;analytical=list(last_position)
    for dx,dy in command_history[source:step_index]:analytical[0]+=dx*actuator_gain*efficiency;analytical[1]+=dy*actuator_gain*efficiency
    is_push=float(task_family=="push");values.extend((*commands,is_push,actuator_gain,payload_ratio,analytical[0],analytical[1]));risk=max(maximum_std,.014*missing_count,.020*maximum_age,.030*(1-minimum_confidence),1e-5)
    return BeliefSample(episode_id,step_index,task_family,"online-combined",np.asarray(values,dtype=np.float64),target_position_m,last_position,(analytical[0],analytical[1]),goal_position_m,risk)


def fit_temporal_belief(samples:Sequence[BeliefSample],*,ridge_lambda:float,dataset_sha256:str)->TemporalBeliefModel:
    if not samples or ridge_lambda<0 or not math.isfinite(ridge_lambda):raise ContractValidationError("belief training inputs are invalid")
    features=np.stack([x.features for x in samples]);targets=np.asarray([(x.target_position_m[0]-x.analytical_position_m[0],x.target_position_m[1]-x.analytical_position_m[1]) for x in samples]);normalizer=FeatureNormalizer.fit(features);x=normalizer.transform(features);aug=np.column_stack((np.ones(len(x)),x));penalty=np.eye(aug.shape[1])*ridge_lambda;penalty[0,0]=0
    coefficients=np.linalg.pinv(aug.T@aug+penalty)@(aug.T@targets)
    return TemporalBeliefModel(coefficients[1:],coefficients[0],normalizer,ridge_lambda,dataset_sha256)


def evaluate_belief(model:Any,samples:Sequence[BeliefSample])->dict[str,Any]:
    learned=[];last=[];analytical=[];coverage=[];radii=[]
    for sample in samples:
        prediction=model.predict(sample);mean=prediction["mean_position_m"] if isinstance(prediction,dict) else prediction
        learned.append(math.dist(mean,sample.target_position_m));last.append(math.dist(sample.last_observation_position_m,sample.target_position_m));analytical.append(math.dist(sample.analytical_position_m,sample.target_position_m))
        if isinstance(prediction,dict):radii.append(prediction["interval_radius_m"]);coverage.append(learned[-1]<=radii[-1])
    rmse=lambda values:math.sqrt(sum(x*x for x in values)/len(values))
    return {"samples":len(samples),"learned_rmse_m":rmse(learned),"last_observation_rmse_m":rmse(last),"analytical_filter_rmse_m":rmse(analytical),"learned_mae_m":statistics_mean(learned),"coverage":sum(coverage)/len(coverage) if coverage else None,"mean_radius_m":statistics_mean(radii) if radii else None}


def statistics_mean(values:Sequence[float])->float:return sum(values)/len(values)


def train_calibrated_belief(replay:ReplayDataset,*,ridge_candidates:Sequence[float],member_count:int,seed:int,target_coverage:float=.9)->tuple[CalibratedBeliefEnsemble,tuple[dict[str,float],...]]:
    train=belief_samples(replay.trajectories("train"),"train-mixed",seed=seed);validation=belief_samples(replay.trajectories("validation"),"validation-mixed",seed=seed+1);trace=[];models=[]
    for value in ridge_candidates:
        model=fit_temporal_belief(train,ridge_lambda=value,dataset_sha256=replay.manifest.record_sha256);metric=evaluate_belief(model,validation)["learned_rmse_m"];models.append(model);trace.append({"ridge_lambda":value,"validation_rmse_m":metric})
    index=min(range(len(models)),key=lambda i:(trace[i]["validation_rmse_m"],trace[i]["ridge_lambda"]));selected=models[index];rng=random.Random(seed+2);episode_ids=sorted({x.episode_id for x in train});members=[]
    for _ in range(member_count):
        chosen=[rng.choice(episode_ids) for _ in episode_ids];bootstrap=tuple(sample for episode in chosen for sample in train if sample.episode_id==episode);members.append(fit_temporal_belief(bootstrap,ridge_lambda=selected.ridge_lambda,dataset_sha256=replay.manifest.record_sha256))
    provisional=CalibratedBeliefEnsemble(tuple(members),1.,target_coverage,replay.manifest.record_sha256,selected.ridge_lambda);ratios=[]
    for sample in validation:
        prediction=provisional.predict(sample);error=math.dist(prediction["mean_position_m"],sample.target_position_m);raw=max(sample.risk_floor_m,prediction["disagreement_m"],1e-6);ratios.append(error/raw)
    ratios.sort();quantile=min(len(ratios)-1,max(0,math.ceil(target_coverage*(len(ratios)+1))-1));multiplier=max(ratios[quantile],1e-6)
    return CalibratedBeliefEnsemble(tuple(members),multiplier,target_coverage,replay.manifest.record_sha256,selected.ridge_lambda),tuple(trace)


def save_belief_checkpoint(path:Path,model:CalibratedBeliefEnsemble,training:Mapping[str,Any])->None:
    payload={"model_type":"calibrated-temporal-belief-ensemble","schema_version":"1.0","dataset_sha256":model.dataset_sha256,"feature_names":BELIEF_FEATURE_NAMES,"ridge_lambda":model.ridge_lambda,"target_coverage":model.target_coverage,"conformal_multiplier":model.conformal_multiplier,"members":[{"weights":x.weights.tolist(),"intercept":x.intercept.tolist(),"mean":x.normalizer.mean.tolist(),"scale":x.normalizer.scale.tolist()} for x in model.members],"training":dict(training)};path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8")


def load_belief_checkpoint(path:Path,*,expected_dataset_sha256:str|None=None)->CalibratedBeliefEnsemble:
    try:payload=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("belief checkpoint is unreadable") from exc
    if not isinstance(payload,dict):raise ContractValidationError("belief checkpoint root must be an object")
    sha=payload.get("dataset_sha256","")
    if payload.get("model_type")!="calibrated-temporal-belief-ensemble" or payload.get("schema_version")!="1.0" or tuple(payload.get("feature_names",()))!=BELIEF_FEATURE_NAMES:raise ContractValidationError("belief checkpoint schema mismatch")
    if not isinstance(sha,str) or len(sha)!=64 or any(char not in "0123456789abcdef" for char in sha):raise ContractValidationError("belief checkpoint dataset digest invalid")
    if expected_dataset_sha256 is not None and sha!=expected_dataset_sha256:raise ContractValidationError("belief checkpoint lineage mismatch")
    try:
        ridge=float(payload["ridge_lambda"]);target=float(payload["target_coverage"]);multiplier=float(payload["conformal_multiplier"]);raw_members=payload["members"]
    except (KeyError,TypeError,ValueError,OverflowError) as exc:raise ContractValidationError("belief checkpoint metadata invalid") from exc
    if not math.isfinite(ridge) or ridge<0 or not math.isfinite(target) or not 0<target<=1 or not math.isfinite(multiplier) or multiplier<=0:raise ContractValidationError("belief checkpoint ensemble/calibration invalid")
    if not isinstance(raw_members,list):raise ContractValidationError("belief checkpoint members invalid")
    members=[];dimension=len(BELIEF_FEATURE_NAMES)
    for item in raw_members:
        try:
            weights=np.asarray(item["weights"],dtype=float);intercept=np.asarray(item["intercept"],dtype=float);mean=np.asarray(item["mean"],dtype=float);scale=np.asarray(item["scale"],dtype=float)
        except (KeyError,TypeError,ValueError,OverflowError) as exc:raise ContractValidationError("belief checkpoint member invalid") from exc
        if weights.shape!=(dimension,2) or intercept.shape!=(2,) or mean.shape!=(dimension,) or scale.shape!=(dimension,):raise ContractValidationError("belief checkpoint tensor shape invalid")
        if not all(np.isfinite(value).all() for value in (weights,intercept,mean,scale)) or np.any(scale<=0):raise ContractValidationError("belief checkpoint numerics invalid")
        model=TemporalBeliefModel(weights,intercept,FeatureNormalizer(mean,scale),ridge,sha)
        members.append(model)
    if len(members)<3:raise ContractValidationError("belief checkpoint ensemble/calibration invalid")
    return CalibratedBeliefEnsemble(tuple(members),multiplier,target,sha,ridge)


__all__=["BELIEF_FEATURE_NAMES","BELIEF_MODEL_VERSION","BeliefSample","TemporalBeliefModel","CalibratedBeliefEnsemble","belief_samples","online_belief_sample","fit_temporal_belief","evaluate_belief","train_calibrated_belief","save_belief_checkpoint","load_belief_checkpoint"]

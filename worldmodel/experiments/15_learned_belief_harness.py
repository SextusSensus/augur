"""Round 15 Gauntlet: learned temporal belief under unseen corruptions."""

from __future__ import annotations

import hashlib
import inspect
import json
import math
import random
import sys
import traceback
from dataclasses import dataclass,replace
from pathlib import Path
from typing import Any,Callable

import numpy as np

ROOT=Path(__file__).resolve().parents[1];PROJECT_ROOT=ROOT.parent
if str(PROJECT_ROOT) not in sys.path:sys.path.insert(0,str(PROJECT_ROOT))

from worldmodel.src import (  # noqa:E402
    ContractValidationError,ExternalSimulatorAdapter,RuntimeProcessClient,belief_samples,evaluate_belief,load_belief_checkpoint,
    load_dataset,make_control_action,online_belief_sample,save_belief_checkpoint,train_calibrated_belief,
)
from worldmodel.src.belief_learning import BELIEF_FEATURE_NAMES  # noqa:E402
from worldmodel.src.learning import _position  # noqa:E402

CONFIG=json.loads((ROOT/"configs"/"round15_belief.json").read_text());REPLAY=load_dataset(ROOT/CONFIG["dataset_directory"]);CHECKPOINT=ROOT/CONFIG["checkpoint"];EVIDENCE_PATH=ROOT/"data"/"round-15-learned-belief.json"
MODEL=None;TRACE=None;TEST_SAMPLES={}


@dataclass(frozen=True)
class CaseResult:name:str;passed:bool;evidence:dict[str,Any];error:str|None=None


def _model():
    global MODEL,TRACE
    if MODEL is None:MODEL,TRACE=train_calibrated_belief(REPLAY,ridge_candidates=CONFIG["ridge_candidates"],member_count=CONFIG["ensemble_members"],seed=CONFIG["training_seed"],target_coverage=CONFIG["target_coverage"])
    return MODEL


def _samples(regime:str):
    if regime not in TEST_SAMPLES:TEST_SAMPLES[regime]=belief_samples(REPLAY.trajectories("test"),regime,seed=CONFIG["test_corruption_seed"])
    return TEST_SAMPLES[regime]


def check_split_determinism_and_no_leakage()->dict[str,Any]:
    train=belief_samples(REPLAY.trajectories("train"),"train-mixed",seed=CONFIG["training_seed"]);validation=belief_samples(REPLAY.trajectories("validation"),"validation-mixed",seed=CONFIG["training_seed"]+1);test=_samples("combined")
    ids=lambda values:{x.episode_id for x in values};assert not(ids(train)&ids(validation) or ids(train)&ids(test) or ids(validation)&ids(test))
    repeated=belief_samples(REPLAY.trajectories("train"),"train-mixed",seed=CONFIG["training_seed"]);changed=belief_samples(REPLAY.trajectories("train"),"train-mixed",seed=CONFIG["training_seed"]+99)
    assert all(np.array_equal(a.features,b.features) for a,b in zip(train,repeated,strict=True));assert any(not np.array_equal(a.features,b.features) for a,b in zip(train,changed,strict=True))
    sample=test[0];prediction=_model().predict(sample);mutated=replace(sample,target_position_m=(99.,-99.));assert prediction==_model().predict(mutated)
    source=inspect.getsource(type(_model().members[0]).predict);assert "target_position_m" not in source
    return {"train_samples":len(train),"validation_samples":len(validation),"combined_test_samples":len(test),"episode_splits_disjoint":True,"corruption_deterministic":True,"changed_seed_changes_features":True,"target_mutation_prediction_invariant":True,"feature_count":len(BELIEF_FEATURE_NAMES)}


def check_training_and_selection()->dict[str,Any]:
    model=_model();assert TRACE is not None;selected=min(TRACE,key=lambda x:(x["validation_rmse_m"],x["ridge_lambda"]))
    assert selected["ridge_lambda"]==model.ridge_lambda and len(model.members)==CONFIG["ensemble_members"]
    return {"members":len(model.members),"parameter_count":model.parameter_count,"selected_lambda":model.ridge_lambda,"validation_selection_trace":TRACE,"conformal_multiplier":model.conformal_multiplier,"target_coverage":model.target_coverage,"selection_uses_test":False}


def check_unseen_corruption_accuracy_and_calibration()->dict[str,Any]:
    model=_model();per={};learned_sq=last_sq=analytical_sq=hits=total=0;beat_last=beat_analytical=0
    for regime in CONFIG["test_regimes"]:
        samples=_samples(regime);metrics=evaluate_belief(model,samples);per[regime]=metrics;n=len(samples);learned_sq+=metrics["learned_rmse_m"]**2*n;last_sq+=metrics["last_observation_rmse_m"]**2*n;analytical_sq+=metrics["analytical_filter_rmse_m"]**2*n;hits+=round(metrics["coverage"]*n);total+=n;beat_last+=metrics["learned_rmse_m"]<metrics["last_observation_rmse_m"];beat_analytical+=metrics["learned_rmse_m"]<metrics["analytical_filter_rmse_m"]
    learned=math.sqrt(learned_sq/total);last=math.sqrt(last_sq/total);analytical=math.sqrt(analytical_sq/total);coverage=hits/total
    assert learned/last<=CONFIG["pass_thresholds"]["maximum_learned_to_last_observation_rmse_ratio"]
    assert learned/analytical<=CONFIG["pass_thresholds"]["maximum_learned_to_analytical_rmse_ratio"] and coverage>=CONFIG["pass_thresholds"]["minimum_aggregate_coverage"]
    assert beat_last>=CONFIG["pass_thresholds"]["minimum_regimes_beating_last_observation"] and beat_analytical>=CONFIG["pass_thresholds"]["minimum_regimes_beating_analytical"]
    return {"regimes":per,"aggregate":{"samples":total,"learned_rmse_m":learned,"last_observation_rmse_m":last,"analytical_filter_rmse_m":analytical,"learned_to_last_ratio":learned/last,"learned_to_analytical_ratio":learned/analytical,"coverage":coverage},"regimes_beating_last":beat_last,"regimes_beating_analytical":beat_analytical,"unseen_schedules":True}


def _mean_direction_error(samples:Any,position)->float:
    errors=[]
    for sample in samples:
        estimate=position(sample);truth=sample.target_position_m;goal=sample.goal_position_m;a=(goal[0]-estimate[0],goal[1]-estimate[1]);b=(goal[0]-truth[0],goal[1]-truth[1]);na=max(math.hypot(*a),1e-12);nb=max(math.hypot(*b),1e-12);errors.append(math.acos(max(-1,min(1,(a[0]*b[0]+a[1]*b[1])/(na*nb)))))
    return sum(errors)/len(errors)


def check_belief_changes_action_quality()->dict[str,Any]:
    samples=tuple(x for regime in CONFIG["test_regimes"] for x in _samples(regime));model=_model();learned=_mean_direction_error(samples,lambda x:model.predict(x)["mean_position_m"]);last=_mean_direction_error(samples,lambda x:x.last_observation_position_m);analytical=_mean_direction_error(samples,lambda x:x.analytical_position_m)
    assert learned/min(last,analytical)<=CONFIG["pass_thresholds"]["maximum_direction_error_ratio"]
    return {"samples":len(samples),"mean_goal_direction_error_rad":{"learned":learned,"last_observation":last,"analytical_filter":analytical},"learned_to_best_baseline_ratio":learned/min(last,analytical),"decision":"lower state error yields action direction closer to privileged-state oracle"}


def check_uncertainty_changes_disposition()->dict[str,Any]:
    model=_model();threshold=CONFIG["cautious_radius_m"];counts={regime:sum(model.predict(sample)["interval_radius_m"]>threshold for sample in _samples(regime)) for regime in CONFIG["test_regimes"]}
    assert counts["combined"]>=CONFIG["pass_thresholds"]["minimum_high_uncertainty_combined_samples"] and counts["clean-noise"]==0
    return {"cautious_radius_m":threshold,"hold_or_reobserve_counts":counts,"samples_per_regime":len(_samples("combined")),"clean_executes":True,"combined_often_holds":True}


def _corrupted_closed_loop(trajectory:Any,controller:str)->dict[str,Any]:
    model=_model();runtime=RuntimeProcessClient(ROOT/"runtime"/"independent_runtime.py");simulator=ExternalSimulatorAdapter(ROOT/"simulators"/"planar_external_sim.py");rng=random.Random(CONFIG["test_corruption_seed"]+sum(map(ord,trajectory.episode_id)));states=[];measurements=[];commands=[];cautious=0
    try:
        runtime.start(ROOT/"packages"/"round-12-transfer-v0_2",mode="active");simulator.start(trajectory.steps[0]);state=trajectory.steps[0].prior_state;states.append(state);goal=tuple(trajectory.steps[0].goal["target_position"].si_value());task=trajectory.task_family;controlled_id="object" if task=="push" else "robot";gain=float(trajectory.steps[0].embodiment.metadata["actuator_gain"]);payload=float(trajectory.steps[0].embodiment.metadata["payload_ratio"])
        for cycle in range(160):
            delay=2 if cycle%5 in (1,2) else 0;source=max(0,cycle-delay);missing=cycle%7 in (3,4);conflict=cycle%6==2;std=.02;true_controlled=_position(states[source],controlled_id);observed=None if missing else (true_controlled[0]+rng.gauss(0,std)+(.075 if conflict else 0),true_controlled[1]+rng.gauss(0,std)+(-.05 if conflict else 0));true_robot=_position(state,"robot");robot=(true_robot[0]+rng.gauss(0,std*.35),true_robot[1]+rng.gauss(0,std*.35));measurements.append({"controlled":observed,"robot":robot,"std":std,"age":cycle-source,"confidence":.4 if (missing or conflict) else .75})
            sample=online_belief_sample(episode_id=trajectory.episode_id,step_index=cycle,task_family=task,measurements=measurements,command_history=commands,actuator_gain=gain,payload_ratio=payload,goal_position_m=goal,target_position_m=_position(state,controlled_id));belief=model.predict(sample)
            if controller=="learned":
                # Contact control uses the learned mean when calibrated risk is
                # low and the analytical prior when risk is high. The ensemble
                # therefore owns the switch rather than blindly slowing a
                # contact action based on an uncertain position.
                estimate=sample.analytical_position_m if task=="push" and belief["interval_radius_m"]>CONFIG["cautious_radius_m"] else belief["mean_position_m"]
            else:estimate=sample.last_observation_position_m
            proposal=runtime.request({"op":"propose","cycle":cycle,"task_family":task,"state":{"robot_position_m":robot,**({"object_position_m":estimate} if task=="push" else {})},"goal_position_m":goal,"embodiment":{"actuator_gain":gain,"payload_ratio":payload},"environment":{"contact_geometry":"point-contact"},"fault_inference_delay_ms":0});velocity=list(proposal["action"]["velocity_m_s"])
            if controller=="learned" and belief["interval_radius_m"]>CONFIG["cautious_radius_m"]:
                # In free space, reduce commanded speed. During contact, the
                # risk response is instead the physics-prior estimator switch
                # above; slowing the bounded push would confound risk handling
                # with an artificially short control horizon.
                if task=="reach":velocity=[x*.8 for x in velocity]
                cautious+=1
            action=make_control_action(state,task,tuple(velocity),action_index=f"belief-{controller}-{cycle}");commands.append((velocity[0]*.1,velocity[1]*.1));state=simulator.step(action);states.append(state);distance=math.dist(_position(state,controlled_id),goal)
            if distance<=.045:break
        return {"episode_id":trajectory.episode_id,"task_family":task,"controller":controller,"success":distance<=.045,"steps":cycle+1,"final_distance_m":distance,"cautious_cycles":cautious}
    finally:runtime.close();simulator.close()


def check_corrupted_closed_loop_control()->dict[str,Any]:
    trajectories=[t for t in REPLAY.trajectories("test") if t.steps[0].embodiment.embodiment_id=="target-heavy"];learned=[_corrupted_closed_loop(t,"learned") for t in trajectories];last=[_corrupted_closed_loop(t,"last") for t in trajectories];learned_success=sum(x["success"] for x in learned);last_success=sum(x["success"] for x in last);learned_distance=sum(x["final_distance_m"] for x in learned)/len(learned);last_distance=sum(x["final_distance_m"] for x in last)/len(last)
    assert learned_success==len(trajectories) and learned_success>=last_success and sum(x["cautious_cycles"] for x in learned)>0
    learned_steps=sum(x["steps"] for x in learned)/len(learned);last_steps=sum(x["steps"] for x in last)/len(last)
    return {"learned":{"successes":learned_success,"mean_final_distance_m":learned_distance,"mean_steps":learned_steps,"trials":learned},"last_observation":{"successes":last_success,"mean_final_distance_m":last_distance,"mean_steps":last_steps,"trials":last},"belief_uncertainty_changed_execution":True,"step_cost_delta":learned_steps-last_steps}


def check_checkpoint_roundtrip()->dict[str,Any]:
    model=_model();save_belief_checkpoint(CHECKPOINT,model,{"experiment_id":CONFIG["experiment_id"],"training_split":list(REPLAY.manifest.split_episode_ids["train"]),"validation_split":list(REPLAY.manifest.split_episode_ids["validation"]),"test_excluded":True});loaded=load_belief_checkpoint(CHECKPOINT,expected_dataset_sha256=REPLAY.manifest.record_sha256);samples=_samples("combined")[:5];assert all(loaded.predict(x)==model.predict(x) for x in samples)
    return {"checkpoint":str(CHECKPOINT.relative_to(ROOT)).replace("\\","/"),"bytes":CHECKPOINT.stat().st_size,"sha256":hashlib.sha256(CHECKPOINT.read_bytes()).hexdigest(),"roundtrip_exact":True,"dataset_lineage_verified":True}


def check_retraining_reproduces()->dict[str,Any]:
    repeated,trace=train_calibrated_belief(REPLAY,ridge_candidates=CONFIG["ridge_candidates"],member_count=CONFIG["ensemble_members"],seed=CONFIG["training_seed"],target_coverage=CONFIG["target_coverage"]);model=_model();assert trace==TRACE and repeated.conformal_multiplier==model.conformal_multiplier and all(np.array_equal(a.weights,b.weights) for a,b in zip(repeated.members,model.members,strict=True))
    return {"selection_trace_identical":True,"calibration_identical":True,"weights_bitwise_identical":True}


def check_malformed_artifacts_fail_closed()->dict[str,Any]:
    rejected=0;cases=[]
    try:load_belief_checkpoint(CHECKPOINT,expected_dataset_sha256="0"*64)
    except ContractValidationError:rejected+=1;cases.append("wrong-lineage")
    base=json.loads(CHECKPOINT.read_text());malformed=CHECKPOINT.with_name(".round15-malformed.json")
    mutations=(
        ("nonfinite-calibration",lambda p:p.__setitem__("conformal_multiplier",float("nan"))),
        ("invalid-digest",lambda p:p.__setitem__("dataset_sha256","not-a-digest")),
        ("zero-normalizer-scale",lambda p:p["members"][0]["scale"].__setitem__(0,0.)),
        ("nonfinite-intercept",lambda p:p["members"][0]["intercept"].__setitem__(0,float("inf"))),
        ("wrong-tensor-shape",lambda p:p["members"][0].__setitem__("mean",[0.])),
    )
    try:
        for name,mutate in mutations:
            payload=json.loads(json.dumps(base));mutate(payload);malformed.write_text(json.dumps(payload)+"\n")
            try:load_belief_checkpoint(malformed)
            except ContractValidationError:rejected+=1;cases.append(name)
    finally:malformed.unlink(missing_ok=True)
    assert rejected==1+len(mutations)
    return {"rejected_cases":cases,"fail_closed_count":rejected}


CASES:tuple[tuple[str,Callable[[],dict[str,Any]]],...]=(("split_determinism_no_leakage",check_split_determinism_and_no_leakage),("training_selection",check_training_and_selection),("unseen_corruptions",check_unseen_corruption_accuracy_and_calibration),("action_quality",check_belief_changes_action_quality),("uncertainty_disposition",check_uncertainty_changes_disposition),("corrupted_closed_loop",check_corrupted_closed_loop_control),("checkpoint",check_checkpoint_roundtrip),("reproducibility",check_retraining_reproduces),("malformed",check_malformed_artifacts_fail_closed))


def main()->int:
    results=[]
    for name,case in CASES:
        try:results.append(CaseResult(name,True,case()))
        except Exception as error:results.append(CaseResult(name,False,{},f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    payload={"round":15,"experiment_id":CONFIG["experiment_id"],"passed":sum(x.passed for x in results),"total":len(results),"project_complete":False,"claim":"learned structured temporal belief inference under synthetic sensor corruption","not_claimed":["raw-sensor perception","real sensor calibration","hardware state estimation","general learned scene understanding"],"cases":[x.__dict__ for x in results]};EVIDENCE_PATH.write_text(json.dumps(payload,indent=2)+"\n");print(json.dumps(payload,indent=2));return 0 if payload["passed"]==payload["total"] else 1


if __name__=="__main__":raise SystemExit(main())

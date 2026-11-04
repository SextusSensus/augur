"""Round 14 Gauntlet: frozen broad evaluation, ablations, and completion audit."""

from __future__ import annotations

import json
import math
import random
import statistics
import sys
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

ROOT=Path(__file__).resolve().parents[1]; PROJECT_ROOT=ROOT.parent
if str(PROJECT_ROOT) not in sys.path: sys.path.insert(0,str(PROJECT_ROOT))

from worldmodel.src import (  # noqa: E402
    ContractValidationError, ExternalSimulatorAdapter, RuntimeProcessClient, evaluate_embodiment_model,
    generate_transfer_benchmark, load_dataset, load_embodiment_checkpoint,
    make_control_action, select_embodiment_model, steps_for,
)
from worldmodel.src.learning import _position  # noqa: E402

CONFIG=json.loads((ROOT/"configs"/"round14_broad_evaluation.json").read_text())
PACKAGE=ROOT/CONFIG["frozen_package"]; RUNTIME=ROOT/CONFIG["runtime"]
REFERENCE=ROOT/CONFIG["reference_simulator"]; PYBULLET=ROOT/CONFIG["third_party_simulator"]
TRAINING=load_dataset(ROOT/CONFIG["training_dataset"]); EVIDENCE_PATH=ROOT/"data"/"round-14-broad-evaluation.json"
MODEL=load_embodiment_checkpoint(PACKAGE/"model"/"weights.json",expected_dataset_sha256=TRAINING.manifest.record_sha256)
SOURCE=("source-light","source-medium")


@dataclass(frozen=True)
class CaseResult:
    name:str; passed:bool; evidence:dict[str,Any]; error:str|None=None


def _bootstrap_mean_interval(values:list[float],samples:int,seed:int=1400)->list[float]:
    rng=random.Random(seed); means=[]
    for _ in range(samples): means.append(statistics.mean(rng.choice(values) for _ in values))
    means.sort(); return [means[math.floor(.025*len(means))],means[min(len(means)-1,math.ceil(.975*len(means))-1)]]


def _wilson(successes:int,total:int,z:float=1.959963984540054)->list[float]:
    p=successes/total; denominator=1+z*z/total; center=(p+z*z/(2*total))/denominator
    radius=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/denominator
    return [center-radius,center+radius]


def _episode_errors(model:Any,trajectories:tuple[Any,...])->list[float]:
    values=[]
    for trajectory in trajectories:
        errors=[]
        for step in trajectory.steps:
            entity="object" if step.action.verb=="push_velocity" else "robot"
            errors.append(math.dist(model.predict_position(step),_position(step.next_state,entity)))
        values.append(math.sqrt(sum(x*x for x in errors)/len(errors)))
    return values


def check_frozen_multiseed_prediction()->dict[str,Any]:
    baseline,_=select_embodiment_model(steps_for(TRAINING,"train",SOURCE),steps_for(TRAINING,"validation",SOURCE),conditioned=False,dataset_sha256=TRAINING.manifest.record_sha256,ridge_candidates=(0,1e-6,1e-4,.01,.1,1))
    seed_results=[]; all_model=[]; all_baseline=[]; coverage_hits=0; coverage_total=0
    radius=json.loads((PACKAGE/"evidence"/"evaluation_report.json").read_text())["metrics"]["source_validation_interval_radius_m"]
    for seed in CONFIG["fresh_evaluation_seeds"]:
        trajectories,manifest=generate_transfer_benchmark(seed=seed); replay=TRAINING.__class__(trajectories,manifest); test=replay.steps("test")
        model_metrics=evaluate_embodiment_model(MODEL,test); baseline_metrics=evaluate_embodiment_model(baseline,test)
        episode_model=_episode_errors(MODEL,replay.trajectories("test")); episode_baseline=_episode_errors(baseline,replay.trajectories("test")); all_model.extend(episode_model);all_baseline.extend(episode_baseline)
        for step in test:
            entity="object" if step.action.verb=="push_velocity" else "robot"; error=math.dist(MODEL.predict_position(step),_position(step.next_state,entity));coverage_hits+=error<=radius;coverage_total+=1
        seed_results.append({"seed":seed,"record_sha256":manifest.record_sha256,"episodes":len(replay.trajectories("test")),"model_rmse_m":model_metrics["rmse_m"],"unconditioned_rmse_m":baseline_metrics["rmse_m"],"ratio":model_metrics["rmse_m"]/baseline_metrics["rmse_m"]})
    aggregate_model=math.sqrt(sum(x*x for x in all_model)/len(all_model));aggregate_baseline=math.sqrt(sum(x*x for x in all_baseline)/len(all_baseline));ratio=aggregate_model/aggregate_baseline;coverage=coverage_hits/coverage_total
    assert ratio<=CONFIG["pass_thresholds"]["maximum_conditioned_to_unconditioned_rmse_ratio"]
    assert coverage>=CONFIG["pass_thresholds"]["minimum_multiseed_interval_coverage"]
    return {"frozen_run_id":"33f5ef7c796b20fc","new_training_performed":False,"seeds":seed_results,"test_episodes":len(all_model),"aggregate_episode_rmse_m":{"conditioned":aggregate_model,"unconditioned":aggregate_baseline,"ratio":ratio},"mean_conditioned_episode_rmse_m":statistics.mean(all_model),"mean_conditioned_episode_rmse_95pct_bootstrap_ci_m":_bootstrap_mean_interval(all_model,CONFIG["bootstrap_samples"]),"source_calibrated_radius_m":radius,"fresh_seed_step_coverage":coverage,"coverage_steps":coverage_total}


def _request(state:Any,trajectory:Any,cycle:int,geometry:str)->dict[str,Any]:
    step=trajectory.steps[0];task=trajectory.task_family
    return {"op":"propose","cycle":cycle,"task_family":task,"state":{"robot_position_m":_position(state,"robot"),**({"object_position_m":_position(state,"object")} if task=="push" else {})},"goal_position_m":step.goal["target_position"].si_value(),"embodiment":{"actuator_gain":step.embodiment.metadata["actuator_gain"],"payload_ratio":step.embodiment.metadata["payload_ratio"]},"environment":{"contact_geometry":geometry},"fault_inference_delay_ms":0}


def _run(trajectory:Any,simulator_path:Path,controller:str,geometry:str,max_steps:int)->dict[str,Any]:
    simulator=ExternalSimulatorAdapter(simulator_path);runtime=RuntimeProcessClient(RUNTIME) if controller=="runtime" else None
    try:
        if runtime:runtime.start(PACKAGE,mode="active",latency_budget_ms=20)
        initialized=simulator.start(trajectory.steps[0]);state=trajectory.steps[0].prior_state;goal=tuple(trajectory.steps[0].goal["target_position"].si_value());controlled=_position(state,"object" if trajectory.task_family=="push" else "robot");stops=0
        for cycle in range(max_steps):
            if runtime:
                proposal=runtime.request(_request(state,trajectory,cycle,geometry))
                if not proposal["execute"]:stops+=1;break
                velocity=tuple(proposal["action"]["velocity_m_s"])
            else:
                delta=(goal[0]-controlled[0],goal[1]-controlled[1]);norm=max(math.hypot(*delta),1e-12);velocity=(.6*delta[0]/norm,.6*delta[1]/norm)
            action=make_control_action(state,trajectory.task_family,velocity,action_index=f"{controller}-{cycle}")
            try: state=simulator.step(action)
            except ContractValidationError as error:
                stops+=1; simulator_rejection=str(error); break
            controlled=_position(state,"object" if trajectory.task_family=="push" else "robot")
            if math.dist(controlled,goal)<=CONFIG["success_tolerance_m"]:break
        distance=math.dist(controlled,goal)
        return {"episode_id":trajectory.episode_id,"embodiment":trajectory.steps[0].embodiment.embodiment_id,"task_family":trajectory.task_family,"success":distance<=CONFIG["success_tolerance_m"],"steps":cycle+1,"final_distance_m":distance,"safety_stops":stops,"simulator_rejection":locals().get("simulator_rejection"),"engine":initialized.get("engine","reference")}
    finally:
        if runtime:runtime.close()
        simulator.close()


def _summary(results:list[dict[str,Any]])->dict[str,Any]:
    successes=sum(x["success"] for x in results);return {"runs":len(results),"successes":successes,"success_rate":successes/len(results),"wilson_95pct":_wilson(successes,len(results)),"mean_steps":statistics.mean(x["steps"] for x in results),"mean_final_distance_m":statistics.mean(x["final_distance_m"] for x in results),"safety_stops":sum(x["safety_stops"] for x in results),"by_task":{task:sum(x["success"] for x in results if x["task_family"]==task)/sum(x["task_family"]==task for x in results) for task in ("reach","push")},"by_embodiment":{emb:sum(x["success"] for x in results if x["embodiment"]==emb)/sum(x["embodiment"]==emb for x in results) for emb in sorted({x["embodiment"] for x in results})}}


CONTROL_RESULTS:dict[str,Any]={}


def check_broad_closed_loop_and_baseline()->dict[str,Any]:
    trajectories=list(TRAINING.trajectories("test"));reference=[_run(t,REFERENCE,"runtime","point-contact",CONFIG["maximum_reference_steps"]) for t in trajectories];pybullet=[_run(t,PYBULLET,"runtime","sphere-contact",CONFIG["maximum_pybullet_steps"]) for t in trajectories];reactive=[_run(t,PYBULLET,"reactive","sphere-contact",CONFIG["maximum_pybullet_steps"]) for t in trajectories]
    summaries={"reference_runtime":_summary(reference),"pybullet_runtime":_summary(pybullet),"pybullet_reactive":_summary(reactive)};advantage=summaries["pybullet_runtime"]["success_rate"]-summaries["pybullet_reactive"]["success_rate"]
    assert summaries["reference_runtime"]["success_rate"]>=CONFIG["pass_thresholds"]["minimum_reference_success_rate"]
    assert summaries["pybullet_runtime"]["success_rate"]>=CONFIG["pass_thresholds"]["minimum_pybullet_success_rate"]
    assert advantage>=CONFIG["pass_thresholds"]["minimum_pybullet_advantage_over_reactive"]
    assert summaries["reference_runtime"]["safety_stops"]+summaries["pybullet_runtime"]["safety_stops"]<=CONFIG["pass_thresholds"]["maximum_nominal_safety_stops"]
    CONTROL_RESULTS.update({"reference":reference,"pybullet":pybullet,"reactive":reactive})
    return {"summaries":summaries,"pybullet_success_advantage":advantage,"trials":{"reference_runtime":reference,"pybullet_runtime":pybullet,"pybullet_reactive":reactive}}


def check_contact_geometry_ablation()->dict[str,Any]:
    pushes=[t for t in TRAINING.trajectories("test") if t.task_family=="push"]
    correct=[x for x in CONTROL_RESULTS.get("pybullet",[]) if x["task_family"]=="push"]
    if not correct:correct=[_run(t,PYBULLET,"runtime","sphere-contact",CONFIG["maximum_pybullet_steps"]) for t in pushes]
    ablated=[_run(t,PYBULLET,"runtime","point-contact",CONFIG["maximum_pybullet_steps"]) for t in pushes]
    correct_rate=sum(x["success"] for x in correct)/len(correct);ablated_rate=sum(x["success"] for x in ablated)/len(ablated);advantage=correct_rate-ablated_rate
    assert advantage>=CONFIG["pass_thresholds"]["minimum_geometry_descriptor_advantage"]
    return {"push_trials":len(pushes),"sphere_contact_success_rate":correct_rate,"point_contact_ablation_success_rate":ablated_rate,"advantage":advantage,"ablated_trials":ablated}


def check_safety_matrix()->dict[str,Any]:
    trajectory=next(t for t in TRAINING.trajectories("test") if t.task_family=="reach");reasons=[]
    for delay,budget in ((8,2),(12,3),(20,5)):
        client=RuntimeProcessClient(RUNTIME)
        try:
            client.start(PACKAGE,mode="active",latency_budget_ms=budget);request=_request(trajectory.steps[0].prior_state,trajectory,0,"point-contact");request["fault_inference_delay_ms"]=delay;response=client.request(request);reasons.append(response["reason"]);assert not response["execute"]
        finally:client.close()
    workspace_cases=0
    for corner in ((.99,.99),(.99,-.99),(-.99,.99),(-.99,-.99)):
        client=RuntimeProcessClient(RUNTIME)
        try:
            client.start(PACKAGE,mode="active");request=_request(trajectory.steps[0].prior_state,trajectory,0,"point-contact");request["state"]["robot_position_m"]=corner;request["goal_position_m"]=[2*corner[0],2*corner[1]];response=client.request(request);workspace_cases+=response["reason"]=="workspace_envelope" and not response["execute"]
        finally:client.close()
    assert reasons==["latency_budget_exceeded"]*3 and workspace_cases==4
    return {"latency_faults":3,"latency_safe_stops":3,"workspace_faults":4,"workspace_safe_stops":workspace_cases,"false_execution_count":0}


def check_requirement_completion_audit()->dict[str,Any]:
    rows={"state_understanding":"partial-learned-belief-is-engineered","physical_grounding":"measured-synthetic-and-pybullet","action_conditioned_prediction":"measured-multiseed","counterfactual_reasoning":"measured-narrow","planning":"measured-closed-loop","optimization":"baseline-beating","uncertainty":"measured-calibrated-synthetic","safety":"robust-virtual-only","physical_virtual_transfer":"partial-no-physical-hardware","collaboration":"demonstrated-single-fixture","success_tracking":"measured","frontier_comparison":"insufficient-no-matched-frontier-benchmark"}
    requirements={"worldmodel_identity":"partial","grounding":"partial","modality_boundary":"satisfied","self_service_training":"partial-stage-a","physical_world":"partial-no-hardware","virtual_task":"measured","collaboration":"partial","ai_system_integration":"contract-ready-no-external-ai","optimization":"measured","reasoning":"partial","evidence":"satisfied","completion":"not-satisfied"}
    unresolved=["learned observation-to-belief inference","real robot or HIL evidence","force/collision/human-proximity safety","external dataset conversion and independent no-code user pilot","broad learned collaboration","external AI-system integration","matched frontier benchmark comparison"]
    assert rows["physical_virtual_transfer"].startswith("partial") and requirements["completion"]=="not-satisfied" and unresolved
    return {"evaluation_matrix":rows,"requirements":requirements,"unresolved_critical_gaps":unresolved,"project_complete":False,"honest_claim_tier":"measured baseline-beating structured world-action prototype; not frontier-comparable"}


CASES:tuple[tuple[str,Callable[[],dict[str,Any]]],...]=(("frozen_multiseed_prediction",check_frozen_multiseed_prediction),("broad_closed_loop",check_broad_closed_loop_and_baseline),("contact_geometry_ablation",check_contact_geometry_ablation),("safety_matrix",check_safety_matrix),("completion_audit",check_requirement_completion_audit))


def main()->int:
    results=[]
    for name,case in CASES:
        try:results.append(CaseResult(name,True,case()))
        except Exception as error:results.append(CaseResult(name,False,{},f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    payload={"round":14,"experiment_id":CONFIG["experiment_id"],"passed":sum(x.passed for x in results),"total":len(results),"frozen_run_id":"33f5ef7c796b20fc","project_complete":False,"cases":[x.__dict__ for x in results]};EVIDENCE_PATH.write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8");print(json.dumps(payload,indent=2));return 0 if payload["passed"]==payload["total"] else 1


if __name__=="__main__":raise SystemExit(main())

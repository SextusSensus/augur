"""Round 17 Gauntlet for learned ranking across collaboration graph families."""

from __future__ import annotations

import json
import math
import sys
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any,Callable

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))

from src import (COLLABORATION_FEATURE_NAMES,ContractValidationError,assignment_accuracy,evaluate_interruption_handoff,fit_ranker,generate_scenarios,load_collaboration_checkpoint,ranking_samples,save_collaboration_checkpoint,simulate_scenario)

CONFIG=json.loads((ROOT/"configs"/"round17_learned_collaboration.json").read_text());CHECKPOINT=ROOT/CONFIG["checkpoint"];EVIDENCE=ROOT/"data"/"round-17-learned-collaboration.json";SOURCE=tuple(f for f in CONFIG["graph_families"] if f!=CONFIG["held_out_graph_family"])


@dataclass
class CaseResult:name:str;passed:bool;evidence:dict[str,Any];error:str|None=None


def scenarios(split:str,seed:int,count:int,families:tuple[str,...]=SOURCE):return sum((generate_scenarios(family=family,count=count,seed=seed+index*100_000,split=split) for index,family in enumerate(families)),())


_models:dict[int,Any]={};_selection:dict[int,Any]={}
def model(seed:int):
    if seed not in _models:
        train=ranking_samples(scenarios("train",seed,CONFIG["training_episodes_per_family"]));validation=ranking_samples(scenarios("validation",seed+10_000,CONFIG["validation_episodes_per_family"]));candidates=[]
        for kind in CONFIG["candidate_models"]:
            candidate=fit_ranker(train,model_kind=kind,ridge_lambda=1e-6,seed=seed);candidates.append((1-assignment_accuracy(candidate,validation),candidate.parameter_count,kind,candidate))
        _,_,_,selected=min(candidates,key=lambda item:item[:3]);_models[seed]=selected;_selection[seed]={"training_samples":len(train),"validation_samples":len(validation),"candidates":[{"model_kind":item[2],"validation_assignment_accuracy":1-item[0],"parameter_count":item[1]} for item in candidates],"selected":selected.model_kind}
    return _models[seed]


def wilson(successes:int,total:int)->list[float]:
    z=1.959963984540054;p=successes/total;den=1+z*z/total;center=(p+z*z/(2*total))/den;half=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/den;return [center-half,center+half]


def aggregate(results:list[dict[str,Any]])->dict[str,Any]:
    decisions=sum(x["decisions"] for x in results);return {"episodes":len(results),"completion_rate":sum(x["complete"] for x in results)/len(results),"completion_wilson_95":wilson(sum(x["complete"] for x in results),len(results)),"mean_cycles":sum(x["cycles"] for x in results)/len(results),"decision_regret":sum(x["regret"] for x in results),"assignment_accuracy":sum(x["oracle_matches"] for x in results)/decisions if decisions else None,"conflicts":sum(x["conflicts"] for x in results),"rework":sum(x["rework"] for x in results),"unsafe_assignments":sum(x["unsafe_assignments"] for x in results),"remaining_work":sum(x["remaining"] for x in results)}


def check_dataset()->dict[str,Any]:
    train=scenarios("train",CONFIG["seed"],CONFIG["training_episodes_per_family"]);validation=scenarios("validation",CONFIG["seed"]+10_000,CONFIG["validation_episodes_per_family"]);source_test=scenarios("test",CONFIG["seed"]+20_000,CONFIG["test_episodes_per_family"]);held=generate_scenarios(family=CONFIG["held_out_graph_family"],count=CONFIG["test_episodes_per_family"],seed=CONFIG["seed"]+30_000,split="heldout");ids=[{x.episode_id for x in values} for values in (train,validation,source_test,held)];assert all(ids[i].isdisjoint(ids[j]) for i in range(4) for j in range(i+1,4)) and all(x.family!=CONFIG["held_out_graph_family"] for x in train+validation)
    return {"train_episodes":len(train),"validation_episodes":len(validation),"source_test_episodes":len(source_test),"heldout_episodes":len(held),"train_samples":len(ranking_samples(train)),"whole_graph_splits_disjoint":True,"heldout_family_excluded_from_training_selection":True,"actor_range":CONFIG["actor_count_range"],"work_range":CONFIG["work_item_count_range"]}


def check_training_selection()->dict[str,Any]:
    selected=model(CONFIG["seed"]);source_test=ranking_samples(scenarios("source-test",CONFIG["seed"]+20_000,CONFIG["test_episodes_per_family"]));accuracy=assignment_accuracy(selected,source_test);assert accuracy>=CONFIG["acceptance"]["source_assignment_accuracy_min"]
    curves=[]
    for count in (25,50,100,200):
        fitted=fit_ranker(ranking_samples(scenarios(f"curve-{count}",CONFIG["seed"],count)),model_kind="linear_pairwise_ranker",ridge_lambda=1e-6,seed=CONFIG["seed"]);curves.append({"episodes_per_family":count,"source_test_assignment_accuracy":assignment_accuracy(fitted,source_test)})
    return {**_selection[CONFIG["seed"]],"selected_parameter_count":selected.parameter_count,"source_test_assignment_accuracy":accuracy,"learning_curve":curves,"test_used_for_selection":False}


_evaluation:dict[str,Any]|None=None
def evaluation()->dict[str,Any]:
    global _evaluation
    if _evaluation is None:
        seeds=[]
        for offset in range(3):
            seed=CONFIG["seed"]+offset;ranker=model(seed);held=generate_scenarios(family=CONFIG["held_out_graph_family"],count=CONFIG["test_episodes_per_family"],seed=seed+30_000,split=f"heldout-{offset}");policies={"learned":ranker,"oracle":"oracle","cost":"cost","private":"private"};metrics={name:aggregate([simulate_scenario(item,policy) for item in held]) for name,policy in policies.items()};seeds.append({"seed":seed,"metrics":metrics,"completion_gap_to_oracle":metrics["oracle"]["completion_rate"]-metrics["learned"]["completion_rate"],"regret_ratio_to_cost":metrics["learned"]["decision_regret"]/max(metrics["cost"]["decision_regret"],1e-12),"conflict_ratio_to_private":metrics["learned"]["conflicts"]/max(metrics["private"]["conflicts"],1),"rework_ratio_to_private":metrics["learned"]["rework"]/max(metrics["private"]["rework"],1e-12)})
        _evaluation={"seeds":seeds,"all_qualitative_conclusions_reproduce":all(item["metrics"]["learned"]["completion_rate"]>=CONFIG["acceptance"]["held_out_completion_rate_min"] and item["completion_gap_to_oracle"]<=CONFIG["acceptance"]["held_out_completion_gap_to_oracle_max"] and item["regret_ratio_to_cost"]<=CONFIG["acceptance"]["decision_regret_ratio_to_cost_heuristic_max"] and item["metrics"]["learned"]["unsafe_assignments"]==0 for item in seeds)}
    return _evaluation


def check_heldout_execution()->dict[str,Any]:
    result=evaluation();gate=CONFIG["acceptance"]
    for item in result["seeds"]:
        learned=item["metrics"]["learned"];assert learned["completion_rate"]>=gate["held_out_completion_rate_min"] and item["completion_gap_to_oracle"]<=gate["held_out_completion_gap_to_oracle_max"] and item["regret_ratio_to_cost"]<=gate["decision_regret_ratio_to_cost_heuristic_max"] and item["conflict_ratio_to_private"]<=gate["conflict_rate_ratio_to_private_max"] and item["rework_ratio_to_private"]<=gate["rework_ratio_to_private_max"] and learned["unsafe_assignments"]==gate["unsafe_assignment_rate_max"]
    assert result["all_qualitative_conclusions_reproduce"];return result


def check_context_ablation()->dict[str,Any]:
    seed=CONFIG["seed"];train=ranking_samples(scenarios("train",seed,CONFIG["training_episodes_per_family"]));mask=np.ones(len(COLLABORATION_FEATURE_NAMES));removed=(1,2,3,4,10,11,12);mask[list(removed)]=0;ablated=fit_ranker(train,model_kind="linear_pairwise_ranker",ridge_lambda=1e-6,seed=seed,feature_mask=mask);held=generate_scenarios(family=CONFIG["held_out_graph_family"],count=CONFIG["test_episodes_per_family"],seed=seed+30_000,split="ablation-heldout");full=aggregate([simulate_scenario(x,model(seed)) for x in held]);ablation=aggregate([simulate_scenario(x,ablated) for x in held]);increase=ablation["decision_regret"]-full["decision_regret"];fraction_removed=increase/max(ablation["decision_regret"],1e-9);assert increase>0 and fraction_removed>=CONFIG["acceptance"]["feature_ablation_regret_increase_min"]
    return {"removed_features":[COLLABORATION_FEATURE_NAMES[i] for i in removed],"full":full,"ablation":ablation,"absolute_regret_increase":increase,"fraction_of_ablated_regret_removed_by_context":fraction_removed}


def check_handoff_generalization()->dict[str,Any]:
    seeds=[]
    for offset in range(3):
        seed=CONFIG["seed"]+offset;held=generate_scenarios(family=CONFIG["held_out_graph_family"],count=CONFIG["test_episodes_per_family"],seed=seed+30_000,split=f"handoff-{offset}");learned=[evaluate_interruption_handoff(item,model(seed)) for item in held];cost=[evaluate_interruption_handoff(item,"cost") for item in held];accuracy=sum(x["oracle_match"] for x in learned)/len(learned);assert accuracy>=CONFIG["acceptance"]["held_out_completion_rate_min"] and all(not x["unsafe_selected"] and x["context_preserved"] for x in learned)
        seeds.append({"seed":seed,"handoffs":len(learned),"learned_oracle_match_rate":accuracy,"learned_regret":sum(x["regret"] for x in learned),"cost_oracle_match_rate":sum(x["oracle_match"] for x in cost)/len(cost),"cost_regret":sum(x["regret"] for x in cost),"unsafe_selected":sum(x["unsafe_selected"] for x in learned),"context_preservation_rate":sum(x["context_preserved"] for x in learned)/len(learned)})
    return {"seeds":seeds,"heldout_family":CONFIG["held_out_graph_family"],"replacement_ranking_is_learned":True,"context_transfer_is_engineered":True}


def check_checkpoint()->dict[str,Any]:
    ranker=model(CONFIG["seed"]);metadata={"experiment_id":CONFIG["experiment_id"],"training_families":SOURCE,"heldout_family":CONFIG["held_out_graph_family"],"test_excluded":True};save_collaboration_checkpoint(CHECKPOINT,ranker,metadata);loaded=load_collaboration_checkpoint(CHECKPOINT);samples=ranking_samples(scenarios("roundtrip",CONFIG["seed"],2))[:20];assert all(loaded.predict(x.features)==ranker.predict(x.features) for x in samples)
    return {"checkpoint":str(CHECKPOINT.relative_to(ROOT)).replace("\\","/"),"bytes":CHECKPOINT.stat().st_size,"prediction_exact":True,"heldout_excluded":True}


def check_reproduction_and_malformed()->dict[str,Any]:
    seed=CONFIG["seed"];first=model(seed);repeat=fit_ranker(ranking_samples(scenarios("train",seed,CONFIG["training_episodes_per_family"])),model_kind=first.model_kind,ridge_lambda=1e-6,seed=seed);assert np.array_equal(first.weights,repeat.weights) and first.intercept==repeat.intercept
    base=json.loads(CHECKPOINT.read_text());bad=CHECKPOINT.with_name(".round17-malformed.json");rejected=[]
    try:
        for name,mutate in (("zero-scale",lambda p:p["scale"].__setitem__(0,0.)),("wrong-shape",lambda p:p.__setitem__("mean",[0.])),("nonfinite",lambda p:p["weights"].__setitem__(0,float("nan"))),("schema",lambda p:p.__setitem__("schema_version","999"))):
            payload=json.loads(json.dumps(base));mutate(payload);bad.write_text(json.dumps(payload))
            try:load_collaboration_checkpoint(bad)
            except ContractValidationError:rejected.append(name)
    finally:bad.unlink(missing_ok=True)
    assert len(rejected)==4;return {"weights_bitwise_reproduced":True,"intercept_reproduced":True,"rejected_malformed":rejected}


CASES:tuple[tuple[str,Callable[[],dict[str,Any]]],...]=(("dataset",check_dataset),("training_selection",check_training_selection),("heldout_execution",check_heldout_execution),("context_ablation",check_context_ablation),("handoff_generalization",check_handoff_generalization),("checkpoint",check_checkpoint),("reproduction_malformed",check_reproduction_and_malformed))


def main()->int:
    results=[]
    for name,case in CASES:
        try:results.append(CaseResult(name,True,case()))
        except Exception as error:results.append(CaseResult(name,False,{},f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    payload={"round":17,"experiment_id":CONFIG["experiment_id"],"passed":sum(x.passed for x in results),"total":len(results),"project_complete":False,"claim":"compact learned structured assignment ranking across synthetic collaboration graph families","not_claimed":["language teamwork","human-robot collaboration","decentralized consensus","physical multi-robot coordination","general social intelligence"],"cases":[x.__dict__ for x in results]};EVIDENCE.write_text(json.dumps(payload,indent=2)+"\n");print(json.dumps(payload,indent=2));return 0 if all(x.passed for x in results) else 1


if __name__=="__main__":raise SystemExit(main())

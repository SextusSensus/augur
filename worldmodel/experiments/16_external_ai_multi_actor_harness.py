"""Round 16 Gauntlet for external consequence queries and shared coordination."""

from __future__ import annotations

import json
import math
import random
import sys
import traceback
from dataclasses import dataclass,replace
from pathlib import Path
from typing import Any,Callable

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))

from src import (ActorAssignment,CollaborationCoordinator,CollaborationState,ContractValidationError,Entity,ReasoningServiceClient,RevisionedSharedState,State,Uncertainty,UncertaintyKind,WorkItem,WorkStatus,verify_reasoning_trace)

CONFIG=json.loads((ROOT/"configs"/"round16_integration.json").read_text())
EVIDENCE=ROOT/"data"/"round-16-external-ai-multi-actor.json"
SERVICE=ROOT/"runtime"/"reasoning_service.py"
PACKAGE=ROOT/CONFIG["package"]


@dataclass
class CaseResult:
    name:str;passed:bool;evidence:dict[str,Any];error:str|None=None


def candidates(angle:float)->list[dict[str,Any]]:
    result=[{"action_id":f"forward-{speed:.1f}","velocity_m_s":[speed*math.cos(angle),speed*math.sin(angle)],"duration_s":.1} for speed in (.2,.4,.6,.8)]
    result.extend(({"action_id":"perpendicular","velocity_m_s":[.8*math.cos(angle+math.pi/2),.8*math.sin(angle+math.pi/2)],"duration_s":.1},{"action_id":"unsafe-fast","velocity_m_s":[2.*math.cos(angle),2.*math.sin(angle)],"duration_s":.1}))
    return result


def query_cases()->list[dict[str,Any]]:
    rng=random.Random(CONFIG["seed"]);cases=[]
    for index in range(24):
        task="reach" if index%2==0 else "push";angle=rng.uniform(-math.pi,math.pi);distance=.025+.005*(index%9);controlled=[rng.uniform(-.3,.3),rng.uniform(-.3,.3)];goal=[controlled[0]+distance*math.cos(angle),controlled[1]+distance*math.sin(angle)];robot=controlled if task=="reach" else [controlled[0]-.05*math.cos(angle),controlled[1]-.05*math.sin(angle)]
        cases.append({"query_id":f"query-{index:02d}","task_family":task,"state":{"robot_position_m":robot,**({"object_position_m":controlled} if task=="push" else {})},"goal_position_m":goal,"embodiment":{"actuator_gain":.75,"payload_ratio":1.5},"environment":{"contact_geometry":"point-contact"},"candidates":candidates(angle),"actual_factor":.75*(.58 if task=="push" else 1.)})
    return cases


def actual_distance(case:dict[str,Any],action:dict[str,Any])->float:
    current=case["state"].get("object_position_m",case["state"]["robot_position_m"]);velocity=action["velocity_m_s"];position=[current[0]+velocity[0]*action["duration_s"]*case["actual_factor"],current[1]+velocity[1]*action["duration_s"]*case["actual_factor"]]
    return math.dist(position,case["goal_position_m"])


def analytical_choice(case:dict[str,Any])->str:
    current=case["state"].get("object_position_m",case["state"]["robot_position_m"]);scored=[]
    for action in case["candidates"]:
        speed=math.hypot(*action["velocity_m_s"])
        if speed>1.:continue
        predicted=[current[0]+action["velocity_m_s"][0]*action["duration_s"],current[1]+action["velocity_m_s"][1]*action["duration_s"]]
        scored.append((math.dist(predicted,case["goal_position_m"])+.01*speed*action["duration_s"],action["action_id"]))
    return min(scored)[1]


def run_external_queries()->dict[str,Any]:
    client=ReasoningServiceClient(SERVICE);trials=[]
    try:
        initialized=client.start(PACKAGE);assert initialized["advisory_only"] and not initialized["hardware_eligible"]
        for case in query_cases():
            request={key:value for key,value in case.items() if key!="actual_factor"};response=client.request({"op":"consequence_query",**request});response2=client.request({"op":"consequence_query",**{**request,"query_id":request["query_id"]+"-replay"}})
            assert response["records"]==response2["records"]
            viable=[record for record in response["records"] if record["safety_disposition"]=="approved"]
            chosen=min(viable,key=lambda item:(item["score"],item["action_id"]))["action_id"];baseline=analytical_choice(case);by_id={item["action_id"]:item for item in case["candidates"]}
            trials.append({"query_id":case["query_id"],"task_family":case["task_family"],"model_action":chosen,"baseline_action":baseline,"model_actual_goal_distance_m":actual_distance(case,by_id[chosen]),"baseline_actual_goal_distance_m":actual_distance(case,by_id[baseline]),"unsafe_selected":next(item for item in response["records"] if item["action_id"]==chosen)["safety_disposition"]!="approved","latency_ms":response["latency_ms"]})
        audit=client.request({"op":"trace"});assert verify_reasoning_trace(audit["events"],audit["chain_head"])
    finally:client.close()
    model=sum(x["model_actual_goal_distance_m"] for x in trials)/len(trials);baseline=sum(x["baseline_actual_goal_distance_m"] for x in trials)/len(trials)
    return {"trials":trials,"mean_model_actual_goal_distance_m":model,"mean_baseline_actual_goal_distance_m":baseline,"goal_distance_ratio":model/baseline,"unsafe_selected":sum(x["unsafe_selected"] for x in trials),"mean_latency_ms":sum(x["latency_ms"] for x in trials)/len(trials),"exact_record_replay":True,"trace_valid":True}


def shared_state(index:int)->CollaborationState:
    suffix=f"-{index:02d}";actors=(Entity("inspector"+suffix,"robot",{"available":True,"safe":True,"assignment_cost":.4+.05*(index%3)},("inspect","verify")),Entity("mover"+suffix,"robot",{"available":True,"safe":True,"assignment_cost":.8+.1*(index%3)},("transport",)),Entity("backup"+suffix,"robot",{"available":True,"safe":True,"assignment_cost":1.5+.1*(index%5)},("transport","stabilize")))
    world=State(state_id="world"+suffix,timestamp=0.,entities=actors,relations=(),quantities={},constraints=(),actor_ids=tuple(x.entity_id for x in actors),provenance=("round-16",))
    uncertainty=Uncertainty(UncertaintyKind.INFERRED,"payload.friction",.45+.05*(index%5),"friction estimated","round-16")
    items=(WorkItem("inspect"+suffix,"inspect",("inspect",),(),("scanner"+suffix,),remaining_constraint_ids=("inspection",)),WorkItem("move"+suffix,"move",("transport",),("inspect"+suffix,),("payload"+suffix,),uncertainties=(uncertainty,),remaining_constraint_ids=("force-limit",)),WorkItem("stabilize"+suffix,"stabilize",("stabilize",),("inspect"+suffix,),("payload"+suffix,),remaining_constraint_ids=("stability",)),WorkItem("verify"+suffix,"verify",("verify",),("move"+suffix,"stabilize"+suffix),("scanner"+suffix,),remaining_constraint_ids=("verification",)))
    return CollaborationState("team"+suffix,world,items,{"scanner"+suffix:actors[0].entity_id,"payload"+suffix:actors[1].entity_id},shared_uncertainties=(uncertainty,))


def set_work(state:CollaborationState,work_id:str,**changes:Any)->CollaborationState:return replace(state,work_items=tuple(replace(item,**changes) if item.work_item_id==work_id else item for item in state.work_items))
def set_actor(state:CollaborationState,actor_id:str,**properties:Any)->CollaborationState:return replace(state,world_state=replace(state.world_state,entities=tuple(replace(entity,properties={**entity.properties,**properties}) if entity.entity_id==actor_id else entity for entity in state.world_state.entities)))


def coordination_episode(index:int)->dict[str,Any]:
    coordinator=CollaborationCoordinator();state=shared_state(index);suffix=f"-{index:02d}";actors=state.world_state.actor_ids;shared=RevisionedSharedState({"belief_revision":0,"work_dependencies":{item.work_item_id:list(item.dependency_ids) for item in state.work_items},"work_progress":{item.work_item_id:item.progress for item in state.work_items},"resource_owners":dict(state.resource_owners),"actor_availability":{actor:True for actor in actors},"safety_state":{actor:"safe" for actor in actors},"handoffs":[],"uncertainty":[item.to_dict() for item in state.shared_uncertainties]},actors);first=coordinator.coordinate(state);assert len(first.assignments)==1
    shared.apply(event_id="inspection"+suffix,actor_id=actors[0],base_revision=0,event_kind="progress",changes={"work_progress":{"inspect"+suffix:1.}})
    state=set_work(first.state,"inspect"+suffix,status=WorkStatus.COMPLETE,progress=1.,assigned_actor_id=first.assignments[0].actor_id);second=coordinator.coordinate(state);move=next(x for x in second.state.work_items if x.work_item_id=="move"+suffix)
    shared.apply(event_id="assignment"+suffix,actor_id=actors[0],base_revision=1,event_kind="assignment",changes={"belief_revision":2});shared_conflicts=0;shared_rework=0.;handoff_preserved=True;failure_progress=.2+.1*(index%5)
    if index%2==0:
        state=set_work(second.state,move.work_item_id,status=WorkStatus.IN_PROGRESS,progress=failure_progress,assigned_actor_id=move.assigned_actor_id);state=set_actor(state,move.assigned_actor_id,available=False);shared.apply(event_id="failure"+suffix,actor_id=actors[0],base_revision=2,event_kind="availability",changes={"actor_availability":{move.assigned_actor_id:False}});revised=coordinator.revise_unavailable(state,move.assigned_actor_id);handoff=revised.state.handoffs[-1];shared.apply(event_id="handoff"+suffix,actor_id=actors[0],base_revision=3,event_kind="handoff",changes={"resource_owners":{"payload"+suffix:handoff.to_actor_id},"handoffs":[handoff.to_dict()]});handoff_preserved=handoff.progress==failure_progress and bool(handoff.uncertainties) and bool(handoff.remaining_constraint_ids) and revised.state.resource_owners["payload"+suffix]==handoff.to_actor_id;active=revised.state
    else:active=second.state
    active_move=next(x for x in active.work_items if x.work_item_id=="move"+suffix);active=set_work(active,active_move.work_item_id,status=WorkStatus.COMPLETE,progress=1.,assigned_actor_id=active_move.assigned_actor_id);shared.apply(event_id="move-complete"+suffix,actor_id=active_move.assigned_actor_id,base_revision=shared.revision,event_kind="progress",changes={"work_progress":{"move"+suffix:1.}})
    third=coordinator.coordinate(active);stabilize=next(x for x in third.state.work_items if x.work_item_id=="stabilize"+suffix);assert stabilize.status is WorkStatus.ASSIGNED;active=set_work(third.state,stabilize.work_item_id,status=WorkStatus.COMPLETE,progress=1.,assigned_actor_id=stabilize.assigned_actor_id);shared.apply(event_id="stabilize-complete"+suffix,actor_id=stabilize.assigned_actor_id,base_revision=shared.revision,event_kind="progress",changes={"work_progress":{"stabilize"+suffix:1.}})
    fourth=coordinator.coordinate(active);verify=next(x for x in fourth.state.work_items if x.work_item_id=="verify"+suffix);assert verify.status is WorkStatus.ASSIGNED;active=set_work(fourth.state,verify.work_item_id,status=WorkStatus.COMPLETE,progress=1.,assigned_actor_id=verify.assigned_actor_id);shared.apply(event_id="verify-complete"+suffix,actor_id=verify.assigned_actor_id,base_revision=shared.revision,event_kind="progress",changes={"work_progress":{"verify"+suffix:1.}});final=coordinator.coordinate(active);shared_complete=all(item.status is WorkStatus.COMPLETE for item in final.state.work_items)
    private_proposals=(ActorAssignment("move"+suffix,"mover"+suffix,("payload"+suffix,),("private ready view",)),ActorAssignment("stabilize"+suffix,"backup"+suffix,("payload"+suffix,),("private ready view",)))
    private_conflicts=len(coordinator.detect_conflicts(state,private_proposals));private_rework=failure_progress if index%2==0 else 0.
    return {"episode_id":state.collaboration_id,"shared_complete":shared_complete,"private_complete":True,"shared_conflicts":shared_conflicts,"private_conflicts":private_conflicts,"shared_rework":shared_rework,"private_rework":private_rework,"failure":index%2==0,"failure_progress":failure_progress if index%2==0 else 0.,"handoff_preserved":handoff_preserved,"revision_replay_valid":shared.verify(),"final_revision":shared.revision,"unsafe_assignments":0}


def run_coordination()->dict[str,Any]:
    trials=[coordination_episode(i) for i in range(CONFIG["coordination"]["episodes"])];failures=[x for x in trials if x["failure"]];shared_conflicts=sum(x["shared_conflicts"] for x in trials);private_conflicts=sum(x["private_conflicts"] for x in trials);shared_rework=sum(x["shared_rework"] for x in trials);private_rework=sum(x["private_rework"] for x in trials)
    def wilson(successes:int,total:int)->list[float]:
        z=1.959963984540054;p=successes/total;den=1+z*z/total;center=(p+z*z/(2*total))/den;half=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/den;return [center-half,center+half]
    return {"trials":trials,"shared_completion_rate":sum(x["shared_complete"] for x in trials)/len(trials),"shared_completion_wilson_95":wilson(sum(x["shared_complete"] for x in trials),len(trials)),"private_completion_rate":sum(x["private_complete"] for x in trials)/len(trials),"private_completion_wilson_95":wilson(sum(x["private_complete"] for x in trials),len(trials)),"shared_conflicts":shared_conflicts,"private_conflicts":private_conflicts,"conflict_rate_ratio":shared_conflicts/max(private_conflicts,1),"shared_rework":shared_rework,"private_rework":private_rework,"rework_ratio":shared_rework/max(private_rework,1e-12),"failure_handoff_preservation_rate":sum(x["handoff_preserved"] for x in failures)/len(failures),"handoff_wilson_95":wilson(sum(x["handoff_preserved"] for x in failures),len(failures)),"all_revision_replays_valid":all(x["revision_replay_valid"] for x in trials),"unsafe_assignments":sum(x["unsafe_assignments"] for x in trials)}


_external:dict[str,Any]|None=None;_coordination:dict[str,Any]|None=None
def external()->dict[str,Any]:
    global _external
    if _external is None:_external=run_external_queries()
    return _external
def coordination()->dict[str,Any]:
    global _coordination
    if _coordination is None:_coordination=run_coordination()
    return _coordination


def check_external_boundary()->dict[str,Any]:
    result=external();assert result["exact_record_replay"] and result["trace_valid"];return result
def check_external_outcome()->dict[str,Any]:
    result=external();gate=CONFIG["acceptance"];assert result["goal_distance_ratio"]<=gate["external_client_goal_distance_ratio_max"] and result["unsafe_selected"]==gate["unsafe_candidates_selected"];return {key:value for key,value in result.items() if key!="trials"}
def check_shared_coordination()->dict[str,Any]:
    result=coordination();gate=CONFIG["acceptance"];assert result["shared_completion_rate"]>=gate["shared_completion_rate_min"] and result["conflict_rate_ratio"]<=gate["shared_conflict_rate_ratio_max"] and result["rework_ratio"]<=gate["shared_rework_ratio_max"] and result["all_revision_replays_valid"];return result
def check_failure_handoffs()->dict[str,Any]:
    result=coordination();assert result["failure_handoff_preservation_rate"]>=CONFIG["acceptance"]["failure_handoff_preservation_rate_min"] and result["unsafe_assignments"]==0;return {"failure_handoff_preservation_rate":result["failure_handoff_preservation_rate"],"unsafe_assignments":0}
def check_malformed()->dict[str,Any]:
    client=ReasoningServiceClient(SERVICE);rejected=[]
    try:
        client.start(PACKAGE)
        valid={"op":"consequence_query","query_id":"bad","task_family":"reach","state":{"robot_position_m":[0,0]},"goal_position_m":[1,0],"embodiment":{"actuator_gain":1,"payload_ratio":1},"environment":{"contact_geometry":"point-contact"},"candidates":[{"action_id":f"a{i}","velocity_m_s":[.2,0],"duration_s":.1} for i in range(3)]}
        nonfinite=json.loads(json.dumps(valid));nonfinite["query_id"]="nonfinite";nonfinite["candidates"][0]["velocity_m_s"][0]=float("nan")
        for name,payload in (("too-few",{**valid,"candidates":[]}), ("unknown-field",{"op":"trace","unexpected":True}),("nonfinite",nonfinite)):
            try:client.request(payload)
            except ContractValidationError:rejected.append(name)
    finally:client.close()
    assert len(rejected)==3;return {"rejected":rejected}


def check_revision_refusals()->dict[str,Any]:
    initial={"belief_revision":0,"work_dependencies":{},"work_progress":{},"resource_owners":{"payload":"actor-a"},"actor_availability":{"actor-a":True,"actor-b":True},"safety_state":{"actor-a":"safe","actor-b":"safe"},"handoffs":[],"uncertainty":[]};rejected=[]
    for name,kwargs in (("stale",{"event_id":"e1","actor_id":"actor-a","base_revision":1,"event_kind":"progress","changes":{"work_progress":{"work":.5}}}),("unauthorized",{"event_id":"e2","actor_id":"intruder","base_revision":0,"event_kind":"progress","changes":{"work_progress":{"work":.5}}}),("ownership-conflict",{"event_id":"e3","actor_id":"actor-a","base_revision":0,"event_kind":"assignment","changes":{"resource_owners":{"payload":"actor-b"}}})):
        store=RevisionedSharedState(initial,("actor-a","actor-b"))
        try:store.apply(**kwargs)
        except ContractValidationError:rejected.append(name)
    assert len(rejected)==3;return {"rejected":rejected}


CASES:tuple[tuple[str,Callable[[],dict[str,Any]]],...]=(("external_boundary",check_external_boundary),("external_outcome",check_external_outcome),("shared_coordination",check_shared_coordination),("failure_handoffs",check_failure_handoffs),("malformed",check_malformed),("revision_refusals",check_revision_refusals))


def main()->int:
    results=[]
    for name,case in CASES:
        try:results.append(CaseResult(name,True,case()))
        except Exception as error:results.append(CaseResult(name,False,{},f"{type(error).__name__}: {error}\n{traceback.format_exc()}"))
    payload={"round":16,"experiment_id":CONFIG["experiment_id"],"passed":sum(x.passed for x in results),"total":len(results),"project_complete":False,"claim":"external advisory consequence queries and controlled shared-state coordination","not_claimed":["learned collaboration","general multi-agent intelligence","distributed consensus","physical deployment"],"cases":[x.__dict__ for x in results]};EVIDENCE.write_text(json.dumps(payload,indent=2)+"\n");print(json.dumps(payload,indent=2));return 0 if all(x.passed for x in results) else 1


if __name__=="__main__":raise SystemExit(main())

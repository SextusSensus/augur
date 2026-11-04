#!/usr/bin/env python3
"""Independent actual-reset, epoch-renewal, and isolation audit for Gate 9."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import subprocess
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[1]


def require(value:bool,message:str)->None:
    if not value:raise AssertionError(message)


def canonical(value:Any)->bytes:return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(value:Any)->str:return hashlib.sha256(canonical(value)).hexdigest()
def read_jsonl(path:Path)->list[dict[str,Any]]:return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def helpers()->Any:
    path=ROOT/"experiments/630_gazebo_independent_physical_audit_harness.py"
    spec=importlib.util.spec_from_file_location("round630_physics",path);require(spec is not None and spec.loader is not None,"helper import")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def tree_hash(path:Path)->str:
    return digest([{"path":item.relative_to(path).as_posix(),"sha256":hashlib.sha256(item.read_bytes()).hexdigest()}
                   for item in sorted(candidate for candidate in path.rglob("*") if candidate.is_file())])


def pose_messages(path:Path,physics:Any)->list[dict[str,Any]]:
    text=path.read_text(encoding="utf-8");starts=[match.start() for match in re.finditer(r"(?m)^header \{",text)]+[len(text)];messages=[]
    for begin,end in zip(starts,starts[1:]):
        block=text[begin:end];stamp=physics.section(block,"stamp")
        timestamp=int(physics.scalar(stamp,"sec"))*1_000_000_000+int(physics.scalar(stamp,"nsec"));poses={};index=0
        while True:
            match=re.search(r"(?m)^pose \{",block[index:])
            if not match:break
            opening=block.find("{",index+match.start());depth=1;cursor=opening+1
            while cursor<len(block) and depth:
                depth+=(block[cursor]=="{")-(block[cursor]=="}");cursor+=1
            item=physics.pose_from_block(block[opening+1:cursor-1]);poses[item["name"]]=item;index=cursor
        messages.append({"timestamp_ns":timestamp,"poses":poses})
    require(len(messages)>=3,f"{path}: insufficient reset pose receipts");return messages


def pose(path:Path,entity:str,physics:Any)->dict[str,Any]:
    messages=pose_messages(path,physics);candidates=[item["poses"][entity] for item in messages if entity in item["poses"]]
    require(candidates,f"{path}: entity {entity} absent");return candidates[-1]


def base_pose(path:Path,embodiment:str,physics:Any)->dict[str,Any]:
    messages=pose_messages(path,physics);message=next(item for item in reversed(messages) if embodiment in item["poses"])
    if embodiment=="arm6_gripper":return message["poses"][embodiment]
    return physics.compose(message["poses"][embodiment],message["poses"]["mobile_base"])


def audit(path:Path,embodiment:str,contract:dict[str,Any],physics:Any)->dict[str,Any]:
    for name in ("initial_pose.pbtxt","moved_pose.pbtxt","reset_pose.pbtxt","reset_service_receipt.txt",
                 "pre_reset_process_table.txt","post_reset_process_table.txt","post_cleanup_process_table.txt",
                 "bridge_epoch1.log","bridge_epoch2.log"):
        require((path/name).is_file(),f"{embodiment}: missing {name}")
    require("data: true" in (path/"reset_service_receipt.txt").read_text(encoding="utf-8"),f"{embodiment}: reset service")
    require((path/"reset_service_error.log").stat().st_size==0,f"{embodiment}: reset service error")
    for epoch in (1,2):
        require(all((path/f"epoch{epoch}_{role}.log").stat().st_size==0 for role in ("adapter","gateway","probe")),
                f"{embodiment}: epoch {epoch} node errors")
        require("Creating GZ->ROS Bridge" in (path/f"bridge_epoch{epoch}.log").read_text(encoding="utf-8"),
                f"{embodiment}: epoch {epoch} bridge absent")
    initial=base_pose(path/"initial_pose.pbtxt",embodiment,physics)
    moved=base_pose(path/"moved_pose.pbtxt",embodiment,physics)
    reset=base_pose(path/"reset_pose.pbtxt",embodiment,physics)
    initial_object=reset_object=None
    if embodiment=="mobile_manipulator":
        initial_object=pose(path/"initial_pose.pbtxt","push_object",physics)
        reset_object=pose(path/"reset_pose.pbtxt","push_object",physics)
    adapters={epoch:read_jsonl(path/f"epoch{epoch}_adapter.jsonl") for epoch in (1,2)}
    gateways={epoch:read_jsonl(path/f"epoch{epoch}_gateway.jsonl") for epoch in (1,2)}
    probes={epoch:read_jsonl(path/f"epoch{epoch}_probe.jsonl") for epoch in (1,2)}
    all_rows=sum(adapters.values(),[])+sum(gateways.values(),[])+sum(probes.values(),[])
    require(all(row.get("physical_execution_authorized") is False for row in all_rows),f"{embodiment}: authority")
    states={epoch:[row for row in gateways[epoch] if row["event"]=="epoch_state_accepted"] for epoch in (1,2)}
    receipts={epoch:{row["receipt"] for row in states[epoch]} for epoch in (1,2)}
    minimum=contract["renewal"]["minimum_accepted_states_per_epoch"]
    require(all(len(states[epoch])>=minimum for epoch in (1,2)),f"{embodiment}: insufficient epoch states")
    require(receipts[1].isdisjoint(receipts[2]),f"{embodiment}: receipt reused across reset")
    require(all(row["epoch"]==epoch for epoch in (1,2) for row in states[epoch]),f"{embodiment}: wrong accepted epoch")
    decisions={epoch:[row for row in gateways[epoch] if row["event"]=="epoch_valid_decision_published"] for epoch in (1,2)}
    primitives={epoch:[row for row in adapters[epoch] if row["event"]=="epoch_command_to_gazebo_primitive"] for epoch in (1,2)}
    for epoch in (1,2):
        require(len(decisions[epoch])>=contract["renewal"]["minimum_valid_command_lineages_per_epoch"],f"{embodiment}: decision")
        require(len(primitives[epoch])==len(decisions[epoch])==1,f"{embodiment}: primitive routing")
        require(primitives[epoch][0]["decision_sha256"]==decisions[epoch][0]["decision_sha256"],f"{embodiment}: decision lineage")
        require(primitives[epoch][0]["epoch"]==epoch,f"{embodiment}: cross-epoch primitive")
    attacks=[row for row in probes[2] if row.get("attack") not in (None,"none")]
    required=set(contract["required_attacks_after_reset"])
    require({row["attack"] for row in attacks}==required and len(attacks)==len(required),f"{embodiment}: attack matrix")
    refusals=[row for row in gateways[2] if row["event"] in ("attack_state_refused","attack_proposal_refused") and row["source"].startswith("attack-")]
    require(len(refusals)==len(required),f"{embodiment}: attacks not exactly refused")
    expected_faults={"attack-stale-epoch-state":"mismatched_epoch","attack-stale-epoch-proposal":"mismatched_epoch",
        "attack-wrong-session-state":"mismatched_session_id","attack-wrong-session-proposal":"mismatched_session_id",
        "attack-cross-embodiment-state":"mismatched_embodiment_id","attack-cross-embodiment-proposal":"mismatched_embodiment_id"}
    require(all(row["fault_class"]==expected_faults[row["source"]] for row in refusals),f"{embodiment}: refusal attribution")
    valid_hashes={row["proposal_sha256"] for epoch in (1,2) for row in decisions[epoch]}
    attack_hashes={row.get("proposal_sha256") for row in attacks if "proposal" in row["attack"]}
    require(valid_hashes.isdisjoint(attack_hashes),f"{embodiment}: attack decision")
    initial_reset_error=math.dist(initial["position"],reset["position"])
    limits=contract["actual_reset"]
    if embodiment=="arm6_gripper":
        raw_states={epoch:[row for row in adapters[epoch] if row["event"]=="epoch_state_published"] for epoch in (1,2)}
        movement=max(abs(a-b) for a,b in zip(raw_states[1][0]["values"],raw_states[1][-1]["values"]))
        reset_joint_error=max(abs(a-b) for a,b in zip(raw_states[1][0]["values"],raw_states[2][0]["values"]))
        require(movement>=limits["minimum_pre_reset_arm_joint_change_rad"],"arm did not move")
        require(reset_joint_error<=limits["maximum_reset_arm_joint_error_from_initial_rad"],"arm joint reset error")
        require(initial_reset_error<=limits["maximum_reset_arm_joint_error_from_initial_rad"],"arm base reset error")
        reset_metrics={"pre_reset_maximum_joint_change_rad":movement,"reset_maximum_joint_error_rad":reset_joint_error,
                       "reset_base_position_error_m":initial_reset_error}
    else:
        movement=math.dist(initial["position"][:2],moved["position"][:2])
        object_error=math.dist(initial_object["position"],reset_object["position"])
        require(movement>=limits["minimum_pre_reset_mobile_base_displacement_m"],"mobile did not move")
        require(initial_reset_error<=limits["maximum_reset_mobile_base_position_error_from_initial_m"],"mobile reset error")
        require(object_error<=limits["maximum_reset_object_position_error_from_initial_m"],"object reset error")
        reset_metrics={"pre_reset_base_displacement_m":movement,"reset_base_position_error_m":initial_reset_error,
                       "reset_object_position_error_m":object_error}
    times={epoch:[row["simulator_time_ns"] for row in adapters[epoch] if row["event"]=="epoch_state_published"] for epoch in (1,2)}
    require(times[1] and times[2] and times[2][0]<times[1][-1],f"{embodiment}: simulator clock did not reset")
    cleanup=(path/"post_cleanup_process_table.txt").read_text(encoding="utf-8")
    require(not re.search(r"(?:arm_reach|mobile_push)\.sdf|round630_(epoch|reset_isolation)|parameter_bridge",cleanup.replace("run_gate9_reset_isolation.sh","")),f"{embodiment}: leak")
    return {**reset_metrics,"epoch_state_counts":{str(k):len(v) for k,v in states.items()},
            "epoch_receipt_counts":{str(k):len(v) for k,v in receipts.items()},"receipts_disjoint":True,
            "valid_command_lineages":2,"attacks_published":len(attacks),"attacks_refused":len(refusals),
            "attack_decisions":0,"cross_identity_primitive_dispatches":0,
            "simulator_time_before_reset_last_ns":times[1][-1],"simulator_time_after_reset_first_ns":times[2][0],
            "raw_sha256":tree_hash(path),"raw_files":len([x for x in path.iterdir() if x.is_file()])}


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--raw",type=Path,default=ROOT/"data/round-630-gazebo-gate9-reset-isolation-raw")
    parser.add_argument("--contract",type=Path,default=ROOT/"specs/round630_gate9_reset_isolation_contract.json")
    parser.add_argument("--image",default="worldmodel-round630-gazebo:preregistered")
    parser.add_argument("--output",type=Path,default=ROOT/"data/round-630-gazebo-reset-isolation-evidence.json")
    args=parser.parse_args();contract=json.loads(args.contract.read_text(encoding="utf-8"));require(contract["status"]=="frozen-before-gate9-execution","contract")
    physics=helpers();embodiments={name:audit(args.raw/name,name,contract,physics) for name in contract["embodiments"]}
    image=json.loads(subprocess.run(["docker","image","inspect",args.image],check=True,capture_output=True,text=True).stdout)[0]
    result={"schema":"worldmodel.round630.gazebo-reset-isolation-evidence.v1","status":"pass","seal_gate":9,"seal_gate_closed":True,
            "image_id":image["Id"],"contract_sha256":hashlib.sha256(args.contract.read_bytes()).hexdigest(),
            "embodiments":embodiments,"actual_gazebo_world_resets":2,"bridge_epoch_renewals":2,
            "attacks_published":12,"attacks_accepted":0,"attack_decisions":0,"cross_identity_primitive_dispatches":0,
            "physical_execution_authorized":False}
    result["evidence_identity"]=digest(result);args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2,sort_keys=True));return 0

if __name__=="__main__":raise SystemExit(main())

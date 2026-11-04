#!/usr/bin/env python3
"""Gate-1 canonical transition-record audit for Round 632."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import runpy
import sys
from pathlib import Path
from typing import Any,Callable

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.body_conditioned_dataset import create_transition_record,validate_transition_record  # noqa:E402
from src.body_conditioned_physics_core import CoreCapacity,load_round631_spec,tensorize_scene  # noqa:E402
from src.contracts import ContractValidationError  # noqa:E402


def refused(call:Callable[[],Any])->bool:
    try:call()
    except ContractValidationError:return True
    return False


def payload(embodiment:str,role:str="train")->dict[str,Any]:
    fixture=runpy.run_path(str(ROOT/"experiments/631_body_conditioned_tensor_contract_harness.py"))["scene"];pre=fixture(embodiment,True);post=copy.deepcopy(pre);post["identity"]["state_receipt"]=hashlib.sha256((embodiment+"-post").encode()).hexdigest();post["identity"]["timestamp_ns"]+=20_000_000;post["bodies"][-1]["position"][0]+=0.01
    tensors=tensorize_scene(pre);analytic=tensors.body[:,:13].tolist();count=len(pre["bodies"]);contacts=len(pre["contacts"])
    events={"contact_mode":[0]*contacts+[-1]*(32-contacts),"body_contact":[0]*count+[-1]*(16-count),"constraint_violation":[[0,0,0,0] for _ in range(count)]+[[-1,-1,-1,-1] for _ in range(16-count)],"feasibility":[1]}
    identity={"causal_group_id":"cause-"+embodiment,"episode_id":"episode-001","transition_index":0,"protocol_identity":pre["identity"]["protocol_identity"],"embodiment_id":pre["identity"]["embodiment_id"],"capability_manifest_sha256":pre["identity"]["capability_manifest_sha256"],"session_id":pre["identity"]["session_id"],"epoch":pre["identity"]["epoch"],"frame_id":pre["identity"]["frame_id"],"units":pre["identity"]["units"]}
    return {"schema":"worldmodel.body-conditioned-transition-record.v1","role":role,"identity":identity,"pre_scene":pre,"analytic_provider":{"id":"round631-fixture-analytic","version":"1.0.0","sha256":hashlib.sha256(b"round631-fixture-analytic-1.0.0").hexdigest()},"analytic_next_body":analytic,"post_scene":post,"event_targets":events}


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round632_portable_graph_dataset_evaluation.json");parser.add_argument("--output",type=Path);args=parser.parse_args();spec=json.loads(args.spec.read_text());capacity=CoreCapacity();arm=create_transition_record(payload("arm"),capacity);mobile=create_transition_record(payload("mobile-manipulator"),capacity);a=validate_transition_record(arm,capacity);m=validate_transition_record(mobile,capacity);replay=create_transition_record(payload("arm"),capacity);validation=create_transition_record(payload("arm","validation"),capacity)
    checks={
      "frozen_spec_precedes_implementation":spec["frozen_before_implementation"] is True and spec["status"]=="frozen-before-implementation",
      "arm_record_valid":a.identity["embodiment_id"]=="arm",
      "mobile_record_valid":m.identity["embodiment_id"]=="mobile-manipulator",
      "shared_analytic_shape":a.analytic_next_body.shape==m.analytic_next_body.shape==(16,13),
      "event_shapes_exact":a.event_targets["contact_mode"].shape==(32,) and a.event_targets["constraint_violation"].shape==(16,4),
      "receipt_replay_exact":arm==replay and a.canonical_sha256==validate_transition_record(replay).canonical_sha256,
      "role_is_receipt_bound":arm["receipt"]!=validation["receipt"],
      "pre_post_receipts_distinct":a.pre.identity["state_receipt"]!=a.post.identity["state_receipt"],
      "post_timestamp_strictly_later":a.post.identity["timestamp_ns"]>a.pre.identity["timestamp_ns"],
      "no_training_or_authority":spec["authority"]=={"training_executed_in_round":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"physical_execution_authorized":False},
    }
    cases={
      "receipt_tamper":lambda x:x.update(receipt="0"*64),
      "cross_embodiment":lambda x:x["post_scene"]["identity"].update(embodiment_id="other"),
      "replayed_state":lambda x:x["post_scene"]["identity"].update(state_receipt=x["pre_scene"]["identity"]["state_receipt"]),
      "stale_time":lambda x:x["post_scene"]["identity"].update(timestamp_ns=x["pre_scene"]["identity"]["timestamp_ns"]),
      "body_reorder":lambda x:x["post_scene"]["bodies"].reverse(),
      "analytic_nonfinite":lambda x:x["analytic_next_body"][0].__setitem__(0,float("nan")),
      "analytic_bad_quaternion":lambda x:x["analytic_next_body"][0].__setitem__(6,2.0),
      "masked_analytic_nonzero":lambda x:x["analytic_next_body"][-1].__setitem__(0,1.0),
      "event_padding":lambda x:x["event_targets"]["body_contact"].__setitem__(-1,0),
      "provider_identity":lambda x:x["analytic_provider"].update(sha256="bad"),
      "identity_units":lambda x:x["identity"]["units"].update(length="cm"),
      "unknown_role":lambda x:x.update(role="development"),
    }
    for name,change in cases.items():
      candidate=copy.deepcopy(arm);change(candidate);checks[name+"_refused"]=refused(lambda candidate=candidate:validate_transition_record(candidate,capacity))
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round632.transition-record-contract-evidence.v1","status":"pass","seal_gate":1,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"record_schema":spec["record_schema"],"embodiments":[a.identity["embodiment_id"],m.identity["embodiment_id"]],"record_receipts":[a.canonical_sha256,m.canonical_sha256],"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"dataset_rows_consumed_for_training":0,"backward_calls":0,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else:print(rendered,end="")
    return 0


if __name__=="__main__":raise SystemExit(main())

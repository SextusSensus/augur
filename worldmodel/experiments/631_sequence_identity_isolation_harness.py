#!/usr/bin/env python3
"""Gate-2 identity, lineage, replay, and temporal-isolation audit for Round 631."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_physics_core import CoreCapacity, load_round631_spec, stack_scene_sequence, tensorize_scene  # noqa: E402
from src.contracts import ContractValidationError  # noqa: E402


def fixture(timestamp: int, receipt_seed: str = "state-0") -> dict[str, Any]:
    zeros32=[0.0]*32; mask32=[False]*32; zeros32[0]=0.1; mask32[0]=True
    zeros16=[0.0]*16; tolerance=[0.0]*16; mask16=[False]*16; zeros16[0]=0.5;tolerance[0]=0.02;mask16[0]=True
    return {
      "schema":"worldmodel.body-conditioned-physics-scene.v1",
      "identity":{"protocol_identity":"round631-preregistered-2026-08-18","embodiment_id":"arm6-gripper","capability_manifest_sha256":hashlib.sha256(b"arm-capabilities").hexdigest(),"state_receipt":hashlib.sha256(receipt_seed.encode()).hexdigest(),"session_id":"arm-session-a","epoch":3,"timestamp_ns":timestamp,"frame_id":"world","units":{"length":"m","velocity":"m/s","angle":"rad","angular_velocity":"rad/s","mass":"kg","force":"N","effort":"N*m","impulse":"N*s","time":"s"}},
      "bodies":[{"id":"base","type":1,"position":[0.0,0.0,0.0],"orientation_xyzw":[0.0,0.0,0.0,1.0],"linear_velocity":[0.0,0.0,0.0],"angular_velocity":[0.0,0.0,0.0],"mass":5.0,"inertia":[0.2,0.2,0.2,0.0,0.0,0.0],"geometry_summary":[0.2,0.2,0.2,0.2],"valid":True}],
      "relations":[],"joints":[],"contacts":[],
      "goal":{"target":zeros16,"tolerance":tolerance,"mask":mask16},
      "action":{"values":zeros32,"mask":mask32,"duration_s":0.02}}


def refused(fn: Callable[[], Any]) -> bool:
    try: fn()
    except ContractValidationError: return True
    return False


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument("--spec",type=Path,default=ROOT/"specs/round631_body_conditioned_physics_reasoning_core.json");parser.add_argument("--output",type=Path);args=parser.parse_args()
    spec=load_round631_spec(args.spec);capacity=CoreCapacity(**spec["minimum_capacity"])
    first=fixture(1_000_000_000,"state-0");second=fixture(1_020_000_000,"state-1");third=fixture(1_040_000_000,"state-2")
    valid=[tensorize_scene(x,capacity) for x in (first,second,third)];sequence=stack_scene_sequence(valid)
    checks={
      "valid_three_state_sequence":sequence.timestamps_ns.tolist()==[1_000_000_000,1_020_000_000,1_040_000_000],
      "sequence_shapes_preserve_time_axis":sequence.tensors["body"].shape==(3,16,24) and sequence.tensors["action"].shape==(3,32),
      "receipts_unique":len(set(sequence.state_receipts))==3,
      "sequence_identity_complete":set(sequence.identity)=={"protocol_identity","embodiment_id","capability_manifest_sha256","session_id","epoch","frame_id","units"},
      "sequence_digest_present":len(sequence.canonical_sha256)==64,
    }
    attacks={
      "protocol_identity":"different-protocol", "embodiment_id":"mobile-manipulator",
      "capability_manifest_sha256":hashlib.sha256(b"other-capabilities").hexdigest(),
      "session_id":"arm-session-b", "epoch":4, "frame_id":"map"}
    for field,value in attacks.items():
      candidate=copy.deepcopy(second);candidate["identity"][field]=value
      checks[f"cross_{field}_refused"]=refused(lambda c=candidate:stack_scene_sequence([valid[0],tensorize_scene(c,capacity)]))
    changed_units=copy.deepcopy(second);changed_units["identity"]["units"]["length"]="cm"
    checks["cross_units_refused"]=refused(lambda:stack_scene_sequence([valid[0],tensorize_scene(changed_units,capacity)]))
    replay=copy.deepcopy(second);replay["identity"]["state_receipt"]=first["identity"]["state_receipt"]
    checks["receipt_replay_refused"]=refused(lambda:stack_scene_sequence([valid[0],tensorize_scene(replay,capacity)]))
    stale=fixture(999_999_999,"state-stale");checks["stale_timestamp_refused"]=refused(lambda:stack_scene_sequence([valid[0],tensorize_scene(stale,capacity)]))
    duplicate_time=fixture(1_000_000_000,"state-same-time");checks["duplicate_timestamp_refused"]=refused(lambda:stack_scene_sequence([valid[0],tensorize_scene(duplicate_time,capacity)]))
    empty=[];checks["empty_sequence_refused"]=refused(lambda:stack_scene_sequence(empty))
    if not all(checks.values()):raise AssertionError({k:v for k,v in checks.items() if not v})
    result={"schema":"worldmodel.round631.sequence-identity-isolation-evidence.v1","status":"pass","seal_gate":2,"seal_gate_closed":True,"spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),"sequence_states":3,"sequence_tensor_sha256":sequence.canonical_sha256,"identity_fields_bound":7,"identity_attacks_refused":len(checks)-5,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"actual_training_executed":False,"optimizer_steps":0,"physical_execution_authorized":False}
    result["evidence_identity"]=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest();rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else:print(rendered,end="")
    return 0


if __name__=="__main__":raise SystemExit(main())

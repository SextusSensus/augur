#!/usr/bin/env python3
"""Gate-1 audit for the Round 631 canonical variable-body tensor contract."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Callable

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.body_conditioned_physics_core import (  # noqa: E402
    CoreCapacity,
    load_round631_spec,
    tensorize_scene,
)
from src.contracts import ContractValidationError  # noqa: E402


def identity(embodiment: str) -> dict[str, Any]:
    return {
        "protocol_identity": "round631-preregistered-2026-08-18",
        "embodiment_id": embodiment,
        "capability_manifest_sha256": hashlib.sha256((embodiment + ":capabilities").encode()).hexdigest(),
        "state_receipt": hashlib.sha256((embodiment + ":state:0").encode()).hexdigest(),
        "session_id": embodiment + "-session-a",
        "epoch": 1,
        "timestamp_ns": 1_000_000_000,
        "frame_id": "world",
        "units": {"length":"m","velocity":"m/s","angle":"rad","angular_velocity":"rad/s","mass":"kg","force":"N","effort":"N*m","impulse":"N*s","time":"s"},
    }


def body(name: str, body_type: int, x: float, mass: float) -> dict[str, Any]:
    return {"id":name,"type":body_type,"position":[x,0.0,0.25],"orientation_xyzw":[0.0,0.0,0.0,1.0],"linear_velocity":[0.0,0.0,0.0],"angular_velocity":[0.0,0.0,0.0],"mass":mass,"inertia":[0.1,0.1,0.1,0.0,0.0,0.0],"geometry_summary":[0.2,0.2,0.2,0.2],"valid":True}


def scene(embodiment: str, mobile: bool) -> dict[str, Any]:
    bodies = [body("base", 1, 0.0, 8.0), body("link", 2, 0.4, 2.0)]
    if mobile:
        bodies.append(body("object", 3, 0.8, 1.0))
    relations = [{"body_indices":[0,1],"type":1,"relative_position":[0.4,0.0,0.0],"relative_orientation_xyzw":[0.0,0.0,0.0,1.0],"relative_linear_velocity":[0.0,0.0,0.0],"relative_angular_velocity":[0.0,0.0,0.0],"valid":True}]
    if mobile:
        relations.append({"body_indices":[1,2],"type":2,"relative_position":[0.4,0.0,0.0],"relative_orientation_xyzw":[0.0,0.0,0.0,1.0],"relative_linear_velocity":[0.0,0.0,0.0],"relative_angular_velocity":[0.0,0.0,0.0],"valid":True})
    contacts = [] if not mobile else [{"body_indices":[1,2],"point":[0.6,0.0,0.25],"normal":[1.0,0.0,0.0],"gap":0.0,"relative_velocity":[0.1,0.0,0.0],"impulse":[0.2,0.0,0.0],"friction":0.6,"valid":True}]
    action_values = [0.0] * 32; action_mask = [False] * 32
    for index, value in ((0, 0.2), (1, -0.1), (7, 0.5) if mobile else (6, 0.3)):
        action_values[index] = value; action_mask[index] = True
    goal = [0.0] * 16; tolerance = [0.0] * 16; goal_mask = [False] * 16
    goal[0] = 1.0; tolerance[0] = 0.02; goal_mask[0] = True
    return {
        "schema":"worldmodel.body-conditioned-physics-scene.v1",
        "identity":identity(embodiment),
        "bodies":bodies,
        "relations":relations,
        "joints":[{"body_indices":[0,1],"type":1,"axis":[0.0,0.0,1.0],"position":0.1,"velocity":0.0,"effort":0.2,"lower":-1.5,"upper":1.5,"velocity_limit":2.0,"effort_limit":10.0,"valid":True}],
        "contacts":contacts,
        "goal":{"target":goal,"tolerance":tolerance,"mask":goal_mask},
        "action":{"values":action_values,"mask":action_mask,"duration_s":0.02},
    }


def refused(fn: Callable[[], Any]) -> bool:
    try:
        fn()
    except ContractValidationError:
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", type=Path, default=ROOT / "specs/round631_body_conditioned_physics_reasoning_core.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    spec = load_round631_spec(args.spec)
    capacity = CoreCapacity(**spec["minimum_capacity"])
    arm_payload = scene("arm6-gripper", False); mobile_payload = scene("mobile-manipulator", True)
    arm = tensorize_scene(arm_payload, capacity); mobile = tensorize_scene(mobile_payload, capacity)

    checks: dict[str, bool] = {
        "two_materially_different_embodiments": int(arm.body_mask.sum()) == 2 and int(mobile.body_mask.sum()) == 3,
        "fixed_capacity_shapes": arm.body.shape == (16,24) and arm.relation.shape == (64,13) and arm.joint.shape == (32,10) and arm.contact.shape == (32,14),
        "mask_counts_exact": int(arm.relation_mask.sum()) == 1 and int(mobile.relation_mask.sum()) == 2 and int(arm.joint_mask.sum()) == 1 and int(mobile.contact_mask.sum()) == 1,
        "padding_exactly_zero": bool(np.all(arm.body[2:] == 0.0) and np.all(arm.relation[1:] == 0.0) and np.all(arm.contact == 0.0)),
        "canonical_receipts_distinct": arm.canonical_sha256 != mobile.canonical_sha256 and len(arm.canonical_sha256) == 64,
    }

    nonfinite = copy.deepcopy(arm_payload); nonfinite["bodies"][0]["mass"] = float("nan")
    bad_inertia = copy.deepcopy(arm_payload); bad_inertia["bodies"][0]["inertia"] = [-0.1,0.1,0.1,0.0,0.0,0.0]
    bad_quaternion = copy.deepcopy(arm_payload); bad_quaternion["bodies"][0]["orientation_xyzw"] = [0.0,0.0,0.0,2.0]
    bad_index = copy.deepcopy(arm_payload); bad_index["joints"][0]["body_indices"] = [0,9]
    masked_action = copy.deepcopy(arm_payload); masked_action["action"]["values"][31] = 1.0
    wrong_identity = copy.deepcopy(arm_payload); wrong_identity["identity"]["state_receipt"] = "bad"
    oversized = copy.deepcopy(arm_payload); oversized["bodies"] = oversized["bodies"] * 9
    checks.update({
        "nonfinite_refused": refused(lambda: tensorize_scene(nonfinite, capacity)),
        "non_spd_inertia_refused": refused(lambda: tensorize_scene(bad_inertia, capacity)),
        "unnormalized_quaternion_refused": refused(lambda: tensorize_scene(bad_quaternion, capacity)),
        "missing_body_reference_refused": refused(lambda: tensorize_scene(bad_index, capacity)),
        "masked_action_value_refused": refused(lambda: tensorize_scene(masked_action, capacity)),
        "invalid_identity_refused": refused(lambda: tensorize_scene(wrong_identity, capacity)),
        "capacity_overflow_refused": refused(lambda: tensorize_scene(oversized, capacity)),
    })
    if not all(checks.values()):
        raise AssertionError({key:value for key,value in checks.items() if not value})
    result = {
        "schema":"worldmodel.round631.body-conditioned-tensor-contract-evidence.v1",
        "status":"pass",
        "seal_gate":1,
        "seal_gate_closed":True,
        "spec_sha256":hashlib.sha256(args.spec.read_bytes()).hexdigest(),
        "embodiments":{"arm6_gripper":{"bodies":2,"relations":1,"joints":1,"contacts":0,"tensor_sha256":arm.canonical_sha256},"mobile_manipulator":{"bodies":3,"relations":2,"joints":1,"contacts":1,"tensor_sha256":mobile.canonical_sha256}},
        "tensor_shapes":{name:list(value.shape) for name,value in arm.arrays().items()},
        "checks":checks,
        "checks_passed":sum(checks.values()),
        "checks_total":len(checks),
        "actual_training_executed":False,
        "optimizer_steps":0,
        "physical_execution_authorized":False,
    }
    encoded=json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False).encode();result["evidence_identity"]=hashlib.sha256(encoded).hexdigest()
    rendered=json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(rendered,encoding="utf-8")
    else: print(rendered,end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

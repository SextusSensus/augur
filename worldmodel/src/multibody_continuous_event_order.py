from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.multibody_contact_candidate_witness import compile_multibody_contact_candidates
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

GATE2 = "b4c4256d89d0e574d1a73dfef22b4d031cafcaf115d417f1bef871d925f7133d"


class MultibodyContinuousEventError(ValueError):
    pass


def _evidence(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != "worldmodel.round649.multibody-contact-candidate-witness-evidence.v1" or value.get("round") != 649 or value.get("gate") != 2 or value.get("status") != "pass" or stored != GATE2 or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:
        raise MultibodyContinuousEventError("Gate 2 evidence differs")
    return value


def _root(g0: float, g1: float, duration: float) -> float:
    if not all(math.isfinite(x) for x in (g0, g1, duration)) or duration <= 0 or not g0 > 0 > g1:
        raise MultibodyContinuousEventError("signed-gap crossing differs")
    return duration * g0 / (g0 - g1)


def _certificate(contact_id: str, g0: float, g1: float, duration: float, half_width: float) -> dict[str, Any]:
    event = _root(g0, g1, duration)
    slope = (g1 - g0) / duration
    before = max(0.0, event - half_width)
    after = min(duration, event + half_width)
    gb = g0 + slope * before
    ga = g0 + slope * after
    if not gb >= 0 >= ga or after - before > 2 * half_width * (1 + 1e-6):
        raise MultibodyContinuousEventError("event bracket differs")
    return {"contact_id":contact_id,"event_time_s":event,"bracket_s":[before,after],"bracket_width_s":after-before,"gap_before_m":gb,"gap_after_m":ga,"affine_gap_slope_m_s":slope,"no_earlier_root":True,"feature_persistent":True}


def compile_multibody_continuous_event_order(gate2_path: Path, gate1_path: Path, predecessor_path: Path, mesh_path: Path, scene_path: Path, candidate_query_path: Path, event_query_path: Path) -> dict[str, Any]:
    evidence = _evidence(gate2_path)
    candidates = compile_multibody_contact_candidates(gate1_path, predecessor_path, mesh_path, scene_path, candidate_query_path)
    if candidates["candidate_witness_receipt_id"] != evidence["candidate_witness_receipt_id"]:
        raise MultibodyContinuousEventError("Gate 2 receipt differs")
    query = json.loads(event_query_path.read_text(encoding="utf-8"))
    expected = {"schema":"worldmodel.multibody-continuous-event-order-query.v1","query_id":"round649-two-edge-continuous-event-order","gate_2_evidence_identity":GATE2,"event_solver":"feature_persistent_affine_signed_gap_root","maximum_event_bracket_width_s":2e-12,"minimum_strict_event_separation_s":0.002,"event_time_tie_tolerance_s":1e-12,"tie_policy":"contact_id_lexicographic_within_time_tolerance","expected_event_order":["environment:sphere--moving-ceiling","interbody:sphere--chain-face"],"authority":AUTHORITY}
    if query != expected:
        raise MultibodyContinuousEventError("event query differs")
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    duration = scene["duration_s"]
    # Stay strictly inside the frozen width so binary subtraction/addition cannot
    # round an exactly-on-boundary bracket to the rejecting side.
    half_width = query["maximum_event_bracket_width_s"] * 0.499
    interbody = candidates["interbody_candidate"]
    environment = candidates["environment_candidate"]
    certs = [
        _certificate("interbody:sphere--chain-face", interbody["start"]["signed_gap_m"], interbody["end"]["signed_gap_m"], duration, half_width),
        _certificate("environment:sphere--moving-ceiling", environment["start_signed_gap_m"], environment["end_signed_gap_m"], duration, half_width),
    ]
    ordered = sorted(certs, key=lambda item: (item["event_time_s"], item["contact_id"]))
    order = [item["contact_id"] for item in ordered]
    separation = ordered[1]["event_time_s"] - ordered[0]["event_time_s"]
    if order != query["expected_event_order"] or separation < query["minimum_strict_event_separation_s"] or separation <= query["event_time_tie_tolerance_s"]:
        raise MultibodyContinuousEventError("strict event order differs")

    tie_time = next(item["event_time_s"] for item in certs if item["contact_id"].startswith("interbody:"))
    alpha = tie_time / duration
    rigid = scene["bodies"][1]
    env = scene["environment"]
    center_z = rigid["start_center_m"][2] + alpha * (rigid["end_center_m"][2] - rigid["start_center_m"][2])
    tie_end_offset = (-center_z - rigid["radius_m"] - (1-alpha) * env["start_offset_m"]) / alpha
    tie_end_gap = -rigid["end_center_m"][2] - tie_end_offset - rigid["radius_m"]
    tie_environment_time = _root(environment["start_signed_gap_m"], tie_end_gap, duration)
    tie_delta = abs(tie_environment_time - tie_time)
    tie_input = ["interbody:sphere--chain-face", "environment:sphere--moving-ceiling"]
    tie_resolved = sorted(tie_input) if tie_delta <= query["event_time_tie_tolerance_s"] else tie_input
    if tie_delta > 1e-15 or tie_resolved != query["expected_event_order"]:
        raise MultibodyContinuousEventError("tie control differs")

    receipt = {
        "schema":"worldmodel.multibody-continuous-event-order-certificate.v1","status":"continuous_event_order_and_tie_policy_verified",
        "gate_2_evidence_identity":GATE2,"candidate_witness_receipt_id":candidates["candidate_witness_receipt_id"],"query_id":query["query_id"],"event_solver":query["event_solver"],
        "event_certificates":{item["contact_id"]:item for item in certs},"resolved_event_order":order,"strict_event_time_separation_s":separation,
        "minimum_strict_event_separation_s":query["minimum_strict_event_separation_s"],"event_time_tie_tolerance_s":query["event_time_tie_tolerance_s"],"tie_policy":query["tie_policy"],
        "tie_control":{"target_event_time_s":tie_time,"derived_environment_end_offset_m":tie_end_offset,"environment_event_time_s":tie_environment_time,"absolute_time_delta_s":tie_delta,"reversed_input_order":tie_input,"resolved_order":tie_resolved},
        "collision_response_computed":False,"simulation_step_computed":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    receipt["continuous_event_order_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt

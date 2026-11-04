from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.coupled_multicontact_scenario_contract import CoupledMulticontactScenarioError, compile_coupled_multicontact_scenario
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

GATE1 = (
    "worldmodel.round648.coupled-multicontact-scenario-contract-evidence.v1",
    "051557b114229b50339de806063d720ab2e141a0c03c32295f361b0c88f00c62",
    "02396f3c386898527c072a99013061352bc15032495b1bbe36574734534f4de1",
)


class MulticontactEventOrderError(ValueError):
    pass


def _event(contact_id: str, start_gap: float, end_gap: float, duration: float, half_width: float) -> dict[str,Any]:
    denominator = start_gap - end_gap
    if not start_gap > 0 >= end_gap or denominator <= 0:
        raise MulticontactEventOrderError("closing gap differs")
    fraction = start_gap / denominator
    lower_fraction = max(0., fraction-half_width)
    upper_fraction = min(1., fraction+half_width)
    lower_gap = start_gap + lower_fraction*(end_gap-start_gap)
    upper_gap = start_gap + upper_fraction*(end_gap-start_gap)
    if not lower_gap > 0 and upper_gap < 0:
        raise MulticontactEventOrderError("event bracket differs")
    return {"contact_id":contact_id,"fraction":fraction,"time_s":fraction*duration,"lower_time_s":lower_fraction*duration,"upper_time_s":upper_fraction*duration,"bracket_width_s":(upper_fraction-lower_fraction)*duration,"lower_gap_m":lower_gap,"upper_gap_m":upper_gap,"no_earlier_event_certificate":True}


def _ordered(events: list[dict[str,Any]], tolerance: float) -> list[str]:
    return [event["contact_id"] for event in sorted(events,key=lambda event:(round(event["time_s"]/tolerance),event["contact_id"]))]


def compile_multicontact_event_order(gate1_path: Path, predecessor_path: Path, mesh_path: Path, scenario_path: Path, query_path: Path) -> dict[str,Any]:
    evidence = json.loads(gate1_path.read_text(encoding="utf-8"))
    unsigned = dict(evidence)
    stored = unsigned.pop("evidence_identity",None)
    if evidence.get("schema") != GATE1[0] or evidence.get("status") != "pass" or stored != GATE1[1] or evidence.get("multicontact_scenario_receipt_id") != GATE1[2] or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or evidence.get("physical_execution_authorized") is not False:
        raise MulticontactEventOrderError("Gate 1 evidence differs")
    try:
        scenario_receipt = compile_coupled_multicontact_scenario(predecessor_path,mesh_path,scenario_path)
    except (CoupledMulticontactScenarioError,OSError,ValueError) as exc:
        raise MulticontactEventOrderError(str(exc)) from exc
    if scenario_receipt["multicontact_scenario_receipt_id"] != GATE1[2]:
        raise MulticontactEventOrderError("Gate 1 scenario replay differs")

    query = json.loads(query_path.read_text(encoding="utf-8"))
    fields = {"schema","query_id","gate1_evidence_identity","gate1_receipt_id","bracket_half_width_fraction","maximum_bracket_width_s","minimum_strict_order_separation_s","event_time_tie_tolerance_s","required_event_order","tie_probe_input_order","tie_policy","authority"}
    environment_id = "environment:n3--moving-plane"
    self_id = "self:n0--n4-n5-n6"
    required = [environment_id,self_id]
    if not isinstance(query,dict) or set(query) != fields or query["schema"] != "worldmodel.multicontact-event-order-certificate-query.v1" or query["query_id"] != "round648-two-contact-event-order" or query["gate1_evidence_identity"] != GATE1[1] or query["gate1_receipt_id"] != GATE1[2] or query["bracket_half_width_fraction"] != 1e-12 or query["maximum_bracket_width_s"] != 3e-14 or query["minimum_strict_order_separation_s"] != .0005 or query["event_time_tie_tolerance_s"] != 1e-12 or query["required_event_order"] != required or query["tie_probe_input_order"] != [self_id,environment_id] or query["tie_policy"] != "contact_id_lexicographic_within_time_tolerance" or query["authority"] != AUTHORITY:
        raise MulticontactEventOrderError("event query differs")

    duration = scenario_receipt["duration_s"]
    self_state = scenario_receipt["self_contact"]
    environment_state = scenario_receipt["environment_contact"]
    events = [
        _event(self_id,self_state["start"]["gap_m"],self_state["end"]["gap_m"],duration,query["bracket_half_width_fraction"]),
        _event(environment_id,environment_state["start_gap_m"],environment_state["end_gap_m"],duration,query["bracket_half_width_fraction"]),
    ]
    events_by_id = {event["contact_id"]:event for event in events}
    strict_order = sorted(events,key=lambda event:(event["time_s"],event["contact_id"]))
    strict_ids = [event["contact_id"] for event in strict_order]
    separation = strict_order[1]["time_s"]-strict_order[0]["time_s"]
    if strict_ids != required or separation < query["minimum_strict_order_separation_s"] or separation <= query["event_time_tie_tolerance_s"] or max(event["bracket_width_s"] for event in events) > query["maximum_bracket_width_s"]:
        raise MulticontactEventOrderError("strict event order differs")

    target_fraction = events_by_id[self_id]["fraction"]
    start_gap = environment_state["start_gap_m"]
    tied_end_gap = start_gap - start_gap/target_fraction
    tie_events_by_id = {
        self_id:_event(self_id,self_state["start"]["gap_m"],self_state["end"]["gap_m"],duration,query["bracket_half_width_fraction"]),
        environment_id:_event(environment_id,start_gap,tied_end_gap,duration,query["bracket_half_width_fraction"]),
    }
    tie_events = [tie_events_by_id[contact_id] for contact_id in query["tie_probe_input_order"]]
    tie_delta = abs(tie_events_by_id[self_id]["time_s"]-tie_events_by_id[environment_id]["time_s"])
    tie_order = _ordered(tie_events,query["event_time_tie_tolerance_s"])
    if tie_delta > query["event_time_tie_tolerance_s"] or tie_order != sorted(required):
        raise MulticontactEventOrderError("tie policy differs")

    receipt = {
        "schema":"worldmodel.multicontact-event-order-certificate.v1","status":"earliest_events_order_and_tie_verified",
        "gate1_evidence_identity":stored,"gate1_receipt_id":GATE1[2],"query_id":query["query_id"],
        "events":sorted(events,key=lambda event:event["contact_id"]),"certified_event_order":strict_ids,"strict_event_time_separation_s":separation,
        "maximum_event_bracket_width_s":max(event["bracket_width_s"] for event in events),"all_no_earlier_event_certificates_verified":True,
        "tie_probe":{"input_order":query["tie_probe_input_order"],"derived_environment_end_gap_m":tied_end_gap,"event_times_s":{contact_id:tie_events_by_id[contact_id]["time_s"] for contact_id in required},"absolute_time_delta_s":tie_delta,"resolved_order":tie_order,"policy":query["tie_policy"],"tolerance_s":query["event_time_tie_tolerance_s"]},
        "event_times_computed":True,"collision_response_computed":False,"simulation_step_computed":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    receipt["event_order_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt

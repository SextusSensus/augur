from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical, _faces, _volume
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle, _distance, _norm, _sub

PREDECESSOR = (
    "worldmodel.round647.packaging-regression-seal-evidence.v1",
    "8589fb44fd76127dbc6be747c71e0a1597b894415694cf2ced34a5aab6192da5",
)
MESH_SHA256 = "1e9e14effe01d709c660c82a10c5fdcc25a2e3f9866f49802ca2d742581144a4"


class CoupledMulticontactScenarioError(ValueError):
    pass


def compile_coupled_multicontact_scenario(predecessor_path: Path, mesh_path: Path, scenario_path: Path) -> dict[str, Any]:
    predecessor = json.loads(predecessor_path.read_text(encoding="utf-8"))
    unsigned = dict(predecessor)
    stored = unsigned.pop("evidence_identity", None)
    if predecessor.get("schema") != PREDECESSOR[0] or predecessor.get("status") != "pass" or predecessor.get("seal_gate_closed") is not True or stored != PREDECESSOR[1] or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or predecessor.get("physical_execution_authorized") is not False:
        raise CoupledMulticontactScenarioError("Round 647 predecessor differs")

    mesh = json.loads(mesh_path.read_text(encoding="utf-8"))
    if hashlib.sha256(canonical(mesh)).hexdigest() != MESH_SHA256:
        raise CoupledMulticontactScenarioError("mesh differs")
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
    fields = {"schema","scenario_id","predecessor_evidence_identity","duration_s","contact_thickness_m","self_contact","environment_contact","start_position_m","end_position_m","expected_event_order","tie_policy","event_time_tie_tolerance_s","authority"}
    self_contact = {"contact_id":"self:n0--n4-n5-n6","kind":"nonlocal_vertex_face","vertex_node_id":"n0","face_node_ids":["n4","n5","n6"],"excluded_graph_distance_edges":1}
    environment = {"contact_id":"environment:n3--moving-plane","kind":"vertex_moving_plane","vertex_node_id":"n3","plane_normal":[0.0,0.0,1.0],"start_plane_offset_m":0.9,"end_plane_offset_m":1.02}
    expected_order = [environment["contact_id"], self_contact["contact_id"]]
    if not isinstance(scenario, dict) or set(scenario) != fields or scenario["schema"] != "worldmodel.coupled-self-environment-two-contact-scenario.v1" or scenario["scenario_id"] != "round648-shared-deformable-two-contact" or scenario["predecessor_evidence_identity"] != PREDECESSOR[1] or scenario["duration_s"] != .01 or scenario["contact_thickness_m"] != .03 or scenario["self_contact"] != self_contact or scenario["environment_contact"] != environment or scenario["expected_event_order"] != expected_order or scenario["tie_policy"] != "contact_id_lexicographic_within_time_tolerance" or scenario["event_time_tie_tolerance_s"] != 1e-12 or scenario["authority"] != AUTHORITY:
        raise CoupledMulticontactScenarioError("scenario differs")

    node_ids = [node["node_id"] for node in mesh["nodes"]]
    start = scenario["start_position_m"]
    end = scenario["end_position_m"]
    for positions in (start, end):
        if set(positions) != set(node_ids) or any(not isinstance(value,list) or len(value) != 3 or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) for x in value) for value in positions.values()):
            raise CoupledMulticontactScenarioError("position state differs")

    graph = {node:set() for node in node_ids}
    incidence: dict[tuple[str,...], int] = {}
    swept_volumes: dict[str,list[float]] = {}
    minimum_volume = math.inf
    for element in mesh["elements"]:
        ids = element["node_ids"]
        for index, first in enumerate(ids):
            for second in ids[index+1:]:
                graph[first].add(second)
                graph[second].add(first)
        for face in _faces(ids):
            key = tuple(sorted(face))
            incidence[key] = incidence.get(key, 0) + 1
        volumes = [_volume([positions[node] for node in ids]) for positions in (start,end)]
        if min(volumes) <= 1e-10:
            raise CoupledMulticontactScenarioError("element inversion differs")
        swept_volumes[element["element_id"]] = volumes
        minimum_volume = min(minimum_volume, *volumes)
    boundary = sorted(face for face,count in incidence.items() if count == 1)
    face = self_contact["face_node_ids"]
    if tuple(sorted(face)) not in boundary:
        raise CoupledMulticontactScenarioError("self-contact face differs")
    topology_distances = {node:_distance(graph,self_contact["vertex_node_id"],node) for node in face}
    if min(topology_distances.values()) <= self_contact["excluded_graph_distance_edges"]:
        raise CoupledMulticontactScenarioError("self-contact topology differs")

    self_values = []
    for positions in (start,end):
        witness,barycentric,region = closest_point_triangle(positions[self_contact["vertex_node_id"]], *(positions[node] for node in face))
        distance = _norm(_sub(positions[self_contact["vertex_node_id"]], witness))
        if region != "face" or min(barycentric) <= 0:
            raise CoupledMulticontactScenarioError("self-contact feature differs")
        self_values.append({"distance_m":distance,"gap_m":distance-scenario["contact_thickness_m"],"barycentric_coordinates":barycentric})
    self_closing = (self_values[0]["gap_m"] - self_values[1]["gap_m"]) / scenario["duration_s"]
    if not self_values[0]["gap_m"] > 0 >= self_values[1]["gap_m"] or self_closing <= 0:
        raise CoupledMulticontactScenarioError("self-contact closing state differs")

    normal = environment["plane_normal"]
    normal_norm = _norm(normal)
    if abs(normal_norm - 1) > 1e-15:
        raise CoupledMulticontactScenarioError("plane normal differs")
    vertex = environment["vertex_node_id"]
    external_gaps = [sum(normal[index]*positions[vertex][index] for index in range(3)) - offset for positions,offset in ((start,environment["start_plane_offset_m"]),(end,environment["end_plane_offset_m"]))]
    external_closing = (external_gaps[0] - external_gaps[1]) / scenario["duration_s"]
    plane_speed = (environment["end_plane_offset_m"] - environment["start_plane_offset_m"]) / scenario["duration_s"]
    if not external_gaps[0] > 0 >= external_gaps[1] or external_closing <= 0 or vertex in face or vertex == self_contact["vertex_node_id"]:
        raise CoupledMulticontactScenarioError("environment contact differs")

    receipt = {
        "schema":"worldmodel.coupled-self-environment-multicontact-scenario.v1",
        "status":"two_contact_shared_body_scenario_verified",
        "predecessor_evidence_identity":stored,
        "scenario_id":scenario["scenario_id"],
        "mesh_id":mesh["mesh_id"],
        "mesh_canonical_sha256":MESH_SHA256,
        "node_count":len(node_ids),"element_count":len(mesh["elements"]),"boundary_face_count":len(boundary),
        "contact_count":2,"contact_ids":expected_order,"shared_deformable_body":True,"distinct_contact_manifolds":True,
        "self_contact":{"contact_id":self_contact["contact_id"],"topological_distance_edges":topology_distances,"start":self_values[0],"end":self_values[1],"relative_normal_closing_speed_m_s":self_closing},
        "environment_contact":{"contact_id":environment["contact_id"],"plane_normal":normal,"plane_normal_norm":normal_norm,"start_gap_m":external_gaps[0],"end_gap_m":external_gaps[1],"plane_normal_speed_m_s":plane_speed,"relative_normal_closing_speed_m_s":external_closing},
        "duration_s":scenario["duration_s"],"contact_thickness_m":scenario["contact_thickness_m"],"expected_event_order":expected_order,"tie_policy":scenario["tie_policy"],"event_time_tie_tolerance_s":scenario["event_time_tie_tolerance_s"],
        "swept_element_endpoint_volume_m3":swept_volumes,"minimum_swept_element_volume_m3":minimum_volume,
        "event_times_computed":False,"collision_response_computed":False,"simulation_step_computed":False,
        "repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    receipt["multicontact_scenario_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt

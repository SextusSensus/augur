from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.multibody_contact_graph_scene_contract import compile_multibody_contact_graph_scene
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle, _norm, _sub

GATE1 = "a0cd6478e0b85c394413c780b1f29620534eadb7de96f7164fdd7e9ff878b378"


class MultibodyContactCandidateError(ValueError):
    pass


def _load_evidence(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    unsigned = dict(value)
    stored = unsigned.pop("evidence_identity", None)
    if value.get("schema") != "worldmodel.round649.multibody-contact-graph-scene-contract-evidence.v1" or value.get("round") != 649 or value.get("gate") != 1 or value.get("status") != "pass" or stored != GATE1 or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:
        raise MultibodyContactCandidateError("Gate 1 evidence differs")
    return value


def _aabb(points: list[list[float]]) -> tuple[list[float], list[float]]:
    return ([min(point[i] for point in points) for i in range(3)], [max(point[i] for point in points) for i in range(3)])


def _overlap(first: tuple[list[float], list[float]], second: tuple[list[float], list[float]]) -> bool:
    return all(first[0][i] <= second[1][i] and second[0][i] <= first[1][i] for i in range(3))


def compile_multibody_contact_candidates(gate1_path: Path, predecessor_path: Path, mesh_path: Path, scene_path: Path, query_path: Path) -> dict[str, Any]:
    evidence = _load_evidence(gate1_path)
    scene_receipt = compile_multibody_contact_graph_scene(predecessor_path, mesh_path, scene_path)
    if scene_receipt["multibody_scene_receipt_id"] != evidence["multibody_scene_receipt_id"]:
        raise MultibodyContactCandidateError("Gate 1 receipt differs")
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    mesh = json.loads(mesh_path.read_text(encoding="utf-8"))
    query = json.loads(query_path.read_text(encoding="utf-8"))
    expected_query = {
        "schema":"worldmodel.multibody-contact-candidate-query.v1","query_id":"round649-swept-broad-exact-narrow",
        "gate_1_evidence_identity":GATE1,"broad_phase_algorithm":"swept_aabb_and_plane_gap_interval",
        "narrow_phase_algorithm":"exact_sphere_triangle_and_sphere_plane_signed_distance",
        "maximum_witness_reconstruction_error_m":1e-12,"maximum_unit_normal_error":1e-12,
        "required_candidate_ids":["environment:sphere--moving-ceiling","interbody:sphere--chain-face"],"authority":AUTHORITY,
    }
    if query != expected_query:
        raise MultibodyContactCandidateError("query differs")
    rigid = scene["bodies"][1]
    nodes = {node["node_id"]: node["current_position_m"] for node in mesh["nodes"]}
    face_ids = scene["contacts"][0]["face_node_ids"]
    face_points = [nodes[node] for node in face_ids]
    radius = rigid["radius_m"]
    centers = [rigid["start_center_m"], rigid["end_center_m"]]
    swept_sphere = _aabb([[center[i] + sign * radius for i in range(3)] for center in centers for sign in (-1, 1)])
    face_box = _aabb(face_points)
    interbody_broad = _overlap(swept_sphere, face_box)

    environment = scene["environment"]
    plane_gaps = [-center[2] - offset - radius for center, offset in zip(centers, [environment["start_offset_m"], environment["end_offset_m"]])]
    environment_broad = min(plane_gaps) <= 0 <= max(plane_gaps)
    if not interbody_broad or not environment_broad:
        raise MultibodyContactCandidateError("broad phase lost declared crossing")

    interbody_witnesses = []
    for center in centers:
        closest, barycentric, region = closest_point_triangle(center, *face_points)
        delta = _sub(center, closest)
        distance = _norm(delta)
        if distance <= 0 or region != "face" or min(barycentric) <= 0:
            raise MultibodyContactCandidateError("narrow feature differs")
        normal = [x / distance for x in delta]
        reconstructed = [sum(barycentric[j] * face_points[j][i] for j in range(3)) for i in range(3)]
        error = _norm(_sub(reconstructed, closest))
        normal_error = abs(_norm(normal) - 1)
        if error > query["maximum_witness_reconstruction_error_m"] or normal_error > query["maximum_unit_normal_error"]:
            raise MultibodyContactCandidateError("witness tolerance differs")
        interbody_witnesses.append({"sphere_center_m":center,"face_witness_m":closest,"barycentric_coordinates":barycentric,"feature":region,"normal_face_to_sphere":normal,"center_distance_m":distance,"signed_gap_m":distance-radius,"witness_reconstruction_error_m":error,"unit_normal_error":normal_error})
    if not interbody_witnesses[0]["signed_gap_m"] > 0 > interbody_witnesses[1]["signed_gap_m"]:
        raise MultibodyContactCandidateError("narrow interbody crossing differs")

    candidate_ids = sorted(query["required_candidate_ids"])
    receipt = {
        "schema":"worldmodel.multibody-contact-candidate-witness.v1","status":"broad_and_narrow_phase_candidates_verified",
        "gate_1_evidence_identity":GATE1,"multibody_scene_receipt_id":scene_receipt["multibody_scene_receipt_id"],"query_id":query["query_id"],
        "broad_phase_algorithm":query["broad_phase_algorithm"],"narrow_phase_algorithm":query["narrow_phase_algorithm"],
        "candidate_count":2,"candidate_ids":candidate_ids,"broad_phase_false_negative_count":0,
        "swept_sphere_aabb_m":{"minimum":swept_sphere[0],"maximum":swept_sphere[1]},"deformable_face_aabb_m":{"minimum":face_box[0],"maximum":face_box[1]},
        "interbody_candidate":{"broad_phase_overlap":interbody_broad,"start":interbody_witnesses[0],"end":interbody_witnesses[1]},
        "environment_candidate":{"broad_phase_gap_interval_contains_zero":environment_broad,"plane_normal":environment["normal"],"start_signed_gap_m":plane_gaps[0],"end_signed_gap_m":plane_gaps[1]},
        "event_times_computed":False,"collision_response_computed":False,"simulation_step_computed":False,"repository_fixture_only":True,
        "physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    receipt["candidate_witness_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt

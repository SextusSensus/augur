from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical, _volume
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle, _norm, _sub

PREDECESSOR = (
    "worldmodel.round648.packaging-regression-seal-evidence.v1",
    "775410089dd7f3c46b357b30af1f741a4488c73100bd3ffafd710c0f6dc2a10d",
)
MESH_SHA256 = "1e9e14effe01d709c660c82a10c5fdcc25a2e3f9866f49802ca2d742581144a4"


class MultibodyContactGraphSceneError(ValueError):
    pass


def _finite_vector(value: object, size: int) -> bool:
    return isinstance(value, list) and len(value) == size and all(
        isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in value
    )


def compile_multibody_contact_graph_scene(predecessor_path: Path, mesh_path: Path, scene_path: Path) -> dict[str, Any]:
    predecessor = json.loads(predecessor_path.read_text(encoding="utf-8"))
    unsigned = dict(predecessor)
    stored = unsigned.pop("evidence_identity", None)
    if (predecessor.get("schema"), stored) != PREDECESSOR or predecessor.get("status") != "pass" or predecessor.get("seal_gate_closed") is not True or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or predecessor.get("physical_execution_authorized") is not False:
        raise MultibodyContactGraphSceneError("Round 648 predecessor differs")

    mesh = json.loads(mesh_path.read_text(encoding="utf-8"))
    if hashlib.sha256(canonical(mesh)).hexdigest() != MESH_SHA256:
        raise MultibodyContactGraphSceneError("mesh differs")
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    fields = {"schema", "scene_id", "predecessor_evidence_identity", "duration_s", "bodies", "environment", "contacts", "authority"}
    if not isinstance(scene, dict) or set(scene) != fields or scene["schema"] != "worldmodel.dimensioned-multibody-contact-graph-scene.v1" or scene["scene_id"] != "round649-deformable-rigid-environment" or scene["predecessor_evidence_identity"] != PREDECESSOR[1] or scene["duration_s"] != 0.01 or scene["authority"] != AUTHORITY:
        raise MultibodyContactGraphSceneError("scene differs")
    if not isinstance(scene["bodies"], list) or len(scene["bodies"]) != 2 or not isinstance(scene["contacts"], list) or len(scene["contacts"]) != 2:
        raise MultibodyContactGraphSceneError("body/contact count differs")

    deformable, rigid = scene["bodies"]
    if deformable != {"body_id":"deformable:chain","kind":"deformable_tetrahedral","mesh_id":"round647-four-tetrahedron-chain","state_frame":"world","position_source":"mesh_current_position_m"}:
        raise MultibodyContactGraphSceneError("deformable body differs")
    rigid_fields = {"body_id","kind","state_frame","radius_m","mass_kg","body_inertia_kg_m2","start_center_m","end_center_m","start_linear_velocity_m_s","start_angular_velocity_rad_s","orientation_quaternion_wxyz"}
    if set(rigid) != rigid_fields or rigid["body_id"] != "rigid:sphere" or rigid["kind"] != "rigid_sphere" or rigid["state_frame"] != "world" or rigid["radius_m"] != 0.1 or rigid["mass_kg"] != 2.0:
        raise MultibodyContactGraphSceneError("rigid body differs")
    for name in ("start_center_m", "end_center_m", "start_linear_velocity_m_s", "start_angular_velocity_rad_s"):
        if not _finite_vector(rigid[name], 3):
            raise MultibodyContactGraphSceneError("rigid state differs")
    if not _finite_vector(rigid["orientation_quaternion_wxyz"], 4) or abs(sum(x*x for x in rigid["orientation_quaternion_wxyz"]) - 1) > 1e-15:
        raise MultibodyContactGraphSceneError("orientation differs")
    inertia = rigid["body_inertia_kg_m2"]
    if not isinstance(inertia, list) or len(inertia) != 3 or any(not _finite_vector(row, 3) for row in inertia) or any(abs(inertia[i][j] - (0.008 if i == j else 0.0)) > 1e-15 for i in range(3) for j in range(3)):
        raise MultibodyContactGraphSceneError("inertia differs")

    nodes = {node["node_id"]: node["current_position_m"] for node in mesh["nodes"]}
    minimum_volume = min(_volume([nodes[node] for node in element["node_ids"]]) for element in mesh["elements"])
    if minimum_volume <= 0:
        raise MultibodyContactGraphSceneError("mesh orientation differs")
    contacts = scene["contacts"]
    expected_contacts = [
        {"contact_id":"interbody:sphere--chain-face","kind":"sphere_deformable_face","body_a":"rigid:sphere","body_b":"deformable:chain","face_node_ids":["n1","n2","n3"]},
        {"contact_id":"environment:sphere--moving-ceiling","kind":"sphere_moving_plane","body_a":"rigid:sphere","body_b":"environment:moving-ceiling"},
    ]
    environment = scene["environment"]
    if contacts != expected_contacts or environment != {"environment_id":"environment:moving-ceiling","kind":"moving_plane","normal":[0.0,0.0,-1.0],"start_offset_m":-0.75,"end_offset_m":-0.35}:
        raise MultibodyContactGraphSceneError("contact graph differs")
    body_ids = {deformable["body_id"], rigid["body_id"], environment["environment_id"]}
    edges = [(contact["body_a"], contact["body_b"]) for contact in contacts]
    if any(a == b or a not in body_ids or b not in body_ids for a,b in edges) or set(sum(([a,b] for a,b in edges), [])) != body_ids:
        raise MultibodyContactGraphSceneError("contact graph topology differs")

    face = contacts[0]["face_node_ids"]
    interbody = []
    ceiling = []
    for center, offset in ((rigid["start_center_m"], environment["start_offset_m"]), (rigid["end_center_m"], environment["end_offset_m"])):
        witness, barycentric, region = closest_point_triangle(center, *(nodes[node] for node in face))
        gap = _norm(_sub(center, witness)) - rigid["radius_m"]
        if region != "face" or min(barycentric) <= 0:
            raise MultibodyContactGraphSceneError("interbody feature differs")
        interbody.append({"gap_m":gap,"closest_point_m":witness,"barycentric_coordinates":barycentric})
        plane_gap = -(center[2]) - offset - rigid["radius_m"]
        ceiling.append(plane_gap)
    if not interbody[0]["gap_m"] > 0 > interbody[1]["gap_m"] or not ceiling[0] > 0 > ceiling[1]:
        raise MultibodyContactGraphSceneError("contact crossing differs")

    receipt = {
        "schema":"worldmodel.multibody-contact-graph-scene-contract.v1","status":"dimensioned_multibody_scene_verified",
        "predecessor_evidence_identity":stored,"scene_id":scene["scene_id"],"duration_s":scene["duration_s"],
        "body_count":2,"environment_count":1,"graph_node_count":3,"contact_edge_count":2,
        "body_ids":[deformable["body_id"],rigid["body_id"]],"environment_ids":[environment["environment_id"]],
        "contact_ids":[contact["contact_id"] for contact in contacts],"contact_graph_edges":[list(edge) for edge in edges],"contact_graph_connected":True,
        "rigid_mass_kg":rigid["mass_kg"],"rigid_inertia_eigenvalues_kg_m2":[0.008,0.008,0.008],"rigid_orientation_unit_norm":True,
        "deformable_node_count":len(nodes),"deformable_element_count":len(mesh["elements"]),"minimum_reference_element_volume_m3":minimum_volume,
        "interbody_contact":{"start":interbody[0],"end":interbody[1],"relative_closing_speed_m_s":(interbody[0]["gap_m"]-interbody[1]["gap_m"])/scene["duration_s"]},
        "environment_contact":{"start_gap_m":ceiling[0],"end_gap_m":ceiling[1],"relative_closing_speed_m_s":(ceiling[0]-ceiling[1])/scene["duration_s"]},
        "event_times_computed":False,"collision_response_computed":False,"simulation_step_computed":False,"repository_fixture_only":True,
        "physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    receipt["multibody_scene_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt

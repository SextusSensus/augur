from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.multibody_contact_graph_scene_contract import MultibodyContactGraphSceneError, compile_multibody_contact_graph_scene
from src.nonlocal_tetrahedral_chain_contract import canonical


def main() -> int:
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    predecessor = ROOT / "data/round-648-packaging-regression-seal-evidence.json"
    mesh = ROOT / "examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json"
    scene_path = ROOT / "examples/round649_multibody_contact_graph/multibody-scene.json"
    scene = json.loads(scene_path.read_text(encoding="utf-8"))

    def compile_value(value=scene, predecessor_value=predecessor, mesh_value=mesh):
        with tempfile.TemporaryDirectory(prefix="wm649-g1-value-") as temporary:
            path = Path(temporary) / "scene.json"
            path.write_bytes(canonical(value))
            return compile_multibody_contact_graph_scene(predecessor_value, mesh_value, path)

    def rejected(value=scene, predecessor_value=predecessor, mesh_value=mesh) -> bool:
        try:
            compile_value(value, predecessor_value, mesh_value)
        except (MultibodyContactGraphSceneError, OSError, ValueError):
            return True
        return False

    receipt = compile_multibody_contact_graph_scene(predecessor, mesh, scene_path)
    interbody = receipt["interbody_contact"]
    environment = receipt["environment_contact"]
    check("round648_seal_lineage_bound", receipt["predecessor_evidence_identity"] == "775410089dd7f3c46b357b30af1f741a4488c73100bd3ffafd710c0f6dc2a10d")
    check("dimensioned_multibody_scene_verified", receipt["schema"] == "worldmodel.multibody-contact-graph-scene-contract.v1" and receipt["status"] == "dimensioned_multibody_scene_verified")
    check("independent_body_identities_preserved", receipt["body_count"] == 2 and receipt["body_ids"] == ["deformable:chain", "rigid:sphere"])
    check("typed_environment_identity_preserved", receipt["environment_count"] == 1 and receipt["environment_ids"] == ["environment:moving-ceiling"])
    check("connected_typed_contact_graph", receipt["graph_node_count"] == 3 and receipt["contact_edge_count"] == 2 and receipt["contact_graph_connected"] and len({tuple(edge) for edge in receipt["contact_graph_edges"]}) == 2)
    check("positive_rigid_mass_and_inertia", receipt["rigid_mass_kg"] == 2.0 and min(receipt["rigid_inertia_eigenvalues_kg_m2"]) > 0)
    check("unit_rigid_orientation", receipt["rigid_orientation_unit_norm"])
    check("positive_deformable_orientation", receipt["deformable_node_count"] == 7 and receipt["deformable_element_count"] == 4 and receipt["minimum_reference_element_volume_m3"] > 0)
    check("interbody_face_witness_interior", min(interbody["start"]["barycentric_coordinates"] + interbody["end"]["barycentric_coordinates"]) > 0)
    check("interbody_gap_crosses_horizon", interbody["start"]["gap_m"] > 0 > interbody["end"]["gap_m"] and interbody["relative_closing_speed_m_s"] > 0)
    check("environment_gap_crosses_horizon", environment["start_gap_m"] > 0 > environment["end_gap_m"] and environment["relative_closing_speed_m_s"] > 0)
    check("scenario_only_nonexecuting_boundary", not any(receipt[name] for name in ("event_times_computed","collision_response_computed","simulation_step_computed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
    check("deterministic_receipt", compile_multibody_contact_graph_scene(predecessor, mesh, scene_path)["multibody_scene_receipt_id"] == receipt["multibody_scene_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm649-g1-") as temporary:
        root = Path(temporary)
        output = root / "deep/output.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_multibody_contact_graph_scene_contract.py"), "--predecessor", str(predecessor), "--mesh", str(mesh), "--scene", str(scene_path), "--output", str(output)], cwd=root, capture_output=True, text=True)
        check("cli_relocation_verified", run.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["multibody_scene_receipt_id"] == receipt["multibody_scene_receipt_id"])

        inertia = copy.deepcopy(scene)
        inertia["bodies"][1]["body_inertia_kg_m2"][2][2] = -0.008
        duplicate = copy.deepcopy(scene)
        duplicate["contacts"][1]["body_b"] = "rigid:sphere"
        identity = copy.deepcopy(scene)
        identity["bodies"][1]["body_id"] = "deformable:chain"
        check("inertia_topology_and_identity_attacks_rejected", rejected(inertia) and rejected(duplicate) and rejected(identity))

        predecessor_json = json.loads(predecessor.read_text(encoding="utf-8"))
        predecessor_json["evidence_identity"] = "0" * 64
        bad_predecessor = root / "predecessor.json"
        bad_predecessor.write_bytes(canonical(predecessor_json))
        authority = copy.deepcopy(scene)
        authority["authority"]["physical_execution_authorized"] = True
        nonfinite = copy.deepcopy(scene)
        nonfinite["bodies"][1]["start_center_m"][0] = float("nan")
        dimensions = copy.deepcopy(scene)
        dimensions["bodies"][1]["start_center_m"].pop()
        check("lineage_authority_nonfinite_and_dimension_attacks_rejected", rejected(predecessor_value=bad_predecessor) and rejected(authority) and rejected(nonfinite) and rejected(dimensions))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema":"worldmodel.round649.multibody-contact-graph-scene-contract-evidence.v1","round":649,"gate":1,
        "status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,
        "multibody_scene_receipt_id":receipt["multibody_scene_receipt_id"],"predecessor_evidence_identity":receipt["predecessor_evidence_identity"],
        "body_count":receipt["body_count"],"environment_count":receipt["environment_count"],"contact_edge_count":receipt["contact_edge_count"],
        "interbody_start_gap_m":interbody["start"]["gap_m"],"interbody_end_gap_m":interbody["end"]["gap_m"],
        "environment_start_gap_m":environment["start_gap_m"],"environment_end_gap_m":environment["end_gap_m"],
        "repository_fixture_only":True,"event_times_computed":False,"collision_response_computed":False,"simulation_step_computed":False,
        "physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-649-multibody-contact-graph-scene-contract-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

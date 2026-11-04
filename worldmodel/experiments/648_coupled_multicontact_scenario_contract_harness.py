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

from src.coupled_multicontact_scenario_contract import CoupledMulticontactScenarioError, compile_coupled_multicontact_scenario
from src.nonlocal_tetrahedral_chain_contract import canonical


def main() -> int:
    checks: list[dict[str,object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name":name,"passed":bool(value)})

    predecessor = ROOT / "data/round-647-packaging-regression-seal-evidence.json"
    mesh = ROOT / "examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json"
    scenario_path = ROOT / "examples/round648_coupled_multicontact/two-contact-scenario.json"
    scenario = json.loads(scenario_path.read_text(encoding="utf-8"))

    def compile_values(scenario_value=scenario, mesh_path=mesh, predecessor_path=predecessor):
        with tempfile.TemporaryDirectory(prefix="wm648-g1-value-") as temporary:
            path = Path(temporary) / "scenario.json"
            path.write_bytes(canonical(scenario_value))
            return compile_coupled_multicontact_scenario(predecessor_path,mesh_path,path)

    def rejected(scenario_value=scenario, mesh_path=mesh, predecessor_path=predecessor) -> bool:
        try:
            compile_values(scenario_value,mesh_path,predecessor_path)
        except (CoupledMulticontactScenarioError,OSError,ValueError):
            return True
        return False

    receipt = compile_coupled_multicontact_scenario(predecessor,mesh,scenario_path)
    self_contact = receipt["self_contact"]
    environment = receipt["environment_contact"]
    check("round647_seal_lineage_bound", receipt["predecessor_evidence_identity"] == "8589fb44fd76127dbc6be747c71e0a1597b894415694cf2ced34a5aab6192da5")
    check("two_contact_scenario_contract_verified", receipt["schema"] == "worldmodel.coupled-self-environment-multicontact-scenario.v1" and receipt["status"] == "two_contact_shared_body_scenario_verified")
    check("dimensioned_connected_mesh_reused", receipt["node_count"] == 7 and receipt["element_count"] == 4 and receipt["boundary_face_count"] == 10)
    check("positive_endpoint_orientations", receipt["minimum_swept_element_volume_m3"] > .02 and len(receipt["swept_element_endpoint_volume_m3"]) == 4)
    check("two_distinct_shared_body_contacts", receipt["contact_count"] == 2 and len(set(receipt["contact_ids"])) == 2 and receipt["shared_deformable_body"] and receipt["distinct_contact_manifolds"])
    check("self_contact_topology_nonlocal", self_contact["topological_distance_edges"] == {"n4":2,"n5":2,"n6":2})
    check("self_contact_interior_witness_persistent", min(self_contact["start"]["barycentric_coordinates"] + self_contact["end"]["barycentric_coordinates"]) > 0 and max(abs(a-b) for a,b in zip(self_contact["start"]["barycentric_coordinates"],self_contact["end"]["barycentric_coordinates"])) < 1e-14)
    check("self_contact_closes_across_horizon", self_contact["start"]["gap_m"] > 0 > self_contact["end"]["gap_m"] and abs(self_contact["relative_normal_closing_speed_m_s"]-5) < 1e-12)
    check("environment_plane_unit_normal", environment["plane_normal"] == [0.,0.,1.] and environment["plane_normal_norm"] == 1.)
    check("environment_contact_closes_across_horizon", environment["start_gap_m"] > 0 > environment["end_gap_m"] and abs(environment["relative_normal_closing_speed_m_s"]-12) < 1e-12)
    check("event_order_and_tie_policy_declared", receipt["expected_event_order"] == ["environment:n3--moving-plane","self:n0--n4-n5-n6"] and receipt["tie_policy"] == "contact_id_lexicographic_within_time_tolerance" and receipt["event_time_tie_tolerance_s"] == 1e-12)
    check("scenario_only_nonexecuting_boundary", not receipt["event_times_computed"] and not receipt["collision_response_computed"] and not receipt["simulation_step_computed"] and not receipt["physical_dynamics_executed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"])
    check("deterministic_receipt", compile_coupled_multicontact_scenario(predecessor,mesh,scenario_path)["multicontact_scenario_receipt_id"] == receipt["multicontact_scenario_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm648-g1-") as temporary:
        root = Path(temporary)
        output = root / "deep/output.json"
        run = subprocess.run([sys.executable,str(ROOT / "build_coupled_multicontact_scenario_contract.py"),"--predecessor",str(predecessor),"--mesh",str(mesh),"--scenario",str(scenario_path),"--output",str(output)],cwd=root,capture_output=True,text=True)
        check("cli_relocation_verified", run.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["multicontact_scenario_receipt_id"] == receipt["multicontact_scenario_receipt_id"])

        inverted_mesh = json.loads(mesh.read_text(encoding="utf-8"))
        inverted_mesh["elements"][0]["node_ids"][1],inverted_mesh["elements"][0]["node_ids"][2] = inverted_mesh["elements"][0]["node_ids"][2],inverted_mesh["elements"][0]["node_ids"][1]
        inverted_path = root / "mesh.json"
        inverted_path.write_bytes(canonical(inverted_mesh))
        local = copy.deepcopy(scenario)
        local["self_contact"]["excluded_graph_distance_edges"] = 2
        duplicate = copy.deepcopy(scenario)
        duplicate["environment_contact"]["vertex_node_id"] = "n0"
        check("mesh_topology_and_contact_distinctness_attacks_rejected", rejected(mesh_path=inverted_path) and rejected(local) and rejected(duplicate))

        predecessor_value = json.loads(predecessor.read_text(encoding="utf-8"))
        predecessor_value["evidence_identity"] = "0"*64
        predecessor_path = root / "predecessor.json"
        predecessor_path.write_bytes(canonical(predecessor_value))
        authority = copy.deepcopy(scenario)
        authority["authority"]["physical_execution_authorized"] = True
        nonfinite = copy.deepcopy(scenario)
        nonfinite["start_position_m"]["n1"][0] = float("nan")
        order = copy.deepcopy(scenario)
        order["expected_event_order"].reverse()
        check("lineage_authority_nonfinite_and_order_attacks_rejected", rejected(predecessor_path=predecessor_path) and rejected(authority) and rejected(nonfinite) and rejected(order))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema":"worldmodel.round648.coupled-multicontact-scenario-contract-evidence.v1","round":648,"gate":1,
        "status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,
        "multicontact_scenario_receipt_id":receipt["multicontact_scenario_receipt_id"],"predecessor_evidence_identity":receipt["predecessor_evidence_identity"],
        "contact_count":receipt["contact_count"],"contact_ids":receipt["contact_ids"],"minimum_swept_element_volume_m3":receipt["minimum_swept_element_volume_m3"],
        "self_contact_start_gap_m":self_contact["start"]["gap_m"],"self_contact_end_gap_m":self_contact["end"]["gap_m"],"environment_start_gap_m":environment["start_gap_m"],"environment_end_gap_m":environment["end_gap_m"],
        "repository_fixture_only":True,"event_times_computed":False,"collision_response_computed":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-648-coupled-multicontact-scenario-contract-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

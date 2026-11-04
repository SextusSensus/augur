from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.nonlocal_tetrahedral_chain_contract import canonical
from src.stacked_multicontact_jacobian import StackedMulticontactJacobianError, compile_stacked_multicontact_jacobian


def main() -> int:
    checks: list[dict[str,object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name":name,"passed":bool(value)})

    data = ROOT / "data"
    base = ROOT / "examples/round648_coupled_multicontact"
    gate1 = data / "round-648-coupled-multicontact-scenario-contract-evidence.json"
    gate2 = data / "round-648-multicontact-event-order-certificate-evidence.json"
    predecessor = data / "round-647-packaging-regression-seal-evidence.json"
    mesh = ROOT / "examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json"
    scenario = base / "two-contact-scenario.json"
    event_query = base / "event-order-certificate-query.json"
    query_path = base / "stacked-contact-jacobian-query.json"
    query = json.loads(query_path.read_text(encoding="utf-8"))

    def compile_value(value=query,evidence=gate2):
        with tempfile.TemporaryDirectory(prefix="wm648-g3-value-") as temporary:
            path = Path(temporary) / "query.json"
            path.write_bytes(canonical(value))
            return compile_stacked_multicontact_jacobian(gate1,evidence,predecessor,mesh,scenario,event_query,path)

    def rejected(value=query,evidence=gate2) -> bool:
        try:
            compile_value(value,evidence)
        except (StackedMulticontactJacobianError,OSError,ValueError):
            return True
        return False

    receipt = compile_stacked_multicontact_jacobian(gate1,gate2,predecessor,mesh,scenario,event_query,query_path)
    velocities = receipt["relative_velocity_frame_m_s"]
    check("gate2_lineage_and_event_replay_bound", receipt["gate2_evidence_identity"] == "2f464ce2277fa389ac59411e87f0d57e59d217fe3ced4ee360ff73def8468f9f")
    check("stacked_kinematics_contract_verified", receipt["schema"] == "worldmodel.stacked-multicontact-jacobian.v1" and receipt["status"] == "stacked_frames_jacobians_rank_covariance_power_verified")
    check("exact_tie_evaluation_time_bound", receipt["evaluation_mode"] == "exact_tie_probe" and abs(receipt["evaluation_time_s"]-.0090272059936781) < 1e-15)
    check("both_frames_right_handed_orthonormal", set(receipt["contact_frames"]) == {"environment:n3--moving-plane","self:n0--n4-n5-n6"} and receipt["frame_orthogonality_max_error"] < 3e-15 and receipt["frame_handedness_minimum"] > 1-3e-15)
    check("stacked_shape_and_node_order_verified", receipt["stacked_jacobian_shape"] == [6,21] and receipt["node_order"] == ["n0","n1","n2","n3","n4","n5","n6"])
    check("stacked_operator_full_row_rank", receipt["stacked_jacobian_rank"] == 6 and min(receipt["stacked_jacobian_singular_values"]) > .99)
    check("two_contact_sparsity_verified", receipt["stacked_jacobian_nonzero_count"] == 39)
    check("relative_contact_velocities_verified", abs(velocities[0]+11.077624690300814) < 1e-12 and velocities[1:3] == [0.,0.] and max(abs(a-b) for a,b in zip(velocities[3:],[-5.,1.2,-.7])) < 3e-14)
    check("moving_plane_velocity_subtracted", receipt["environment_plane_normal_speed_m_s"] > 11 and receipt["environment_plane_velocity_m_s"] == [0.,0.,receipt["environment_plane_normal_speed_m_s"]])
    check("direct_and_matrix_projection_agree", receipt["direct_projection_max_error_m_s"] < 1e-14)
    check("body_plane_virtual_power_duality", receipt["power_duality_error_w"] == 0 and abs(receipt["contact_relative_power_w"]-(receipt["nodal_power_w"]+receipt["environment_plane_power_w"])) < 1e-14)
    check("proper_rotation_covariance_verified", receipt["rotation_covariance_component_error_m_s"] < 3e-15 and receipt["rotation_covariance_generalized_impulse_error_n_s"] == 0)
    check("kinematics_only_nonexecuting_boundary", not receipt["contact_response_solved"] and not receipt["simulation_step_computed"] and not receipt["physical_dynamics_executed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"])
    check("deterministic_receipt", compile_stacked_multicontact_jacobian(gate1,gate2,predecessor,mesh,scenario,event_query,query_path)["stacked_jacobian_receipt_id"] == receipt["stacked_jacobian_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm648-g3-") as temporary:
        root = Path(temporary)
        output = root / "deep/output.json"
        run = subprocess.run([sys.executable,str(ROOT / "build_stacked_multicontact_jacobian.py"),"--gate1",str(gate1),"--gate2",str(gate2),"--predecessor",str(predecessor),"--mesh",str(mesh),"--scenario",str(scenario),"--event-query",str(event_query),"--query",str(query_path),"--output",str(output)],cwd=root,capture_output=True,text=True)
        check("cli_relocation_verified", run.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["stacked_jacobian_receipt_id"] == receipt["stacked_jacobian_receipt_id"])
        attacks = []
        mode = copy.deepcopy(query); mode["evaluation_mode"] = "first_event"
        velocity = copy.deepcopy(query); del velocity["nodal_velocity_m_s"]["n3"]
        tangent = copy.deepcopy(query); tangent["environment_plane_tangent_reference"] = [0.,0.,1.]
        impulse = copy.deepcopy(query); impulse["frame_impulses_n_s"]["environment:n3--moving-plane"] = [3.,.2]
        rotation = copy.deepcopy(query); rotation["covariance_rotation"][0][0] = 1.
        rank = copy.deepcopy(query); rank["minimum_stacked_rank"] = 5
        authority = copy.deepcopy(query); authority["authority"]["physical_execution_authorized"] = True
        attacks.extend((mode,velocity,tangent,impulse,rotation,rank,authority))
        gate2_value = json.loads(gate2.read_text(encoding="utf-8")); gate2_value["evidence_identity"] = "0"*64
        attacked_gate2 = root / "gate2.json"; attacked_gate2.write_bytes(canonical(gate2_value))
        check("mode_missing_velocity_tangent_impulse_rotation_rank_authority_and_lineage_attacks_rejected", all(rejected(value) for value in attacks) and rejected(evidence=attacked_gate2))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema":"worldmodel.round648.stacked-multicontact-jacobian-evidence.v1","round":648,"gate":3,"status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,
        "stacked_jacobian_receipt_id":receipt["stacked_jacobian_receipt_id"],"gate2_evidence_identity":receipt["gate2_evidence_identity"],"evaluation_time_s":receipt["evaluation_time_s"],"stacked_jacobian_shape":receipt["stacked_jacobian_shape"],"stacked_jacobian_rank":receipt["stacked_jacobian_rank"],"stacked_jacobian_nonzero_count":receipt["stacked_jacobian_nonzero_count"],"relative_velocity_frame_m_s":receipt["relative_velocity_frame_m_s"],"power_duality_error_w":receipt["power_duality_error_w"],"rotation_covariance_component_error_m_s":receipt["rotation_covariance_component_error_m_s"],
        "repository_fixture_only":True,"contact_response_solved":False,"simulation_step_computed":False,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (data / "round-648-stacked-multicontact-jacobian-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

from src.multibody_contact_candidate_witness import MultibodyContactCandidateError, compile_multibody_contact_candidates
from src.nonlocal_tetrahedral_chain_contract import canonical


def main() -> int:
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    gate1 = ROOT / "data/round-649-multibody-contact-graph-scene-contract-evidence.json"
    predecessor = ROOT / "data/round-648-packaging-regression-seal-evidence.json"
    mesh = ROOT / "examples/round648_coupled_multicontact/nonlocal-tetrahedral-chain.json"
    scene = ROOT / "examples/round649_multibody_contact_graph/multibody-scene.json"
    query_path = ROOT / "examples/round649_multibody_contact_graph/contact-candidate-query.json"
    query = json.loads(query_path.read_text(encoding="utf-8"))

    def compile_value(query_value=query, gate1_value=gate1, scene_value=scene):
        with tempfile.TemporaryDirectory(prefix="wm649-g2-value-") as temporary:
            path = Path(temporary) / "query.json"
            path.write_bytes(canonical(query_value))
            return compile_multibody_contact_candidates(gate1_value, predecessor, mesh, scene_value, path)

    def rejected(query_value=query, gate1_value=gate1, scene_value=scene) -> bool:
        try:
            compile_value(query_value, gate1_value, scene_value)
        except (MultibodyContactCandidateError, OSError, ValueError):
            return True
        return False

    receipt = compile_multibody_contact_candidates(gate1, predecessor, mesh, scene, query_path)
    interbody = receipt["interbody_candidate"]
    environment = receipt["environment_candidate"]
    check("gate1_identity_and_scene_receipt_bound", receipt["gate_1_evidence_identity"] == "a0cd6478e0b85c394413c780b1f29620534eadb7de96f7164fdd7e9ff878b378" and receipt["multibody_scene_receipt_id"] == "4ac0c78f39f2236f1426bcf1e101f30ee64d98984512faf599808c70baa99f44")
    check("broad_and_narrow_phase_contract_verified", receipt["schema"] == "worldmodel.multibody-contact-candidate-witness.v1" and receipt["status"] == "broad_and_narrow_phase_candidates_verified")
    check("exact_declared_candidate_set", receipt["candidate_count"] == 2 and receipt["candidate_ids"] == ["environment:sphere--moving-ceiling", "interbody:sphere--chain-face"])
    check("swept_aabb_interbody_candidate_retained", interbody["broad_phase_overlap"] and receipt["swept_sphere_aabb_m"]["minimum"] == [0.26220084679281463] * 3)
    check("plane_gap_interval_candidate_retained", environment["broad_phase_gap_interval_contains_zero"])
    check("broad_phase_has_no_declared_false_negative", receipt["broad_phase_false_negative_count"] == 0)
    check("start_sphere_triangle_face_witness", interbody["start"]["feature"] == "face" and min(interbody["start"]["barycentric_coordinates"]) > 0)
    check("end_sphere_triangle_face_witness", interbody["end"]["feature"] == "face" and min(interbody["end"]["barycentric_coordinates"]) > 0)
    check("interbody_signed_gap_crossing_exact", abs(interbody["start"]["signed_gap_m"] - 0.2) < 1e-14 and abs(interbody["end"]["signed_gap_m"] + 0.05) < 1e-14)
    check("environment_signed_gap_crossing_exact", environment["start_signed_gap_m"] > 0 > environment["end_signed_gap_m"])
    check("witness_reconstruction_and_unit_norm", max(interbody[phase][metric] for phase in ("start","end") for metric in ("witness_reconstruction_error_m","unit_normal_error")) <= 1e-12)
    check("candidate_only_nonexecuting_boundary", not any(receipt[name] for name in ("event_times_computed","collision_response_computed","simulation_step_computed","physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
    check("deterministic_receipt", compile_multibody_contact_candidates(gate1, predecessor, mesh, scene, query_path)["candidate_witness_receipt_id"] == receipt["candidate_witness_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm649-g2-") as temporary:
        root = Path(temporary)
        output = root / "deep/output.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_multibody_contact_candidates.py"), "--gate1", str(gate1), "--predecessor", str(predecessor), "--mesh", str(mesh), "--scene", str(scene), "--query", str(query_path), "--output", str(output)], cwd=root, capture_output=True, text=True)
        check("cli_relocation_verified", run.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["candidate_witness_receipt_id"] == receipt["candidate_witness_receipt_id"])

        missing = copy.deepcopy(query)
        missing["required_candidate_ids"].pop()
        algorithm = copy.deepcopy(query)
        algorithm["narrow_phase_algorithm"] = "visual_mesh_guess"
        authority = copy.deepcopy(query)
        authority["authority"]["physical_execution_authorized"] = True
        check("candidate_algorithm_and_authority_attacks_rejected", rejected(missing) and rejected(algorithm) and rejected(authority))

        gate1_json = json.loads(gate1.read_text(encoding="utf-8"))
        gate1_json["evidence_identity"] = "0" * 64
        bad_gate1 = root / "gate1.json"
        bad_gate1.write_bytes(canonical(gate1_json))
        bad_scene_json = json.loads(scene.read_text(encoding="utf-8"))
        bad_scene_json["bodies"][1]["end_center_m"] = [2.0, 2.0, 2.0]
        bad_scene = root / "scene.json"
        bad_scene.write_bytes(canonical(bad_scene_json))
        tolerance = copy.deepcopy(query)
        tolerance["maximum_unit_normal_error"] = -1.0
        check("lineage_crossing_and_tolerance_attacks_rejected", rejected(gate1_value=bad_gate1) and rejected(scene_value=bad_scene) and rejected(tolerance))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema":"worldmodel.round649.multibody-contact-candidate-witness-evidence.v1","round":649,"gate":2,
        "status":"pass" if passed == 16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,
        "candidate_witness_receipt_id":receipt["candidate_witness_receipt_id"],"gate_1_evidence_identity":receipt["gate_1_evidence_identity"],
        "candidate_count":receipt["candidate_count"],"broad_phase_false_negative_count":receipt["broad_phase_false_negative_count"],
        "interbody_start_gap_m":interbody["start"]["signed_gap_m"],"interbody_end_gap_m":interbody["end"]["signed_gap_m"],
        "environment_start_gap_m":environment["start_signed_gap_m"],"environment_end_gap_m":environment["end_signed_gap_m"],
        "repository_fixture_only":True,"event_times_computed":False,"collision_response_computed":False,"simulation_step_computed":False,
        "physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-649-multibody-contact-candidate-witness-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

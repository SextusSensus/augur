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

from src.multistep_geometry_jacobian_relinearization import (
    MultistepGeometryJacobianError,
    compile_multistep_geometry_jacobian,
)
from src.nonlocal_tetrahedral_chain_contract import canonical

SEAL = ROOT / "data/round-651-packaging-regression-seal-evidence.json"
GATE1 = ROOT / "data/round-652-multistep-physical-belief-rollout-contract-evidence.json"
GATE2 = ROOT / "data/round-652-multistep-belief-reconciliation-evidence.json"
ROLLOUT = ROOT / "examples/round652_multistep_physical_belief_rollout/rollout-contract.json"
BELIEF = ROOT / "examples/round652_multistep_physical_belief_rollout/belief-reconciliation-input.json"
POLICY = ROOT / "examples/round652_multistep_physical_belief_rollout/geometry-jacobian-policy.json"


def compile_geometry(policy: Path = POLICY, gate2: Path = GATE2):
    return compile_multistep_geometry_jacobian(SEAL, GATE1, gate2, ROLLOUT, BELIEF, policy)


def main() -> int:
    result = compile_geometry()
    records = result["node_records"]
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check("gate2_identity_and_receipt_replayed", result["gate_2_evidence_identity"] == "7d527ee96b0012b78e4eddf3dee601184de745faf30882227177b0f25c685063" and result["multistep_belief_reconciliation_receipt_id"] == "354db230ef6b6260a03500176d5dc05ad4fc579143439434cf1742515b6862ef")
    check("all_forty_belief_nodes_relinearized", result["node_count"] == 40 and result["geometry_regenerated_at_every_node"] and result["jacobian_relinearized_at_every_node"])
    check("two_contact_candidates_per_node", result["contact_candidate_count"] == 80 and all(set(r["environment_geometry"]) == {"contact_id", "plane_offset_m", "signed_gap_m"} for r in records))
    check("interbody_gaps_strictly_positive", result["minimum_interbody_signed_gap_m"] >= 0.001 and result["maximum_interbody_signed_gap_m"] > result["minimum_interbody_signed_gap_m"])
    check("moving_environment_grazing_gap_closure", result["maximum_absolute_environment_signed_gap_m"] <= 1e-12)
    check("closest_feature_transition_detected", result["closest_feature_counts"] == {"face": 13, "edge_01": 27})
    check("barycentric_witnesses_valid", all(abs(sum(r["interbody_geometry"]["barycentric_coordinates"]) - 1.0) <= 1e-12 and min(r["interbody_geometry"]["barycentric_coordinates"]) >= -1e-12 for r in records))
    check("right_handed_orthonormal_contact_frames", all(all(abs(frame["frame_determinant"] - 1.0) <= 1e-12 and frame["orthonormality_error"] <= 1e-12 for frame in r["contact_frames"]) for r in records))
    check("all_jacobians_are_six_by_twenty_seven", all(r["jacobian_shape"] == [6, 27] and len(r["relative_velocity_jacobian"]) == 6 and all(len(row) == 27 for row in r["relative_velocity_jacobian"]) for r in records))
    check("all_jacobians_have_full_contact_rank", result["minimum_jacobian_rank"] == 6 and all(r["jacobian_rank"] == 6 for r in records))
    check("direct_relative_velocity_closure", result["maximum_velocity_closure_error_m_s"] <= 1e-10)
    check("fresh_observation_changes_geometry", result["fresh_observation_interbody_gap_effect_m"] > 1e-7)
    check("belief_and_geometry_ancestry_preserved", all(bool(r["belief_state_receipt_id"]) and len(r["action_path"]) == r["depth"] for r in records))
    check("unique_geometry_jacobian_receipts", len({r["geometry_jacobian_receipt_id"] for r in records}) == 40)
    check("deterministic_multistep_geometry_receipt", compile_geometry()["multistep_geometry_jacobian_receipt_id"] == result["multistep_geometry_jacobian_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm652-g3-") as temporary:
        td = Path(temporary)
        output = td / "nested/geometry.json"
        run = subprocess.run(
            [sys.executable, str(ROOT / "build_multistep_geometry_jacobian.py"), "--seal", str(SEAL), "--gate1", str(GATE1), "--gate2", str(GATE2), "--rollout-contract", str(ROLLOUT), "--belief-input", str(BELIEF), "--policy", str(POLICY), "--output", str(output)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )
        source = json.loads(POLICY.read_text(encoding="utf-8"))
        attacks = []
        mutations = (
            lambda x: x["interbody_contact"].__setitem__("rigid_radius_m", 0.2),
            lambda x: x["interbody_contact"].__setitem__("allowed_closest_features", ["face"]),
            lambda x: x["environment_contact"].__setitem__("plane_offset_at_root_m", -0.3),
            lambda x: x["environment_contact"].__setitem__("plane_offset_velocity_m_s", 0.0),
            lambda x: x["jacobian"].__setitem__("shape", [3, 27]),
            lambda x: x["jacobian"].__setitem__("required_rank", 3),
            lambda x: x["modalities"].__setitem__("video_output", True),
            lambda x: x["authority"].__setitem__("physical_execution_authorized", True),
        )
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(source)
            mutate(changed)
            path = td / f"attack-{index}.json"
            path.write_bytes(canonical(changed))
            try:
                compile_geometry(path)
                attacks.append(False)
            except (MultistepGeometryJacobianError, ValueError, OSError):
                attacks.append(True)
        damaged = json.loads(GATE2.read_text(encoding="utf-8"))
        damaged["evidence_identity"] = "0" * 64
        damaged_path = td / "damaged-gate2.json"
        damaged_path.write_bytes(canonical(damaged))
        try:
            compile_geometry(POLICY, damaged_path)
            attacks.append(False)
        except (MultistepGeometryJacobianError, ValueError, OSError):
            attacks.append(True)
        installed = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("cli_and_geometry_feature_plane_jacobian_modality_authority_gate2_controls", run.returncode == 0 and installed.get("multistep_geometry_jacobian_receipt_id") == result["multistep_geometry_jacobian_receipt_id"] and all(attacks) and not any(result[key] for key in ("rollout_dynamics_executed", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round652.multistep-geometry-jacobian-evidence.v1",
        "round": 652,
        "gate": 3,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate_2_evidence_identity": result["gate_2_evidence_identity"],
        "multistep_belief_reconciliation_receipt_id": result["multistep_belief_reconciliation_receipt_id"],
        "multistep_geometry_jacobian_receipt_id": result["multistep_geometry_jacobian_receipt_id"],
        "node_count": result["node_count"],
        "contact_candidate_count": result["contact_candidate_count"],
        "closest_feature_counts": result["closest_feature_counts"],
        "minimum_interbody_signed_gap_m": result["minimum_interbody_signed_gap_m"],
        "maximum_absolute_environment_signed_gap_m": result["maximum_absolute_environment_signed_gap_m"],
        "minimum_jacobian_rank": result["minimum_jacobian_rank"],
        "maximum_velocity_closure_error_m_s": result["maximum_velocity_closure_error_m_s"],
        "fresh_observation_interbody_gap_effect_m": result["fresh_observation_interbody_gap_effect_m"],
        "rollout_dynamics_executed": False,
        "repository_fixture_only": True,
        "visual_processing_performed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "safety_approval_received": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-652-multistep-geometry-jacobian-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

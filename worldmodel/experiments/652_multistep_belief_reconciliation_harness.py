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

from src.multistep_belief_reconciliation import (
    MultistepBeliefReconciliationError,
    compile_multistep_belief_reconciliation,
)
from src.nonlocal_tetrahedral_chain_contract import canonical

SEAL = ROOT / "data/round-651-packaging-regression-seal-evidence.json"
GATE1 = ROOT / "data/round-652-multistep-physical-belief-rollout-contract-evidence.json"
ROLLOUT = ROOT / "examples/round652_multistep_physical_belief_rollout/rollout-contract.json"
BELIEF = ROOT / "examples/round652_multistep_physical_belief_rollout/belief-reconciliation-input.json"


def compile_belief(path: Path = BELIEF, gate1: Path = GATE1):
    return compile_multistep_belief_reconciliation(SEAL, gate1, ROLLOUT, path)


def main() -> int:
    result = compile_belief()
    records = result["belief_records"]
    by_index = {record["node_index"]: record for record in records}
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check("gate1_identity_and_receipt_replayed", result["gate_1_evidence_identity"] == "1b9a083f1be5c3059dd6620d133b85530f2f199cfa54de02e06341c7e8961b32" and result["multistep_rollout_contract_receipt_id"] == "25491dd9d76dc3f6e20d56f004d57b6351b501d93cf0a97f7b0053a718ae7af8")
    check("sealed_round651_root_lineage_bound", result["root_state_lineage"]["round_651_gate_8_evidence_identity"] == "2e568fb0aa382e845f12c0325cae754d9f8e624ef7021283addc1d2ce028c982" and result["root_state_lineage"]["round_651_feedback_receipt_id"] == "99be9cbab7795d6ff059da6d8ea002cfd8ca1fe31eef14dcf3ff5f0a02b91bec")
    check("forty_complete_belief_states", result["complete_belief_state_count"] == 40 and result["all_states_complete"] and len(records) == 40)
    check("state_shape_complete_at_every_node", all(len(r["complete_belief_state"]["deformable_position_m"]) == len(r["complete_belief_state"]["deformable_velocity_m_s"]) == 7 and len(r["complete_belief_state"]["rigid_orientation_quaternion_wxyz"]) == 4 for r in records))
    check("root_state_is_verified_observation", by_index[0]["belief_source"] == "verified_round651_root_observation" and by_index[0]["complete_belief_state"]["state_sequence"] == 43)
    check("constant_velocity_prior_is_explicit_and_nonphysical", result["prediction_policy"] == "constant_velocity_prior_without_action_or_contact_claim" and all(not r["action_effect_applied"] and not r["contact_effect_applied"] for r in records))
    check("parent_action_ancestry_preserved", result["all_parent_action_ancestry_preserved"] and all(len(r["action_path"]) == r["depth"] for r in records))
    check("monotone_sequence_and_timestamp", all(r["complete_belief_state"]["state_sequence"] == 43 + r["depth"] and abs(r["complete_belief_state"]["timestamp_s"] - (12.502 + 0.001 * r["depth"])) < 1e-12 for r in records))
    check("single_depth2_fresh_observation_applied", result["fresh_observation_reconciliation_count"] == 1 and by_index[7]["fresh_observation_applied"] and by_index[7]["depth"] == 2)
    check("fresh_rigid_channels_and_carried_unobserved_channels", by_index[7]["belief_source"] == "fresh_rigid_observation_plus_predicted_unobserved_channels" and by_index[7]["channel_provenance"]["rigid_center_m"] == "fresh_observation" and by_index[7]["channel_provenance"]["deformable_position_m"] == "predicted_or_verified_complete_belief")
    check("nonzero_bounded_reconciliation_residuals", 0 < result["maximum_position_residual_norm_m"] <= 1e-5 and 0 < result["maximum_velocity_residual_norm_m_s"] <= 0.01)
    intervals = by_index[7]["observation_intervals"]
    check("dimensioned_fresh_observation_intervals", intervals is not None and len(intervals["rigid_center_interval_m"]) == len(intervals["rigid_linear_velocity_interval_m_s"]) == 3 and all(a < b for a, b in intervals["rigid_center_interval_m"] + intervals["rigid_linear_velocity_interval_m_s"]))
    corrected_children = [r for r in records if r["parent_node_index"] == 7]
    check("fresh_correction_propagates_to_descendants", len(corrected_children) == 3 and all(r["complete_belief_state"]["rigid_linear_velocity_m_s"] == [20.002, 19.998, -40.0] for r in corrected_children))
    check("unique_content_receipts_for_all_nodes", len({r["belief_state_receipt_id"] for r in records}) == 40)
    check("deterministic_reconciliation_receipt", compile_belief()["multistep_belief_reconciliation_receipt_id"] == result["multistep_belief_reconciliation_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm652-g2-") as temporary:
        td = Path(temporary)
        output = td / "nested/beliefs.json"
        run = subprocess.run(
            [sys.executable, str(ROOT / "build_multistep_belief_reconciliation.py"), "--seal", str(SEAL), "--gate1", str(GATE1), "--rollout-contract", str(ROLLOUT), "--belief-input", str(BELIEF), "--output", str(output)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        source = json.loads(BELIEF.read_text(encoding="utf-8"))
        attacks = []
        mutations = (
            lambda x: x["root_state"].__setitem__("timestamp_s", 12.52),
            lambda x: x["root_state_lineage"].__setitem__("selected_branch_id", "forward"),
            lambda x: x["fresh_observations"][0].__setitem__("state_sequence", 44),
            lambda x: x["fresh_observations"][0].__setitem__("evaluation_timestamp_s", 12.51),
            lambda x: x["fresh_observations"][0].__setitem__("rigid_center_m", [1.0, 1.0, 1.0]),
            lambda x: x["fresh_observations"][0].__setitem__("center_half_width_m", [-1.0, 0.0, 0.0]),
            lambda x: x["modalities"].__setitem__("image_input", True),
            lambda x: x["authority"].__setitem__("physical_execution_authorized", True),
        )
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(source)
            mutate(changed)
            path = td / f"attack-{index}.json"
            path.write_bytes(canonical(changed))
            try:
                compile_belief(path)
                attacks.append(False)
            except (MultistepBeliefReconciliationError, ValueError, OSError):
                attacks.append(True)
        damaged = json.loads(GATE1.read_text(encoding="utf-8"))
        damaged["evidence_identity"] = "0" * 64
        damaged_path = td / "damaged-gate1.json"
        damaged_path.write_bytes(canonical(damaged))
        try:
            compile_belief(BELIEF, damaged_path)
            attacks.append(False)
        except (MultistepBeliefReconciliationError, ValueError, OSError):
            attacks.append(True)
        installed = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check("cli_and_root_lineage_freshness_residual_uncertainty_modality_authority_gate1_controls", run.returncode == 0 and installed.get("multistep_belief_reconciliation_receipt_id") == result["multistep_belief_reconciliation_receipt_id"] and all(attacks) and not any(result[key] for key in ("physics_relinearization_executed", "rollout_dynamics_executed", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round652.multistep-belief-reconciliation-evidence.v1",
        "round": 652,
        "gate": 2,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "gate_1_evidence_identity": result["gate_1_evidence_identity"],
        "multistep_rollout_contract_receipt_id": result["multistep_rollout_contract_receipt_id"],
        "multistep_belief_reconciliation_receipt_id": result["multistep_belief_reconciliation_receipt_id"],
        "complete_belief_state_count": result["complete_belief_state_count"],
        "fresh_observation_reconciliation_count": result["fresh_observation_reconciliation_count"],
        "maximum_position_residual_norm_m": result["maximum_position_residual_norm_m"],
        "maximum_velocity_residual_norm_m_s": result["maximum_velocity_residual_norm_m_s"],
        "physics_relinearization_executed": False,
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
    (ROOT / "data/round-652-multistep-belief-reconciliation-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

from src.multistep_physical_belief_rollout_contract import (
    MultistepPhysicalBeliefRolloutContractError,
    compile_multistep_physical_belief_rollout_contract,
)
from src.nonlocal_tetrahedral_chain_contract import canonical

SEAL = ROOT / "data/round-651-packaging-regression-seal-evidence.json"
CONTRACT = ROOT / "examples/round652_multistep_physical_belief_rollout/rollout-contract.json"


def compile_contract(path: Path = CONTRACT, seal: Path = SEAL):
    return compile_multistep_physical_belief_rollout_contract(seal, path)


def main() -> int:
    result = compile_contract()
    nodes = result["nodes"]
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    check(
        "round651_seal_identity_and_authority_bound",
        result["round_651_seal_evidence_identity"]
        == "f841c8fff987ba6d4dee7504b922e289babd351839941de4c2d3a04888225d43"
        and result["physical_execution_authorized"] is False,
    )
    check("dimensioned_si_units_complete", result["units"] == {"time": "s", "position": "m", "linear_velocity": "m/s", "angular_velocity": "rad/s", "force": "N", "impulse": "N*s"})
    check("positive_three_step_horizon", result["maximum_depth"] == 3 and result["horizon"]["step_duration_s"] == 0.001)
    check("ordered_three_action_branch_set", result["action_order"] == ["reverse", "hold", "forward"])
    check("complete_bounded_tree_node_count", result["node_count"] == 40 and [sum(n["depth"] == d for n in nodes) for d in range(4)] == [1, 3, 9, 27])
    check("twenty_seven_unique_leaf_policies", result["leaf_policy_count"] == 27 and len({tuple(n["action_path"]) for n in nodes if n["depth"] == 3}) == 27)
    check("parent_action_ancestry_complete", nodes[0]["parent_node_index"] is None and all(n["parent_node_index"] is not None and len(n["action_path"]) == n["depth"] for n in nodes[1:]))
    check("monotone_state_sequence_and_time", all(n["state_sequence"] == 43 + n["depth"] and abs(n["timestamp_s"] - (12.502 + 0.001 * n["depth"])) < 1e-12 for n in nodes))
    check("root_observation_boundary_explicit", nodes[0]["root_observation_bound"] and not nodes[0]["predicted_state_input"] and all(n["predicted_state_input"] for n in nodes[1:]))
    check("optional_fresh_observation_reconciliation_at_every_nonroot", all(n["optional_fresh_observation_reconciliation"] for n in nodes[1:]))
    check("seven_physics_operations_at_every_nonroot", result["physics_relinearization_required_at_every_nonroot_node"] and all(len(n["required_physics_operations"]) == 7 for n in nodes[1:]))
    check("bounded_declared_uncertainty_and_infeasibility_only_pruning", result["uncertainty_policy"]["maximum_corners_per_node"] == 32 and result["uncertainty_policy"]["pruning"] == "only_proven_physically_infeasible_branches")
    check("abstention_preserved_without_learned_calibration_claim", result["uncertainty_policy"]["preserve_abstention"] and not result["uncertainty_policy"]["learned_calibration_claimed"])
    check("complete_policy_output_obligations", len(result["required_outputs"]) == 6 and "robust_policy_and_first_action_or_abstention" in result["required_outputs"])
    check("deterministic_content_receipt", compile_contract()["multistep_rollout_contract_receipt_id"] == result["multistep_rollout_contract_receipt_id"])

    with tempfile.TemporaryDirectory(prefix="wm652-g1-") as temporary:
        td = Path(temporary)
        output = td / "nested/plan.json"
        run = subprocess.run(
            [sys.executable, str(ROOT / "build_multistep_physical_belief_rollout_contract.py"), "--seal", str(SEAL), "--contract", str(CONTRACT), "--output", str(output)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        source = json.loads(CONTRACT.read_text(encoding="utf-8"))
        attacks = []
        mutations = (
            lambda x: x["horizon"].__setitem__("maximum_depth", 2),
            lambda x: x["horizon"].__setitem__("maximum_nodes", 39),
            lambda x: x["actions"].reverse(),
            lambda x: x["per_depth_operations"].remove("contact_geometry_regeneration"),
            lambda x: x["uncertainty_policy"].__setitem__("learned_calibration_claimed", True),
            lambda x: x["modalities"].__setitem__("video_input", True),
            lambda x: x["authority"].__setitem__("physical_execution_authorized", True),
        )
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(source)
            mutate(changed)
            path = td / f"attack-{index}.json"
            path.write_bytes(canonical(changed))
            try:
                compile_contract(path)
                attacks.append(False)
            except (MultistepPhysicalBeliefRolloutContractError, ValueError, OSError):
                attacks.append(True)
        damaged_seal = json.loads(SEAL.read_text(encoding="utf-8"))
        damaged_seal["evidence_identity"] = "0" * 64
        damaged_path = td / "damaged-seal.json"
        damaged_path.write_bytes(canonical(damaged_seal))
        try:
            compile_contract(CONTRACT, damaged_path)
            attacks.append(False)
        except (MultistepPhysicalBeliefRolloutContractError, ValueError, OSError):
            attacks.append(True)
        installed = json.loads(output.read_text(encoding="utf-8")) if output.is_file() else {}
        check(
            "cli_and_horizon_action_operation_uncertainty_modality_authority_lineage_controls",
            run.returncode == 0
            and installed.get("multistep_rollout_contract_receipt_id") == result["multistep_rollout_contract_receipt_id"]
            and all(attacks)
            and not any(result[key] for key in ("rollout_dynamics_executed", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")),
        )

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round652.multistep-physical-belief-rollout-contract-evidence.v1",
        "round": 652,
        "gate": 1,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "round_651_seal_evidence_identity": result["round_651_seal_evidence_identity"],
        "multistep_rollout_contract_receipt_id": result["multistep_rollout_contract_receipt_id"],
        "maximum_depth": result["maximum_depth"],
        "node_count": result["node_count"],
        "leaf_policy_count": result["leaf_policy_count"],
        "physics_relinearization_required_at_every_nonroot_node": result["physics_relinearization_required_at_every_nonroot_node"],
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
    (ROOT / "data/round-652-multistep-physical-belief-rollout-contract-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

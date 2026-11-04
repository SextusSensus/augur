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

from src.trajectory_evidence_ingestion import TrajectoryEvidenceIngestionError, ingest_trajectory_evidence
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-658-physical-law-identification-contract-evidence.json"
POLICY = ROOT / "specs/round658_gate2_trajectory_evidence_ingestion_policy.json"
DATASET = ROOT / "examples/round658_physical_law_identification/structured-trajectory-evidence.json"


def build(dataset: Path = DATASET, policy: Path = POLICY, gate1: Path = GATE1) -> dict:
    return ingest_trajectory_evidence(gate1, policy, dataset)


def main() -> int:
    inputs = (GATE1, POLICY, DATASET)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check("gate1_identification_contract_is_self_verified", result["gate_1_evidence_identity"] == "6440e04d214ce3f28c0c1bc9dc58a898c55e55db45831b0b0e01267707ac7d6f")
    check("three_trajectories_and_nine_transitions_are_canonicalized", result["trajectory_count"] == 3 and result["transition_count"] == 9 and len(result["trajectory_receipts"]) == 3)
    check("two_calibration_and_one_disjoint_validation_trajectory_are_bound", result["calibration_trajectory_ids"] == ["calibration-alternating-force", "calibration-rest-release"] and result["validation_trajectory_ids"] == ["validation-positive-pulse"] and not (set(result["calibration_trajectory_ids"]) & set(result["validation_trajectory_ids"])))
    check("position_velocity_and_force_dimensions_are_exactly_validated", result["quantity_count"] == 3 and result["unit_frame_validation_executed"])
    check("world_state_and_actuator_action_frames_are_explicit", result["frame_count"] == 2 and result["unit_frame_validation_executed"])
    check("sequence_time_and_adjacent_state_continuity_are_validated", result["temporal_continuity_validation_executed"])
    check("every_trajectory_has_content_bound_provenance", result["source_kind_count"] == 1 and len(set(result["trajectory_receipts"].values())) == 3)
    check("dataset_and_each_trajectory_are_content_addressed", len(result["dataset_content_sha256"]) == 64 and all(len(value) == 64 for value in result["trajectory_receipts"].values()))
    with tempfile.TemporaryDirectory(prefix="wm658-g2-") as temporary:
        directory = Path(temporary)
        base = json.loads(DATASET.read_text())
        permuted = copy.deepcopy(base)
        permuted["trajectories"].reverse()
        for trajectory in permuted["trajectories"]:
            trajectory["transitions"].reverse()
        path = directory / "permuted.json"
        path.write_bytes(canonical(permuted))
        alternate = build(dataset=path)
        check("trajectory_and_transition_storage_order_preserve_receipt", alternate["trajectory_evidence_receipt_id"] == result["trajectory_evidence_receipt_id"] and alternate["dataset_content_sha256"] == result["dataset_content_sha256"])
        output = directory / "nested/result.json"
        run = subprocess.run([sys.executable, str(ROOT / "build_trajectory_evidence_ingestion.py"), "--gate1-evidence", str(GATE1), "--policy", str(POLICY), "--dataset", str(DATASET), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("trajectory_evidence_receipt_id") == result["trajectory_evidence_receipt_id"] == build()["trajectory_evidence_receipt_id"] and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})

        def refused(mutator) -> bool:
            attacked = copy.deepcopy(base)
            mutator(attacked)
            candidate = directory / f"attack-{len(list(directory.glob('attack-*.json')))}.json"
            candidate.write_bytes(canonical(attacked))
            try:
                build(dataset=candidate)
                return False
            except (TrajectoryEvidenceIngestionError, ValueError, OSError):
                return True

        check("missing_reversed_nonfinite_and_null_intervals_fail_closed", all((
            refused(lambda value: value["trajectories"][0]["transitions"][0].pop("action_interval")),
            refused(lambda value: value["trajectories"][0]["transitions"][0].__setitem__("action_interval", [2.0, 1.0])),
            refused(lambda value: value["trajectories"][0]["transitions"][0].__setitem__("action_interval", [0.0, 1e309])),
            refused(lambda value: value["trajectories"][0]["transitions"][0]["state_after"].__setitem__("velocity", None)),
        )))
        check("sequence_gaps_and_nonmonotonic_timestamps_fail_closed", all((
            refused(lambda value: value["trajectories"][0]["transitions"][1].__setitem__("sequence_index", 7)),
            refused(lambda value: value["trajectories"][0]["transitions"][1].__setitem__("timestamp_interval", [0.0, 0.0])),
        )))
        check("adjacent_state_discontinuity_fails_closed", refused(lambda value: value["trajectories"][0]["transitions"][1]["state_before"].__setitem__("position", [8.0, 9.0])))
        check("dimension_and_frame_substitution_fail_closed", all((
            refused(lambda value: value["trajectories"][0]["transitions"][0]["quantity_dimensions"].__setitem__("force", [1, 0, -2, 0, 0, 0, 0])),
            refused(lambda value: value["trajectories"][0]["transitions"][0]["coordinate_frames"].__setitem__("force", "world")),
        )))
        check("split_leakage_insufficient_roles_and_invalid_provenance_fail_closed", all((
            refused(lambda value: value["trajectories"][1].__setitem__("trajectory_id", value["trajectories"][0]["trajectory_id"])),
            refused(lambda value: value["trajectories"][0].__setitem__("split_role", "calibration")),
            refused(lambda value: value["trajectories"][0]["provenance"].__setitem__("source_kind", "unknown")),
        )))
        bad_gate1 = json.loads(GATE1.read_text())
        bad_gate1["evidence_identity"] = "0" * 64
        path = directory / "bad-gate1.json"
        path.write_bytes(canonical(bad_gate1))
        bad_policy = json.loads(POLICY.read_text())
        bad_policy["continuity"]["adjacent_state_intervals_match"] = False
        policy_path = directory / "bad-policy.json"
        policy_path.write_bytes(canonical(bad_policy))
        lineage_refused = policy_refused = False
        try:
            build(gate1=path)
        except (TrajectoryEvidenceIngestionError, ValueError, OSError):
            lineage_refused = True
        try:
            build(policy=policy_path)
        except (TrajectoryEvidenceIngestionError, ValueError, OSError):
            policy_refused = True
        check("lineage_policy_and_truth_boundaries_fail_closed", lineage_refused and policy_refused and result["trajectory_ingestion_executed"] and not any(result[name] for name in ("parameter_identification_executed", "calibrated_law_emitted", "visual_processing_performed", "training_executed", "hardware_dispatch_performed", "safety_approval_received", "deployment_approved", "physical_execution_authorized")))
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema": "worldmodel.round658.trajectory-evidence-ingestion-evidence.v1", "round": 658, "gate": 2, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate_1_evidence_identity": result["gate_1_evidence_identity"], "trajectory_evidence_receipt_id": result["trajectory_evidence_receipt_id"], "dataset_content_sha256": result["dataset_content_sha256"], "trajectory_count": result["trajectory_count"], "transition_count": result["transition_count"], "calibration_trajectory_count": len(result["calibration_trajectory_ids"]), "validation_trajectory_count": len(result["validation_trajectory_ids"]), "trajectory_ingestion_executed": True, "unit_frame_validation_executed": True, "temporal_continuity_validation_executed": True, "parameter_identification_executed": False, "calibrated_law_emitted": False, "repository_fixture_only": True, "visual_processing_performed": False, "training_executed": False, "hardware_dispatch_performed": False, "safety_approval_received": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-658-trajectory-evidence-ingestion-certificate.json").write_bytes(canonical(result))
    (ROOT / "data/round-658-trajectory-evidence-ingestion-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

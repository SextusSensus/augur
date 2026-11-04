from __future__ import annotations
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from src.external_xarm_episode_role_commitment import ExternalXarmEpisodeRoleCommitmentError, commit_external_xarm_episode_roles
from src.variable_scene_reasoning_contract import canonical
GATE2 = ROOT / "data/round-663-xarm-semantic-trajectory-audit-evidence.json"; GATE1 = ROOT / "data/round-663-external-xarm-source-evidence.json"; GATE2_POLICY = ROOT / "specs/round663_gate2_xarm_semantic_trajectory_audit_policy.json"; POLICY = ROOT / "specs/round663_gate3_xarm_episode_role_commitment_policy.json"; CACHE = ROOT / "data/external-cache/lerobot-utokyo-xarm-pick-and-place-da56c23"
def build(gate2=GATE2, policy=POLICY): return commit_external_xarm_episode_roles(gate2, GATE1, GATE2_POLICY, policy, CACHE)
def refused(function):
    try: function(); return False
    except (ExternalXarmEpisodeRoleCommitmentError, ValueError, OSError, KeyError): return True
def main() -> int:
    inputs = [GATE2, GATE1, GATE2_POLICY, POLICY, *(path for path in CACHE.rglob("*") if path.is_file())]; before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}; result = build(); roles = result["roles"]; checks = []
    def check(name, value): checks.append({"name": name, "passed": bool(value)})
    check("gate2_semantic_qualification_is_exact_and_replayed", result["gate2_evidence_identity"] == "bcbd2ee5e10d5f38ec909acd33e024c998ce34f80ab9dab7a598c5175648a17f" and result["xarm_semantic_trajectory_audit_receipt_id"] == "6cefd9710055d0ba2a1cb869dec6bdbc91b01efd16be96f6778eac6b7b053e62")
    check("assignment_is_episode_hash_ranked_under_frozen_salt", result["assignment"]["unit"] == "episode_index" and result["assignment"]["ranking"] == "ascending_sha256_then_integer_episode_index" and result["assignment"]["salt"] == "worldmodel-round663-xarm-episode-role-v1:")
    check("target_train_role_has_frozen_cardinality", tuple(roles["target_train"][key] for key in ("episode_count", "frame_count", "transition_count")) == (60, 4395, 4215))
    check("calibration_role_has_frozen_cardinality", tuple(roles["calibration"][key] for key in ("episode_count", "frame_count", "transition_count")) == (14, 1000, 958))
    check("heldout_role_has_frozen_cardinality", tuple(roles["heldout_episode_test"][key] for key in ("episode_count", "frame_count", "transition_count")) == (18, 1330, 1276))
    check("stress_role_has_frozen_cardinality", tuple(roles["stress"][key] for key in ("episode_count", "frame_count", "transition_count")) == (10, 765, 735))
    check("all_episodes_frames_and_horizon_three_transitions_are_covered", result["episode_count"] == 102 and result["frame_count"] == 7490 and result["transition_count"] == 7184 and result["complete_coverage"])
    episode_sets = [set(role["episode_indices"]) for role in roles.values()]
    check("episode_groups_are_pairwise_disjoint", result["episode_groups_pairwise_disjoint"] and all(not left & right for index, left in enumerate(episode_sets) for right in episode_sets[index + 1:]))
    check("three_step_response_horizon_and_terminal_exclusion_are_exact", result["response_horizon"]["steps"] == 3 and result["response_horizon"]["seconds"] == 0.3 and result["terminal_crossing_excluded"])
    check("only_six_measured_pose_coordinates_enter_values", result["state_availability_mask"] == [True, True, True, True, True, True, False, False] and result["unavailable_padding_excluded_from_values"])
    commitments = [(role["input_commitment_sha256"], role["target_commitment_sha256"]) for role in roles.values()]
    check("role_inputs_and_targets_have_separate_unique_commitments", result["inputs_and_targets_committed_separately"] and all(len(left) == len(right) == 64 and left != right for left, right in commitments) and len({value for pair in commitments for value in pair}) == 8)
    check("no_role_tensor_or_target_artifact_is_materialized", all(not role["input_artifact_materialized"] and not role["target_artifact_materialized"] for role in roles.values()) and not result["prediction_targets_materialized"])
    unsigned = dict(result); receipt = unsigned.pop("xarm_episode_role_commitment_receipt_id")
    check("complete_role_commitment_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm663-g3-") as temporary:
        directory = Path(temporary); output = directory / "result.json"
        run = subprocess.run([sys.executable, str(ROOT / "commit_external_xarm_episode_roles.py"), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60); cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli == result == build() and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_policy = json.loads(POLICY.read_text()); bad_policy["assignment"]["ordered_role_episode_counts"]["heldout_episode_test"] = 17; bad_policy_path = directory / "bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        bad_gate2 = json.loads(GATE2.read_text()); bad_gate2["semantic_training_eligible"] = False; bad_gate2_path = directory / "bad-gate2.json"; bad_gate2_path.write_bytes(canonical(bad_gate2))
        check("role_reallocation_and_stale_semantic_evidence_fail_closed", refused(lambda: build(policy=bad_policy_path)) and refused(lambda: build(gate2=bad_gate2_path)))
    check("commitment_performs_no_visual_inference_training_test_opening_or_authority", result["split_materialized"] and result["test_open_count"] == 0 and not result["test_targets_opened"] and not result["visual_processing_performed"] and not result["inference_executed"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema": "worldmodel.round663.external-xarm-episode-role-commitment-evidence.v1", "round": 663, "gate": 3, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "gate2_evidence_identity": result["gate2_evidence_identity"], "xarm_episode_role_commitment_receipt_id": receipt, "response_horizon_steps": 3, "role_cardinalities": {name: {key: value for key, value in role.items() if key in ("episode_count", "frame_count", "transition_count")} for name, role in roles.items()}, "input_commitments": {name: role["input_commitment_sha256"] for name, role in roles.items()}, "target_commitments": {name: role["target_commitment_sha256"] for name, role in roles.items()}, "episode_groups_pairwise_disjoint": True, "complete_coverage": True, "split_materialized": True, "prediction_targets_materialized": False, "test_targets_opened": False, "test_open_count": 0, "visual_processing_performed": False, "inference_executed": False, "training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest(); (ROOT / "data/round-663-xarm-episode-role-commitment.json").write_bytes(canonical(result)); (ROOT / "data/round-663-xarm-episode-role-commitment-evidence.json").write_bytes(canonical(evidence)); assert len(checks) == passed == 16, json.dumps(evidence, indent=2); print(json.dumps(evidence, indent=2)); return 0
if __name__ == "__main__": raise SystemExit(main())

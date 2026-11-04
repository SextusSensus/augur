from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_aloha_trajectory_audit import ExternalAlohaTrajectoryAuditError, audit_external_aloha_trajectories
from src.variable_scene_reasoning_contract import canonical

GATE1 = ROOT / "data/round-659-external-aloha-source-evidence.json"
POLICY = ROOT / "specs/round659_gate2_aloha_trajectory_audit_policy.json"
CACHE = ROOT / "data/external-cache/lerobot-aloha-transfer-cube-scripted-c5467ba"


def build(gate1=GATE1, policy=POLICY, cache=CACHE):
    return audit_external_aloha_trajectories(gate1, policy, cache)


def refused(fn) -> bool:
    try:
        fn(); return False
    except (ExternalAlohaTrajectoryAuditError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    data_file = CACHE / "data/chunk-000/file-000.parquet"
    episode_file = CACHE / "meta/episodes/chunk-000/file-000.parquet"
    inputs = (GATE1, POLICY, data_file, episode_file)
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build(); checks = []

    def check(name, passed): checks.append({"name":name,"passed":bool(passed)})

    check("gate1_external_source_evidence_is_exact", result["gate1_evidence_identity"] == "a066cd7cba486a7cdb5d65d010aee310feb7c06938be5ec8c29a7f649dfddcd0" and result["external_aloha_source_receipt_id"] == "0027652a35ef4f0ea6493d27a1def3152ab34a20c67cdc45d81b7defe07e5b8e")
    check("publisher_data_and_episode_metadata_bytes_are_reverified", result["data_content_sha256"] == "4c74dc47dd06f33105116031d9024abaa1080847dbff99629be01a2d6367e441" and result["episode_metadata_content_sha256"] == "96acb6fdda23b08b1ee91ab2d54a6f0916ff53756830ab4e4dea908d2962ff74")
    check("exact_nonvisual_tabular_schema_is_preserved", result["tabular_columns"] == ["observation.state","action","episode_index","frame_index","timestamp","next.done","index","task_index"] and not result["visual_tabular_columns_present"])
    check("all_fifty_episodes_and_twenty_thousand_frames_are_present", result["episode_count"] == 50 and result["frame_count"] == 20000 and result["frames_per_episode"] == 400)
    check("exactly_19950_within_episode_transitions_are_available", result["transition_count"] == 19950)
    check("all_state_and_action_vectors_are_finite_and_fourteen_dimensional", result["all_values_finite"] and result["state_dimension"] == result["action_dimension"] == 14)
    check("fifty_hertz_timestamp_grid_is_verified", result["fps"] == 50 and result["time_step_seconds"] == 0.02 and result["maximum_timestamp_error_seconds"] < 0.000001)
    check("one_terminal_is_present_at_each_episode_end", result["terminal_count"] == 50)
    check("episode_metadata_ranges_and_single_task_match_rows", result["episode_metadata_ranges_match"] and result["task_count"] == 1)
    check("all_reported_coordinate_extrema_are_finite_and_ordered", all(lo <= hi for lo,hi in zip(result["state_coordinate_minima"],result["state_coordinate_maxima"])) and all(lo <= hi for lo,hi in zip(result["action_coordinate_minima"],result["action_coordinate_maxima"])))
    unsigned = dict(result); receipt = unsigned.pop("aloha_trajectory_audit_receipt_id")
    check("complete_trajectory_audit_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm659-g2-") as temporary:
        directory = Path(temporary); output = directory / "result.json"
        run = subprocess.run([sys.executable,str(ROOT/"audit_external_aloha_trajectories.py"),"--gate1-evidence",str(GATE1),"--policy",str(POLICY),"--cache-root",str(CACHE),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=60)
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and cli.get("aloha_trajectory_audit_receipt_id") == receipt == build()["aloha_trajectory_audit_receipt_id"] and before == {path:hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        bad_gate1 = json.loads(GATE1.read_text()); bad_gate1["frame_count"] = 19999
        bad_gate1_path = directory/"bad-gate1.json"; bad_gate1_path.write_bytes(canonical(bad_gate1))
        bad_policy = json.loads(POLICY.read_text()); bad_policy["expected"]["frames"] = 19999
        bad_policy_path = directory/"bad-policy.json"; bad_policy_path.write_bytes(canonical(bad_policy))
        check("stale_gate1_and_frozen_policy_mutations_fail_closed", refused(lambda:build(gate1=bad_gate1_path)) and refused(lambda:build(policy=bad_policy_path)))
        bad_cache = directory/"cache"; shutil.copytree(CACHE,bad_cache)
        path = bad_cache/"data/chunk-000/file-000.parquet"; path.write_bytes(path.read_bytes()[:-1]+b"0")
        data_refused = refused(lambda:build(cache=bad_cache))
        shutil.rmtree(bad_cache); shutil.copytree(CACHE,bad_cache)
        path = bad_cache/"meta/episodes/chunk-000/file-000.parquet"; path.write_bytes(path.read_bytes()[:-1]+b"0")
        metadata_refused = refused(lambda:build(cache=bad_cache))
        check("post_gate1_data_and_episode_metadata_substitution_fail_closed", data_refused and metadata_refused)
        missing_cache = directory/"missing-cache"; shutil.copytree(CACHE,missing_cache); (missing_cache/"data/chunk-000/file-000.parquet").unlink()
        check("missing_publisher_data_fails_closed", refused(lambda:build(cache=missing_cache)))
    check("audit_preserves_native_coordinate_and_no_authority_boundary", result["native_coordinates_only"] and not result["object_state_available"] and not result["contact_state_available"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["physical_execution_authorized"])
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema":"worldmodel.round659.external-aloha-trajectory-audit-evidence.v1","round":659,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate1_evidence_identity":result["gate1_evidence_identity"],"aloha_trajectory_audit_receipt_id":receipt,"episode_count":50,"frame_count":20000,"transition_count":19950,"frames_per_episode":400,"fps":50,"state_dimension":14,"action_dimension":14,"terminal_count":50,"maximum_timestamp_error_seconds":result["maximum_timestamp_error_seconds"],"native_coordinates_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT/"data/round-659-external-aloha-trajectory-audit-certificate.json").write_bytes(canonical(result))
    (ROOT/"data/round-659-external-aloha-trajectory-audit-evidence.json").write_bytes(canonical(evidence))
    assert len(checks)==16,len(checks); assert passed==16,json.dumps(evidence,indent=2)
    print(json.dumps(evidence,indent=2)); return 0


if __name__=="__main__": raise SystemExit(main())

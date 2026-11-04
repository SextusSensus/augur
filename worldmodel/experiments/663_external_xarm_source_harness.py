from __future__ import annotations
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.external_xarm_source import ExternalXarmSourceError, verify_external_xarm_source
from src.variable_scene_reasoning_contract import canonical

PREDECESSOR = ROOT / "data/round-662-ur5-semantic-trajectory-audit-evidence.json"
CONTRACT = ROOT / "specs/round663_gate1_external_xarm_source_contract.json"
CACHE = ROOT / "data/external-cache/lerobot-utokyo-xarm-pick-and-place-da56c23"
CONTRACT_SHA = "a6e6e8364047cf620f98ec7d6de3d3d7ce66e85f656638a49a812931c78ea761"
PREDECESSOR_ID = "cde709ae006b397efeb94f6f1ec92ea18938ace68c715e66da3014c7f08479e5"

def build(predecessor=PREDECESSOR, contract=CONTRACT, cache=CACHE):
    return verify_external_xarm_source(predecessor, contract, cache)

def refused(function):
    try:
        function()
        return False
    except (ExternalXarmSourceError, ValueError, OSError, KeyError):
        return True

def main() -> int:
    inputs = (PREDECESSOR, CONTRACT) + tuple(sorted(path for path in CACHE.rglob("*") if path.is_file()))
    before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks = []
    def check(name, value): checks.append({"name": name, "passed": bool(value)})
    check("round662_semantic_rejection_is_exact_and_self_verified", result["predecessor_evidence_identity"] == PREDECESSOR_ID)
    check("frozen_source_contract_bytes_are_exact", hashlib.sha256(CONTRACT.read_bytes()).hexdigest() == CONTRACT_SHA)
    check("public_ungated_revision_and_apache_license_are_exact", result["dataset_id"] == "lerobot/utokyo_xarm_pick_and_place" and result["dataset_revision"] == "da56c23e1b6d32c101c300b85dc54288b53ea63c" and result["dataset_license"] == "apache-2.0" and result["dataset_public"] and not result["dataset_gated"])
    check("six_required_artifact_hashes_and_sizes_match", len(result["artifact_certificates"]) == 6 and all(hashlib.sha256((CACHE / row["path"]).read_bytes()).hexdigest() == row["sha256"] and (CACHE / row["path"]).stat().st_size == row["bytes"] for row in result["artifact_certificates"]))
    check("one_structured_shard_and_total_bytes_are_exact", result["data_shard_count"] == 1 and result["publisher_bytes_verified"] == 691446)
    check("publisher_episode_frame_task_rate_and_dimensions_are_exact", result["publisher_episode_count"] == 102 and result["publisher_frame_count"] == 7490 and result["publisher_task_count"] == 1 and result["fps"] == 10 and result["state_dimension"] == 8 and result["action_dimension"] == 7)
    check("tfds_oxe_and_lerobot_provenance_is_bound", "tensorflow.org/datasets" in result["primary_provenance"]["tfds_catalog"] and "open_x_embodiment" in result["primary_provenance"]["oxe_repository"] and "huggingface.co/datasets" in result["primary_provenance"]["lerobot_dataset"])
    check("real_xarm_provenance_and_unknown_publisher_field_are_retained", result["physical_platform_provenance"] == "UFACTORY xArm robot manipulator" and result["collection_domain"] == "offline real-robot pick-and-place" and result["publisher_robot_type_field"] == "unknown")
    check("semantic_qualification_remains_required", result["semantic_qualification_required"] and not result["semantic_qualification_completed"] and not result["semantic_training_eligible"])
    check("no_visual_artifact_was_downloaded_or_processed", result["publisher_video_stream_count"] == 3 and result["video_files_downloaded"] == 0 and not result["visual_processing_performed"] and not any(path.suffix.lower() in {".mp4", ".avi", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png"} for path in CACHE.rglob("*") if path.is_file()))
    unsigned = dict(result); receipt = unsigned.pop("external_xarm_source_receipt_id")
    check("complete_source_receipt_is_content_addressed", receipt == hashlib.sha256(canonical(unsigned)).hexdigest())
    with tempfile.TemporaryDirectory(prefix="wm663-g1-") as temporary:
        root = Path(temporary); output = root / "output.json"
        run = subprocess.run([sys.executable, str(ROOT / "verify_external_xarm_source.py"), "--output", str(output)], cwd=ROOT, capture_output=True, text=True, timeout=60)
        check("zero_code_cli_is_deterministic_and_inputs_are_immutable", run.returncode == 0 and json.loads(output.read_text()) == result == build() and before == {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs})
        missing = root / "missing"; shutil.copytree(CACHE, missing); (missing / "meta/stats.json").unlink()
        check("missing_required_file_fails_closed", refused(lambda: build(cache=missing)))
        mutated = root / "mutated"; shutil.copytree(CACHE, mutated); path = mutated / "meta/info.json"; value = bytearray(path.read_bytes()); value[-2] ^= 1; path.write_bytes(value)
        check("publisher_byte_substitution_fails_closed", refused(lambda: build(cache=mutated)))
        visual = root / "visual"; shutil.copytree(CACHE, visual); (visual / "videos").mkdir(); (visual / "videos/frame.mp4").write_bytes(b"forbidden")
        check("extra_visual_artifact_fails_closed", refused(lambda: build(cache=visual)))
    check("source_gate_performs_no_split_inference_training_or_authority", not result["split_materialized"] and not result["test_targets_opened"] and not result["inference_executed"] and not result["training_executed"] and not result["hardware_dispatch_performed"] and not result["deployment_approved"] and not result["physical_execution_authorized"])
    passed = sum(row["passed"] for row in checks)
    evidence = {"schema": "worldmodel.round663.external-xarm-source-evidence.v1", "round": 663, "gate": 1, "status": "pass" if passed == 16 else "fail", "checks": checks, "checks_passed": passed, "checks_total": 16, "predecessor_evidence_identity": result["predecessor_evidence_identity"], "external_xarm_source_receipt_id": receipt, "dataset_id": result["dataset_id"], "dataset_revision": result["dataset_revision"], "dataset_license": result["dataset_license"], "physical_platform_provenance": result["physical_platform_provenance"], "publisher_robot_type_field": result["publisher_robot_type_field"], "publisher_file_count": result["publisher_file_count"], "publisher_bytes_verified": result["publisher_bytes_verified"], "publisher_episode_count": result["publisher_episode_count"], "publisher_frame_count": result["publisher_frame_count"], "publisher_task_count": result["publisher_task_count"], "video_files_downloaded": 0, "semantic_qualification_required": True, "semantic_qualification_completed": False, "training_executed": False, "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-663-external-xarm-source-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

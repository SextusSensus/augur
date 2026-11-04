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

from src.external_droid_source import ExternalDroidSourceError, verify_external_droid_source
from src.variable_scene_reasoning_contract import canonical

PREDECESSOR = ROOT / "data/round-660-packaging-regression-seal-evidence.json"
CONTRACT = ROOT / "specs/round661_gate1_external_droid_source_contract.json"
CACHE = ROOT / "data/external-cache/lerobot-droid-100-87301a2"
CONTRACT_SHA256 = "c6694cb49c3337bec2232e619cadffff61ae097bb9299670db050505113ac3bf"
PREDECESSOR_ID = "0a97273f849d883b6b174f2b87e3ed48874480423a8f481c11a6ea4b480b4984"


def build(predecessor: Path = PREDECESSOR, contract: Path = CONTRACT, cache: Path = CACHE):
    return verify_external_droid_source(predecessor, contract, cache)


def refused(function) -> bool:
    try:
        function()
        return False
    except (ExternalDroidSourceError, ValueError, OSError, KeyError):
        return True


def main() -> int:
    inputs = (PREDECESSOR, CONTRACT) + tuple(
        sorted(path for path in CACHE.rglob("*") if path.is_file())
    )
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs}
    result = build()
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool) -> None:
        checks.append({"name": name, "passed": bool(passed)})

    check(
        "round660_predecessor_seal_is_exact_and_self_verified",
        result["predecessor_evidence_identity"] == PREDECESSOR_ID,
    )
    check(
        "frozen_source_contract_bytes_are_exact",
        hashlib.sha256(CONTRACT.read_bytes()).hexdigest() == CONTRACT_SHA256,
    )
    check(
        "public_ungated_dataset_revision_and_mit_license_are_exact",
        result["dataset_id"] == "lerobot/droid_100"
        and result["dataset_revision"] == "87301a2d2e99340e2010c9ef0f1d8e780b08aaf9"
        and result["dataset_license"] == "mit"
        and result["dataset_public"]
        and not result["dataset_gated"],
    )
    check(
        "six_required_artifact_hashes_and_sizes_match",
        len(result["artifact_certificates"]) == 6
        and all(
            hashlib.sha256((CACHE / row["path"]).read_bytes()).hexdigest() == row["sha256"]
            and (CACHE / row["path"]).stat().st_size == row["bytes"]
            for row in result["artifact_certificates"]
        ),
    )
    check(
        "one_structured_shard_and_total_bytes_are_exact",
        result["data_shard_count"] == 1
        and result["publisher_file_count"] == 6
        and result["publisher_bytes_verified"] == 2856273,
    )
    check(
        "publisher_episode_frame_task_rate_and_dimensions_are_exact",
        result["publisher_episode_count"] == 100
        and result["publisher_frame_count"] == 32212
        and result["publisher_task_count"] == 47
        and result["fps"] == 15
        and result["state_dimension"] == result["action_dimension"] == 7,
    )
    check(
        "primary_droid_project_paper_platform_and_conversion_references_are_bound",
        result["source_family"] == "DROID"
        and result["primary_provenance"]["project"] == "https://droid-dataset.github.io/"
        and result["primary_provenance"]["paper"] == "https://arxiv.org/abs/2403.12945"
        and "huggingface/lerobot" in result["primary_provenance"]["conversion_documentation"],
    )
    check(
        "real_franka_provenance_and_unknown_converted_robot_field_are_both_retained",
        result["physical_platform_provenance"] == "Franka Panda 7-DoF robot arm"
        and result["collection_domain"] == "offline real-robot manipulation"
        and result["publisher_robot_type_field"] == "unknown"
        and result["semantic_qualification_required"]
        and not result["semantic_qualification_completed"]
        and not result["semantic_training_eligible"],
    )
    check(
        "no_visual_artifact_was_downloaded_or_processed",
        result["publisher_video_stream_count"] == 3
        and result["video_files_downloaded"] == 0
        and not result["visual_processing_performed"]
        and not any(
            path.suffix.lower() in {".mp4", ".avi", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png"}
            for path in CACHE.rglob("*")
            if path.is_file()
        ),
    )
    unsigned = dict(result)
    receipt = unsigned.pop("external_droid_source_receipt_id")
    check(
        "complete_source_receipt_is_content_addressed",
        receipt == hashlib.sha256(canonical(unsigned)).hexdigest(),
    )

    with tempfile.TemporaryDirectory(prefix="wm661-g1-") as temporary:
        root = Path(temporary)
        output = root / "result.json"
        run = subprocess.run(
            [
                sys.executable,
                str(ROOT / "verify_external_droid_source.py"),
                "--predecessor",
                str(PREDECESSOR),
                "--contract",
                str(CONTRACT),
                "--cache-root",
                str(CACHE),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        cli = json.loads(output.read_text()) if output.is_file() else {}
        check(
            "zero_code_cli_is_deterministic_and_inputs_are_immutable",
            run.returncode == 0
            and cli == result == build()
            and before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
        )

        missing = root / "missing"
        shutil.copytree(CACHE, missing)
        (missing / "meta/stats.json").unlink()
        check("missing_required_file_fails_closed", refused(lambda: build(cache=missing)))

        mutated = root / "mutated"
        shutil.copytree(CACHE, mutated)
        path = mutated / "meta/info.json"
        payload = bytearray(path.read_bytes())
        payload[-2] ^= 1
        path.write_bytes(payload)
        check("publisher_byte_substitution_fails_closed", refused(lambda: build(cache=mutated)))

        visual = root / "visual"
        shutil.copytree(CACHE, visual)
        (visual / "videos").mkdir()
        (visual / "videos/frame.mp4").write_bytes(b"forbidden")
        check("extra_visual_artifact_fails_closed", refused(lambda: build(cache=visual)))

        policy = json.loads(CONTRACT.read_text())
        policy["dataset"]["revision"] = "main"
        policy_path = root / "policy.json"
        policy_path.write_bytes(canonical(policy))
        predecessor = json.loads(PREDECESSOR.read_text())
        predecessor["seal_gate_closed"] = False
        predecessor_path = root / "predecessor.json"
        predecessor_path.write_bytes(canonical(predecessor))
        check(
            "frozen_policy_or_predecessor_mutation_fails_closed",
            refused(lambda: build(contract=policy_path))
            and refused(lambda: build(predecessor=predecessor_path)),
        )

    check(
        "source_gate_performs_no_split_semantic_claim_inference_training_or_authority",
        not result["semantic_qualification_completed"]
        and not result["split_materialized"]
        and not result["test_targets_opened"]
        and not result["inference_executed"]
        and not result["training_executed"]
        and not result["hardware_dispatch_performed"]
        and not result["deployment_approved"]
        and not result["physical_execution_authorized"],
    )

    passed = sum(bool(row["passed"]) for row in checks)
    evidence = {
        "schema": "worldmodel.round661.external-droid-source-evidence.v1",
        "round": 661,
        "gate": 1,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "predecessor_evidence_identity": result["predecessor_evidence_identity"],
        "external_droid_source_receipt_id": receipt,
        "dataset_id": result["dataset_id"],
        "dataset_revision": result["dataset_revision"],
        "dataset_license": result["dataset_license"],
        "physical_platform_provenance": result["physical_platform_provenance"],
        "collection_domain": result["collection_domain"],
        "publisher_robot_type_field": result["publisher_robot_type_field"],
        "publisher_file_count": result["publisher_file_count"],
        "publisher_bytes_verified": result["publisher_bytes_verified"],
        "publisher_episode_count": result["publisher_episode_count"],
        "publisher_frame_count": result["publisher_frame_count"],
        "publisher_task_count": result["publisher_task_count"],
        "video_files_downloaded": 0,
        "semantic_qualification_required": True,
        "semantic_qualification_completed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (ROOT / "data/round-661-external-droid-source-evidence.json").write_bytes(canonical(evidence))
    assert len(checks) == 16, len(checks)
    assert passed == 16, json.dumps(evidence, indent=2)
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

PREDECESSOR = "2e7397211c6cc9defdd625379f48bb2bf31ce7d01fc1a13299095471dcd7886e"
CONTRACT_SHA256 = "2bafbf273d82dd6bd53977b84ce859e738a0adddafa154d9552e2d21d80b4b45"
VISUAL_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png"}


class ExternalUr5SourceError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalUr5SourceError("source JSON differs") from error
    if not isinstance(value, dict):
        raise ExternalUr5SourceError("source JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_external_ur5_source(
    predecessor_path: Path, contract_path: Path, cache_root: Path
) -> dict[str, Any]:
    predecessor = _load(predecessor_path)
    unsigned = dict(predecessor)
    identity = unsigned.pop("evidence_identity", None)
    if (
        predecessor.get("schema") != "worldmodel.round661.packaging-regression-seal-evidence.v1"
        or predecessor.get("seal_gate_closed") is not True
        or identity != PREDECESSOR
        or identity != hashlib.sha256(canonical(unsigned)).hexdigest()
    ):
        raise ExternalUr5SourceError("Round 661 predecessor differs")
    if _sha(contract_path) != CONTRACT_SHA256:
        raise ExternalUr5SourceError("frozen UR5 source contract differs")
    contract = _load(contract_path)
    if (
        contract.get("schema") != "worldmodel.round662.external-ur5-source-contract.v1"
        or contract.get("predecessor", {}).get("evidence_identity") != identity
    ):
        raise ExternalUr5SourceError("UR5 source contract lineage differs")

    expected = {row["path"]: row for row in contract["required_files"]}
    actual = {p.relative_to(cache_root).as_posix(): p for p in cache_root.rglob("*") if p.is_file()}
    if set(actual) != set(expected):
        raise ExternalUr5SourceError("UR5 cache file set differs")
    certificates = []
    for name, row in expected.items():
        path = actual[name]
        if name.startswith(tuple(contract["forbidden"]["path_prefixes"])) or path.suffix.lower() in VISUAL_EXTENSIONS:
            raise ExternalUr5SourceError("visual artifact exists")
        if path.stat().st_size != row["bytes"] or _sha(path) != row["sha256"]:
            raise ExternalUr5SourceError("publisher artifact identity differs")
        certificates.append(dict(row))

    info = _load(cache_root / "meta/info.json")
    features = info.get("features", {})
    state, action = features.get("observation.state", {}), features.get("action", {})
    videos = sorted(name for name, value in features.items() if value.get("dtype") == "video")
    expected_values = contract["expected"]
    if (
        info.get("robot_type") != contract["dataset"]["publisher_robot_type_field"]
        or info.get("total_episodes") != expected_values["total_episodes"]
        or info.get("total_frames") != expected_values["total_frames"]
        or info.get("total_tasks") != expected_values["total_tasks"]
        or info.get("fps") != expected_values["fps"]
        or state.get("shape") != [expected_values["state_dimension"]]
        or action.get("shape") != [expected_values["action_dimension"]]
        or len(videos) != expected_values["video_stream_count_in_publisher_schema"]
    ):
        raise ExternalUr5SourceError("publisher UR5 metadata differs")
    card = (cache_root / "README.md").read_text(encoding="utf-8").lower()
    if not all(token in card for token in ("license: cc-by-4.0", "sites.google.com/view/berkeley-ur5", "lerobot")):
        raise ExternalUr5SourceError("UR5 card provenance differs")

    result = {
        "schema":"worldmodel.round662.external-ur5-source-certificate.v1",
        "status":"immutable_real_robot_structured_source_verified_semantics_pending",
        "predecessor_evidence_identity":identity,
        "dataset_id":contract["dataset"]["id"], "dataset_revision":contract["dataset"]["revision"],
        "dataset_license":contract["dataset"]["license"], "dataset_public":True, "dataset_gated":False,
        "source_family":contract["dataset"]["source_family"],
        "physical_platform_provenance":contract["dataset"]["physical_platform"],
        "collection_domain":contract["dataset"]["collection_domain"],
        "publisher_robot_type_field":info["robot_type"], "primary_provenance":contract["primary_provenance"],
        "artifact_certificates":certificates, "publisher_file_count":len(certificates),
        "publisher_bytes_verified":sum(row["bytes"] for row in certificates),
        "data_shard_count":sum(row["kind"] == "structured_data" for row in certificates),
        "publisher_episode_count":info["total_episodes"], "publisher_frame_count":info["total_frames"],
        "publisher_task_count":info["total_tasks"], "fps":info["fps"],
        "state_dimension":state["shape"][0], "action_dimension":action["shape"][0],
        "publisher_video_stream_count":len(videos), "video_files_downloaded":0,
        "visual_processing_performed":False, "semantic_qualification_required":True,
        "semantic_qualification_completed":False, "semantic_training_eligible":False,
        "split_materialized":False, "test_targets_opened":False, "inference_executed":False,
        "training_executed":False, "hardware_dispatch_performed":False,
        "deployment_approved":False, "physical_execution_authorized":False,
    }
    result["external_ur5_source_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalUr5SourceError", "verify_external_ur5_source"]

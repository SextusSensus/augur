from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

PREDECESSOR = "cde709ae006b397efeb94f6f1ec92ea18938ace68c715e66da3014c7f08479e5"
CONTRACT_SHA256 = "a6e6e8364047cf620f98ec7d6de3d3d7ce66e85f656638a49a812931c78ea761"
VISUAL_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png"}


class ExternalXarmSourceError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalXarmSourceError("source JSON differs") from error
    if not isinstance(value, dict):
        raise ExternalXarmSourceError("source JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_external_xarm_source(predecessor_path: Path, contract_path: Path, cache_root: Path) -> dict[str, Any]:
    predecessor = _load(predecessor_path)
    unsigned = dict(predecessor)
    identity = unsigned.pop("evidence_identity", None)
    if not (
        predecessor.get("schema") == "worldmodel.round662.ur5-semantic-trajectory-audit-evidence.v1"
        and predecessor.get("status") == "pass"
        and predecessor.get("audit_verdict") == "audit_verified_semantic_training_blocked"
        and identity == PREDECESSOR
        and identity == hashlib.sha256(canonical(unsigned)).hexdigest()
    ):
        raise ExternalXarmSourceError("Round 662 rejection evidence differs")
    if _sha(contract_path) != CONTRACT_SHA256:
        raise ExternalXarmSourceError("frozen xArm source contract differs")
    contract = _load(contract_path)
    if contract.get("schema") != "worldmodel.round663.external-xarm-source-contract.v1" or contract["predecessor"]["evidence_identity"] != identity:
        raise ExternalXarmSourceError("xArm contract lineage differs")
    expected = {row["path"]: row for row in contract["required_files"]}
    actual = {path.relative_to(cache_root).as_posix(): path for path in cache_root.rglob("*") if path.is_file()}
    if set(actual) != set(expected):
        raise ExternalXarmSourceError("xArm cache file set differs")
    certificates = []
    for name, row in expected.items():
        path = actual[name]
        if name.startswith(tuple(contract["forbidden"]["path_prefixes"])) or path.suffix.lower() in VISUAL_EXTENSIONS:
            raise ExternalXarmSourceError("visual artifact exists")
        if path.stat().st_size != row["bytes"] or _sha(path) != row["sha256"]:
            raise ExternalXarmSourceError("publisher artifact identity differs")
        certificates.append(dict(row))
    info = _load(cache_root / "meta/info.json")
    features = info.get("features", {})
    state, action = features.get("observation.state", {}), features.get("action", {})
    videos = sorted(name for name, value in features.items() if value.get("dtype") == "video")
    wanted = contract["expected"]
    if not (
        info.get("robot_type") == contract["dataset"]["publisher_robot_type_field"]
        and info.get("total_episodes") == wanted["total_episodes"]
        and info.get("total_frames") == wanted["total_frames"]
        and info.get("total_tasks") == wanted["total_tasks"]
        and info.get("fps") == wanted["fps"]
        and state.get("shape") == [wanted["state_dimension"]]
        and action.get("shape") == [wanted["action_dimension"]]
        and len(videos) == wanted["video_stream_count_in_publisher_schema"]
    ):
        raise ExternalXarmSourceError("publisher xArm metadata differs")
    card = (cache_root / "README.md").read_text(encoding="utf-8").lower()
    if not all(token in card for token in ("license: apache-2.0", "utokyo_xarm_pick_and_place", "lerobot")):
        raise ExternalXarmSourceError("xArm card provenance differs")
    result = {
        "schema": "worldmodel.round663.external-xarm-source-certificate.v1",
        "status": "immutable_real_robot_structured_source_verified_semantics_pending",
        "predecessor_evidence_identity": identity,
        "dataset_id": contract["dataset"]["id"],
        "dataset_revision": contract["dataset"]["revision"],
        "dataset_license": contract["dataset"]["license"],
        "dataset_public": True,
        "dataset_gated": False,
        "source_family": contract["dataset"]["source_family"],
        "physical_platform_provenance": contract["dataset"]["physical_platform"],
        "collection_domain": contract["dataset"]["collection_domain"],
        "publisher_robot_type_field": info["robot_type"],
        "primary_provenance": contract["primary_provenance"],
        "artifact_certificates": certificates,
        "publisher_file_count": len(certificates),
        "publisher_bytes_verified": sum(row["bytes"] for row in certificates),
        "data_shard_count": sum(row["kind"] == "structured_data" for row in certificates),
        "publisher_episode_count": info["total_episodes"],
        "publisher_frame_count": info["total_frames"],
        "publisher_task_count": info["total_tasks"],
        "fps": info["fps"],
        "state_dimension": state["shape"][0],
        "action_dimension": action["shape"][0],
        "publisher_video_stream_count": len(videos),
        "video_files_downloaded": 0,
        "visual_processing_performed": False,
        "semantic_qualification_required": True,
        "semantic_qualification_completed": False,
        "semantic_training_eligible": False,
        "split_materialized": False,
        "test_targets_opened": False,
        "inference_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["external_xarm_source_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalXarmSourceError", "verify_external_xarm_source"]

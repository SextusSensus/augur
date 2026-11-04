from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

PREDECESSOR = "0a97273f849d883b6b174f2b87e3ed48874480423a8f481c11a6ea4b480b4984"
POLICY_SHA256 = "c6694cb49c3337bec2232e619cadffff61ae097bb9299670db050505113ac3bf"
VISUAL_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png"}


class ExternalDroidSourceError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalDroidSourceError("source JSON differs") from error
    if not isinstance(value, dict):
        raise ExternalDroidSourceError("source JSON root differs")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_external_droid_source(
    predecessor_path: Path,
    contract_path: Path,
    cache_root: Path,
) -> dict[str, Any]:
    predecessor = _load(predecessor_path)
    unsigned_predecessor = dict(predecessor)
    stored_predecessor = unsigned_predecessor.pop("evidence_identity", None)
    if (
        predecessor.get("schema") != "worldmodel.round660.packaging-regression-seal-evidence.v1"
        or predecessor.get("seal_gate_closed") is not True
        or stored_predecessor != PREDECESSOR
        or stored_predecessor != hashlib.sha256(canonical(unsigned_predecessor)).hexdigest()
    ):
        raise ExternalDroidSourceError("Round 660 predecessor differs")

    if _sha(contract_path) != POLICY_SHA256:
        raise ExternalDroidSourceError("frozen DROID source contract differs")
    contract = _load(contract_path)
    if (
        contract.get("schema") != "worldmodel.round661.external-droid-source-contract.v1"
        or contract.get("predecessor", {}).get("evidence_identity") != stored_predecessor
    ):
        raise ExternalDroidSourceError("DROID source contract lineage differs")

    expected = {row["path"]: row for row in contract["required_files"]}
    actual = {
        path.relative_to(cache_root).as_posix(): path
        for path in cache_root.rglob("*")
        if path.is_file()
    }
    if set(actual) != set(expected):
        raise ExternalDroidSourceError("DROID cache file set differs")

    certificates = []
    forbidden_prefixes = tuple(contract["forbidden"]["path_prefixes"])
    forbidden_extensions = set(contract["forbidden"]["extensions"])
    for name, row in expected.items():
        path = actual[name]
        if name.startswith(forbidden_prefixes) or path.suffix.lower() in forbidden_extensions:
            raise ExternalDroidSourceError("visual artifact exists")
        if path.stat().st_size != row["bytes"] or _sha(path) != row["sha256"]:
            raise ExternalDroidSourceError("publisher artifact identity differs")
        certificates.append(
            {"path": name, "bytes": row["bytes"], "sha256": row["sha256"], "kind": row["kind"]}
        )

    info = _load(cache_root / "meta/info.json")
    features = info.get("features", {})
    state = features.get("observation.state", {})
    action = features.get("action", {})
    video_features = sorted(
        name for name, feature in features.items() if feature.get("dtype") == "video"
    )
    expected_values = contract["expected"]
    if (
        info.get("robot_type") != contract["dataset"]["publisher_robot_type_field"]
        or info.get("total_episodes") != expected_values["total_episodes"]
        or info.get("total_frames") != expected_values["total_frames"]
        or info.get("total_tasks") != expected_values["total_tasks"]
        or info.get("fps") != expected_values["fps"]
        or state.get("shape") != [expected_values["state_dimension"]]
        or action.get("shape") != [expected_values["action_dimension"]]
        or len(video_features) != expected_values["video_stream_count_in_publisher_schema"]
    ):
        raise ExternalDroidSourceError("publisher DROID metadata differs")

    card = (cache_root / "README.md").read_text(encoding="utf-8").lower()
    required_card_tokens = (
        "license: mit",
        "https://droid-dataset.github.io/",
        "https://arxiv.org/abs/2403.12945",
        "lerobot",
    )
    if not all(token in card for token in required_card_tokens):
        raise ExternalDroidSourceError("DROID card provenance differs")

    result = {
        "schema": "worldmodel.round661.external-droid-source-certificate.v1",
        "status": "immutable_real_robot_structured_source_verified_semantics_pending",
        "predecessor_evidence_identity": stored_predecessor,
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
        "publisher_video_stream_count": len(video_features),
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
    result["external_droid_source_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalDroidSourceError", "verify_external_droid_source"]

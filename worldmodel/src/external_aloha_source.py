from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from src.variable_scene_reasoning_contract import canonical

ROUND658_SEAL = "ea099195af14bbab682969a4a149fb78eecab8b59803e7b9e779bfa72fd51a40"


class ExternalAlohaSourceError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExternalAlohaSourceError("JSON source input differs") from error
    if not isinstance(value, dict):
        raise ExternalAlohaSourceError("JSON source root differs")
    return value


def _sha(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as error:
        raise ExternalAlohaSourceError("required publisher file is unavailable") from error


def _verify_predecessor(path: Path) -> dict[str, Any]:
    value = _load(path)
    unsigned = dict(value)
    identity = unsigned.pop("evidence_identity", None)
    if not (
        value.get("schema") == "worldmodel.round658.packaging-regression-seal-evidence.v1"
        and value.get("seal_gate_closed") is True
        and value.get("round") == 658 and value.get("gate") == 10
        and identity == ROUND658_SEAL
        and identity == hashlib.sha256(canonical(unsigned)).hexdigest()
    ):
        raise ExternalAlohaSourceError("Round 658 predecessor seal differs")
    return value


def verify_external_aloha_source(predecessor_path: Path, contract_path: Path, cache_root: Path) -> dict[str, Any]:
    predecessor = _verify_predecessor(predecessor_path)
    contract = _load(contract_path)
    if contract.get("schema") != "worldmodel.round659.external-aloha-source-contract.v1" or contract.get("status") != "frozen-before-split-or-training" or contract.get("predecessor_seal_identity") != predecessor["evidence_identity"]:
        raise ExternalAlohaSourceError("external source contract differs")
    source = contract.get("source", {})
    if source.get("dataset_id") != "lerobot/aloha_sim_transfer_cube_scripted" or source.get("revision") != "c5467ba9059e4c65f27775ced212076980a173fb" or source.get("license") != "apache-2.0" or source.get("public") is not True or source.get("gated") is not False:
        raise ExternalAlohaSourceError("publisher identity or license differs")
    required = contract.get("required_files")
    if not isinstance(required, dict) or len(required) != 6:
        raise ExternalAlohaSourceError("required publisher manifest differs")
    files = []
    for relative, expected in required.items():
        if not isinstance(relative, str) or Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise ExternalAlohaSourceError("publisher path differs")
        path = (cache_root / relative).resolve()
        if not path.is_relative_to(cache_root.resolve()) or not path.is_file():
            raise ExternalAlohaSourceError("publisher file missing or escaped")
        size, digest = path.stat().st_size, _sha(path)
        if size != expected.get("bytes") or digest != expected.get("sha256"):
            raise ExternalAlohaSourceError("publisher file identity differs")
        files.append({"relative_path": relative, "bytes": size, "sha256": digest})
    info = _load(cache_root / "meta/info.json")
    if info.get("codebase_version") != "v3.0" or info.get("robot_type") != source["robot_type"] or info.get("total_episodes") != source["total_episodes"] or info.get("total_frames") != source["total_frames"] or info.get("fps") != source["fps"]:
        raise ExternalAlohaSourceError("publisher metadata totals differ")
    features = info.get("features", {})
    allowed = contract["nonvisual_policy"]["allowed_tabular_features"]
    if not all(name in features for name in allowed) or features["observation.state"].get("shape") != [14] or features["action"].get("shape") != [14]:
        raise ExternalAlohaSourceError("publisher structured feature schema differs")
    readme = (cache_root / "README.md").read_text(encoding="utf-8").lower()
    if "license: apache-2.0" not in readme:
        raise ExternalAlohaSourceError("publisher license declaration differs")
    forbidden = tuple(contract["nonvisual_policy"]["forbidden_download_prefixes"])
    cached_relatives = [str(path.relative_to(cache_root)).replace("\\", "/") for path in cache_root.rglob("*") if path.is_file()]
    if any(relative.startswith(forbidden) for relative in cached_relatives):
        raise ExternalAlohaSourceError("visual publisher asset was downloaded")
    claim = contract.get("claim_boundary", {})
    if claim.get("external_simulated_robotics_data") is not True or claim.get("real_robot_data") is not False or claim.get("si_units_declared") is not False or claim.get("object_state_available_nonvisually") is not False or claim.get("training_authorized_at_gate1") is not False or claim.get("physical_execution_authorized") is not False:
        raise ExternalAlohaSourceError("external source claim boundary differs")
    result: dict[str, Any] = {
        "schema":"worldmodel.round659.external-aloha-source-certificate.v1",
        "status":"pinned_external_nonvisual_source_verified",
        "round_658_predecessor_seal_identity":predecessor["evidence_identity"],
        "dataset_id":source["dataset_id"], "revision":source["revision"],
        "license":source["license"], "publisher_file_certificates":files,
        "publisher_file_count":len(files), "publisher_bytes_verified":sum(row["bytes"] for row in files),
        "episode_count":source["total_episodes"], "frame_count":source["total_frames"],
        "fps":source["fps"], "state_dimension":14, "action_dimension":14,
        "video_files_downloaded":0, "visual_processing_performed":False,
        "external_simulated_robotics_data":True, "real_robot_data":False,
        "si_units_declared":False, "object_state_available_nonvisually":False,
        "training_executed":False, "training_authorized":False,
        "hardware_dispatch_performed":False, "safety_approval_received":False,
        "deployment_approved":False, "physical_execution_authorized":False,
    }
    result["external_aloha_source_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["ExternalAlohaSourceError", "verify_external_aloha_source"]

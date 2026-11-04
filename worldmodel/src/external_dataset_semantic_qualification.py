from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .external_training_campaign_readiness import compile_campaign
from .platform_owned_external_dataset_intake import COMPONENTS, IDENTITY_KEYS, ROLES, UNITS, validate_dataset

GATE1_EVIDENCE = "e600d386d38594b0c02a0efa9024bec09b1d51affa33caddbf14c75a8ea8860a"


class DatasetQualificationError(ValueError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _keys(value: Any, expected: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict) or set(value) != expected:
        raise DatasetQualificationError(f"{label} fields differ")
    return value


def _file(root: Path, relative: str, label: str) -> Path:
    if not isinstance(relative, str) or not relative:
        raise DatasetQualificationError(f"{label} path missing")
    root = root.resolve(); path = (root / relative).resolve()
    try: path.relative_to(root)
    except ValueError as exc: raise DatasetQualificationError(f"{label} path escapes workspace") from exc
    if not path.is_file(): raise DatasetQualificationError(f"{label} file missing")
    return path


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def qualify_dataset(campaign_path: Path, qualification_path: Path) -> dict[str, Any]:
    campaign = compile_campaign(campaign_path)
    if not campaign["handoff_ready"]:
        raise DatasetQualificationError("campaign is not handoff ready")
    raw = json.loads(qualification_path.read_text(encoding="utf-8"))
    _keys(raw, {"schema", "gate1_evidence_identity", "campaign_readiness_receipt_id", "dataset", "provenance", "semantics", "custody"}, "qualification")
    if raw["schema"] != "worldmodel.external-dataset-qualification.v1" or raw["gate1_evidence_identity"] != GATE1_EVIDENCE or raw["campaign_readiness_receipt_id"] != campaign["readiness_receipt_id"]:
        raise DatasetQualificationError("qualification lineage differs")
    dataset_ref = _keys(raw["dataset"], {"path", "sha256", "bytes"}, "dataset reference")
    provenance = _keys(raw["provenance"], {"provider", "source_id", "collection_method", "collected_start_utc", "collected_end_utc", "license_identifier", "license_evidence_path", "license_evidence_sha256", "consent_or_legal_basis"}, "provenance")
    semantics = _keys(raw["semantics"], {"coordinate_frame_id", "frame_convention", "timebase", "timestamp_unit", "action_semantics", "embodiment_manifest_path", "embodiment_manifest_sha256"}, "semantics")
    custody = _keys(raw["custody"], {"training_owner", "independent_evaluation_owner", "blind_test_custodian"}, "custody")
    root = qualification_path.parent
    dataset_path = _file(root, dataset_ref["path"], "dataset")
    if dataset_ref["sha256"] != _sha(dataset_path) or dataset_ref["bytes"] != dataset_path.stat().st_size:
        raise DatasetQualificationError("dataset reference content differs")
    if dataset_ref["sha256"] != campaign["dataset_sha256"] or dataset_ref["bytes"] != campaign["dataset_bytes"]:
        raise DatasetQualificationError("campaign dataset binding differs")
    try: dataset = validate_dataset(json.loads(dataset_path.read_text(encoding="utf-8")))
    except Exception as exc: raise DatasetQualificationError("dataset intake semantics fail") from exc
    license_path = _file(root, provenance["license_evidence_path"], "license evidence")
    embodiment_path = _file(root, semantics["embodiment_manifest_path"], "embodiment manifest")
    if provenance["license_evidence_sha256"] != _sha(license_path) or semantics["embodiment_manifest_sha256"] != _sha(embodiment_path):
        raise DatasetQualificationError("qualification support content differs")
    if any(not isinstance(provenance[k], str) or not provenance[k].strip() for k in ("provider", "source_id", "collection_method", "license_identifier", "consent_or_legal_basis")):
        raise DatasetQualificationError("provenance declaration incomplete")
    if not str(provenance["collected_start_utc"]).endswith("Z") or not str(provenance["collected_end_utc"]).endswith("Z") or provenance["collected_start_utc"] > provenance["collected_end_utc"]:
        raise DatasetQualificationError("collection interval invalid")
    if provenance["provider"] != dataset["source"]["provider"] or provenance["source_id"] != dataset["source"]["source_id"] or provenance["license_identifier"] != dataset["source"]["license"]:
        raise DatasetQualificationError("dataset provenance differs")
    if semantics["frame_convention"] != "right-handed" or semantics["timebase"] != "monotonic" or semantics["timestamp_unit"] != "s" or semantics["action_semantics"] != UNITS["action"] or not str(semantics["coordinate_frame_id"]).strip():
        raise DatasetQualificationError("physical semantics differ")
    embodiment = json.loads(embodiment_path.read_text(encoding="utf-8"))
    embodiment_ids = sorted({group["embodiment_id"] for group in dataset["causal_groups"]})
    if embodiment.get("schema") != "worldmodel.external-embodiment-set.v1" or sorted(embodiment.get("embodiment_ids", [])) != embodiment_ids or embodiment.get("coordinate_frame_id") != semantics["coordinate_frame_id"]:
        raise DatasetQualificationError("embodiment semantics differ")
    owner = json.loads(campaign_path.read_text(encoding="utf-8"))
    if custody["training_owner"] != owner["campaign_owner"] or custody["independent_evaluation_owner"] != owner["independent_evaluation_owner"] or custody["blind_test_custodian"] != owner["independent_evaluation_owner"]:
        raise DatasetQualificationError("dataset custody differs")
    counts = {role: sum(group["lifecycle_role"] == role for group in dataset["causal_groups"]) for role in ROLES}
    record = {
        "schema": "worldmodel.external-dataset-semantic-qualification.v1",
        "status": "qualified_for_external_execution_handoff_unverified",
        "campaign_readiness_receipt_id": campaign["readiness_receipt_id"],
        "campaign_owner": owner["campaign_owner"],
        "independent_evaluation_owner": owner["independent_evaluation_owner"],
        "execution": dict(owner["execution"]),
        "dataset_sha256": dataset_ref["sha256"],
        "license_evidence_sha256": provenance["license_evidence_sha256"],
        "embodiment_manifest_sha256": semantics["embodiment_manifest_sha256"],
        "role_counts": counts,
        "role_isolation_keys": list(IDENTITY_KEYS),
        "units": dict(UNITS),
        "state_components": list(COMPONENTS),
        "coordinate_frame_id": semantics["coordinate_frame_id"],
        "embodiment_ids": embodiment_ids,
        "blind_test_targets_opened": 0,
        "optimizer_steps": 0,
        "checkpoint_writes": 0,
        "authentic_external_evidence_accepted": False,
        "hardware_dispatch_performed": False,
        "physical_execution_authorized": False,
    }
    record["qualification_id"] = hashlib.sha256(_canonical(record)).hexdigest()
    return record

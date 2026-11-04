from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROUND642_SEAL = "bc25facffcfafc24d692b9c6472298c40bdfce9e151e7d73da2e9f271d365310"
SCHEMA = "worldmodel.external-training-campaign.v1"
AUTH_PHRASE = "I authorize this bounded external training campaign"


class CampaignError(ValueError):
    pass


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _exact_keys(value: dict[str, Any], expected: set[str], label: str) -> None:
    if set(value) != expected:
        raise CampaignError(f"{label} fields differ")


def _safe_dataset(root: Path, relative: str) -> Path:
    if not relative:
        raise CampaignError("dataset path missing")
    candidate = (root / relative).resolve()
    root = root.resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise CampaignError("dataset path escapes campaign workspace") from exc
    if not candidate.is_file():
        raise CampaignError("dataset file missing")
    return candidate


def compile_campaign(campaign_path: Path) -> dict[str, Any]:
    raw = json.loads(campaign_path.read_text(encoding="utf-8"))
    _exact_keys(raw, {"schema", "campaign_id", "round642_seal_identity", "campaign_owner", "independent_evaluation_owner", "dataset", "execution", "authorization", "authority"}, "campaign")
    if raw["schema"] != SCHEMA or raw["round642_seal_identity"] != ROUND642_SEAL:
        raise CampaignError("campaign schema or Round 642 seal differs")
    if not isinstance(raw["campaign_id"], str) or not raw["campaign_id"].strip():
        raise CampaignError("campaign id missing")
    dataset = raw["dataset"]
    execution = raw["execution"]
    authorization = raw["authorization"]
    authority = raw["authority"]
    _exact_keys(dataset, {"path", "sha256", "bytes", "declared_external", "repository_fixture", "license", "provenance_statement"}, "dataset")
    _exact_keys(execution, {"maximum_optimizer_steps", "microbatch_size", "gradient_accumulation_steps", "compute_device"}, "execution")
    _exact_keys(authorization, {"requested_by", "accepted_at_utc", "phrase", "permit_optimizer_steps", "permit_checkpoint_writes", "permit_blind_test"}, "authorization")
    _exact_keys(authority, {"network_access_permitted", "hardware_dispatch_permitted", "deployment_approved", "physical_execution_authorized"}, "authority")
    if any(authority.values()):
        raise CampaignError("campaign handoff cannot grant network, hardware, deployment, or physical authority")
    if execution["compute_device"] not in {"cpu", "cuda"} or not all(isinstance(execution[k], int) and execution[k] > 0 for k in ("maximum_optimizer_steps", "microbatch_size", "gradient_accumulation_steps")):
        raise CampaignError("execution envelope invalid")

    blockers: list[str] = []
    data_path: Path | None = None
    try:
        data_path = _safe_dataset(campaign_path.parent, dataset["path"])
    except CampaignError as exc:
        blockers.append(str(exc))
    digest = ""
    size = 0
    if data_path is not None:
        payload = data_path.read_bytes()
        digest, size = hashlib.sha256(payload).hexdigest(), len(payload)
        if dataset["sha256"] != digest:
            blockers.append("dataset sha256 differs")
        if dataset["bytes"] != size:
            blockers.append("dataset byte count differs")
    owner = str(raw["campaign_owner"]).strip()
    evaluator = str(raw["independent_evaluation_owner"]).strip()
    if not owner:
        blockers.append("external campaign owner missing")
    if not evaluator:
        blockers.append("independent evaluation owner missing")
    if owner and evaluator and owner == evaluator:
        blockers.append("evaluation owner is not independent")
    if not dataset["declared_external"] or dataset["repository_fixture"]:
        blockers.append("dataset is not declared non-repository external evidence")
    if not str(dataset["license"]).strip() or not str(dataset["provenance_statement"]).strip():
        blockers.append("dataset license or provenance missing")
    if authorization["requested_by"] != owner or not str(authorization["accepted_at_utc"]).endswith("Z"):
        blockers.append("authorization owner or UTC acceptance missing")
    if authorization["phrase"] != AUTH_PHRASE or not all(authorization[k] is True for k in ("permit_optimizer_steps", "permit_checkpoint_writes", "permit_blind_test")):
        blockers.append("bounded training authorization incomplete")

    bound = {"campaign": raw, "dataset_sha256": digest, "dataset_bytes": size}
    receipt_id = hashlib.sha256(_canonical(bound)).hexdigest()
    ready = not blockers
    return {
        "schema": "worldmodel.external-training-campaign-readiness.v1",
        "status": "handoff_ready_unverified" if ready else "blocked_before_execution",
        "handoff_ready": ready,
        "campaign_id": raw["campaign_id"],
        "round642_seal_identity": ROUND642_SEAL,
        "dataset_sha256": digest,
        "dataset_bytes": size,
        "blockers": blockers,
        "readiness_receipt_id": receipt_id,
        "optimizer_steps": 0,
        "checkpoint_writes": 0,
        "blind_targets_opened": 0,
        "hardware_dispatch_performed": False,
        "physical_execution_authorized": False,
        "authentic_training_accepted": False,
        "next_command": "python run_platform_owned_training_job.py --job job.json" if ready else None,
    }


def write_receipt(campaign_path: Path, output_path: Path) -> dict[str, Any]:
    receipt = compile_campaign(campaign_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(_canonical(receipt) + b"\n")
    return receipt

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
RUNNER_PATH = ROOT / "train_round676_action_causal_campaign.py"
PREFLIGHT_PATH = ROOT / "build-round676-training" / "campaign-preflight.json"
PREFLIGHT_VERIFY_PATH = ROOT / "build-round676-training" / "campaign-preflight-verification.json"
AUTH_DIR = ROOT / "build-round676-training" / "authorizations"
RUNS_DIR = ROOT / "build-round676-training" / "runs"
MANIFEST_PATH = ROOT / "build-round676-training" / "authorization-manifest.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if AUTH_DIR.exists() or RUNS_DIR.exists() or MANIFEST_PATH.exists():
        raise FileExistsError("Round 676 authorization state must be empty")
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    verification = json.loads(PREFLIGHT_VERIFY_PATH.read_text(encoding="utf-8"))
    if not preflight["passed"] or not verification["passed"] or verification["campaign_preflight_evidence_id"] != preflight["evidence_id"]:
        raise ValueError("campaign preflight chain differs")
    if verification["campaign_sha256"] != sha(CAMPAIGN_PATH) or verification["runner_sha256"] != sha(RUNNER_PATH):
        raise ValueError("campaign or runner custody differs")
    AUTH_DIR.mkdir(parents=True)
    records = []
    for run in campaign["runs"]:
        authorization = {
            "schema_version": 1,
            "round": 676,
            "run": run,
            "campaign_sha256": sha(CAMPAIGN_PATH),
            "runner_sha256": sha(RUNNER_PATH),
            "campaign_preflight_evidence_id": preflight["evidence_id"],
            "campaign_preflight_verification_evidence_id": verification["evidence_id"],
            "expected_output_directory": f"build-round676-training/runs/{run['id']}",
            "one_use": True,
            "consumed": False,
            "retry_allowed": False,
            "calibration_open_allowed": False,
            "protected_open_allowed": False,
            "round675_state_import_allowed": False,
            "hardware_or_deployment_authority": False,
        }
        authorization["authorization_id"] = canonical(authorization)
        path = AUTH_DIR / f"{run['id']}.json"
        path.write_text(json.dumps(authorization, indent=2) + "\n", encoding="utf-8")
        records.append({"run_id": run["id"], "authorization_id": authorization["authorization_id"], "path": str(path.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(path)})
    manifest = {
        "schema_version": 1,
        "round": 676,
        "campaign_sha256": sha(CAMPAIGN_PATH),
        "runner_sha256": sha(RUNNER_PATH),
        "campaign_preflight_evidence_id": preflight["evidence_id"],
        "campaign_preflight_verification_evidence_id": verification["evidence_id"],
        "authorization_count": len(records),
        "authorized_optimizer_steps": sum(run["steps"] for run in campaign["runs"]),
        "records": records,
        "runs_started": 0,
        "optimizer_steps_executed": 0,
        "calibration_open_count": 0,
        "protected_open_count": 0,
    }
    manifest["authorization_manifest_id"] = canonical(manifest)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"authorization_manifest_id": manifest["authorization_manifest_id"], "authorization_count": len(records), "authorized_optimizer_steps": manifest["authorized_optimizer_steps"]}, indent=2))


if __name__ == "__main__":
    main()

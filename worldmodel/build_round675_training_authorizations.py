from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round675_fresh_training_campaign.json"
RUNNER_PATH = ROOT / "train_round675_fresh_campaign.py"
PREFLIGHT_PATH = ROOT / "build-round675-source" / "round675-rollout-campaign-preflight.json"
AUTH_DIR = ROOT / "build-round675-training" / "authorizations"
RUNS_DIR = ROOT / "build-round675-training" / "runs"
EXPECTED_PREFLIGHT_ID = "87871a17e5d3cfcc15400bd86833b2e736c219eb1f0fb8611ed020ce8fdfb429"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    if AUTH_DIR.exists() or RUNS_DIR.exists():
        raise FileExistsError("authorization or run state already exists")
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    if not preflight["passed"] or preflight["evidence_id"] != EXPECTED_PREFLIGHT_ID or preflight["optimizer_steps"] != 0 or preflight["protected_open_count"] != 0:
        raise ValueError("campaign preflight evidence differs")
    AUTH_DIR.mkdir(parents=True)
    records = []
    for run in campaign["runs"]:
        authorization = {
            "schema_version": 1,
            "round": 675,
            "run": run,
            "campaign_sha256": sha(CAMPAIGN_PATH),
            "runner_sha256": sha(RUNNER_PATH),
            "rollout_preflight_evidence_id": EXPECTED_PREFLIGHT_ID,
            "expected_output_directory": f"build-round675-training/runs/{run['id']}",
            "one_use": True,
            "consumed": False,
            "retry_allowed": False,
            "protected_open_allowed": False,
            "round673_state_import_allowed": False,
            "hardware_or_deployment_authority": False,
        }
        authorization["authorization_id"] = canonical(authorization)
        path = AUTH_DIR / f"{run['id']}.json"
        path.write_text(json.dumps(authorization, indent=2) + "\n", encoding="utf-8")
        records.append({"run_id": run["id"], "authorization_id": authorization["authorization_id"], "path": str(path.relative_to(ROOT)).replace("\\", "/"), "sha256": sha(path)})
    manifest = {
        "schema_version": 1,
        "round": 675,
        "campaign_sha256": sha(CAMPAIGN_PATH),
        "runner_sha256": sha(RUNNER_PATH),
        "rollout_preflight_evidence_id": EXPECTED_PREFLIGHT_ID,
        "authorization_count": len(records),
        "authorized_optimizer_steps": sum(run["steps"] for run in campaign["runs"]),
        "records": records,
        "runs_started": 0,
        "optimizer_steps_executed": 0,
        "protected_open_count": 0,
    }
    manifest["authorization_manifest_id"] = canonical(manifest)
    path = AUTH_DIR.parent / "authorization-manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"authorization_manifest_id": manifest["authorization_manifest_id"], "authorization_count": len(records), "authorized_optimizer_steps": manifest["authorized_optimizer_steps"]}, indent=2))


if __name__ == "__main__":
    main()

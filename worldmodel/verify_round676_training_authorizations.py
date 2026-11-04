from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round676_training_campaign.json"
RUNNER_PATH = ROOT / "train_round676_action_causal_campaign.py"
AUTH_ROOT = ROOT / "build-round676-training"
AUTH_DIR = AUTH_ROOT / "authorizations"
MANIFEST_PATH = AUTH_ROOT / "authorization-manifest.json"
OUT_PATH = AUTH_ROOT / "authorization-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("authorization verification is one-shot")
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    checks = {
        "campaign_bound": manifest["campaign_sha256"] == sha(CAMPAIGN_PATH),
        "runner_bound": manifest["runner_sha256"] == sha(RUNNER_PATH),
        "eleven_authorizations": manifest["authorization_count"] == len(campaign["runs"]) == 11,
        "exact_step_budget": manifest["authorized_optimizer_steps"] == sum(run["steps"] for run in campaign["runs"]) == 42000,
        "zero_preexecution_state": manifest["runs_started"] == manifest["optimizer_steps_executed"] == manifest["calibration_open_count"] == manifest["protected_open_count"] == 0 and not (AUTH_ROOT / "runs").exists(),
    }
    identities = []
    for run in campaign["runs"]:
        path = AUTH_DIR / f"{run['id']}.json"
        authorization = json.loads(path.read_text(encoding="utf-8"))
        payload = {key: value for key, value in authorization.items() if key != "authorization_id"}
        checks[f"{run['id']}_file_bound"] = sha(path) == next(row["sha256"] for row in manifest["records"] if row["run_id"] == run["id"])
        checks[f"{run['id']}_exact"] = authorization["run"] == run and authorization["campaign_sha256"] == manifest["campaign_sha256"] and authorization["runner_sha256"] == manifest["runner_sha256"]
        checks[f"{run['id']}_identity"] = authorization["authorization_id"] == canonical(payload)
        checks[f"{run['id']}_one_use_closed"] = authorization["one_use"] is True and authorization["consumed"] is False and authorization["retry_allowed"] is False and authorization["calibration_open_allowed"] is False and authorization["protected_open_allowed"] is False and authorization["round675_state_import_allowed"] is False
        identities.append(authorization["authorization_id"])
    checks["authorization_ids_unique"] = len(identities) == len(set(identities)) == 11
    payload = {key: value for key, value in manifest.items() if key != "authorization_manifest_id"}
    checks["manifest_identity"] = manifest["authorization_manifest_id"] == canonical(payload)
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "training_authorization_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "authorization_manifest_id": manifest["authorization_manifest_id"],
        "authorized_optimizer_steps": manifest["authorized_optimizer_steps"],
        "preexecution_optimizer_steps": 0,
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Eleven one-use training authorizations are valid; no optimizer step, trained capability, calibration, protected access, hardware, safety, deployment, or physical authority exists yet.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ["passed", "checks_passed", "checks_total", "authorized_optimizer_steps", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

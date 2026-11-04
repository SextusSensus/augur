from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CAMPAIGN_PATH = ROOT / "specs" / "round675_fresh_training_campaign.json"
RUNNER_PATH = ROOT / "train_round675_fresh_campaign.py"
AUTH_ROOT = ROOT / "build-round675-training"
AUTH_DIR = AUTH_ROOT / "authorizations"
MANIFEST_PATH = AUTH_ROOT / "authorization-manifest.json"
OUT_PATH = AUTH_ROOT / "authorization-verification.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    campaign = json.loads(CAMPAIGN_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    checks = {
        "campaign_bound": manifest["campaign_sha256"] == sha(CAMPAIGN_PATH),
        "runner_bound": manifest["runner_sha256"] == sha(RUNNER_PATH),
        "ten_authorizations": manifest["authorization_count"] == len(campaign["runs"]) == 10,
        "exact_step_budget": manifest["authorized_optimizer_steps"] == sum(x["steps"] for x in campaign["runs"]) == 39000,
        "zero_preexecution_state": manifest["runs_started"] == manifest["optimizer_steps_executed"] == manifest["protected_open_count"] == 0 and not (AUTH_ROOT / "runs").exists(),
    }
    ids = []
    for run in campaign["runs"]:
        path = AUTH_DIR / f"{run['id']}.json"
        auth = json.loads(path.read_text(encoding="utf-8"))
        identity_payload = {k: v for k, v in auth.items() if k != "authorization_id"}
        checks[f"{run['id']}_exact"] = auth["run"] == run and auth["campaign_sha256"] == manifest["campaign_sha256"] and auth["runner_sha256"] == manifest["runner_sha256"]
        checks[f"{run['id']}_identity"] = auth["authorization_id"] == canonical(identity_payload)
        checks[f"{run['id']}_one_use_closed"] = auth["one_use"] is True and auth["consumed"] is False and auth["retry_allowed"] is False and auth["protected_open_allowed"] is False and auth["round673_state_import_allowed"] is False
        ids.append(auth["authorization_id"])
    checks["authorization_ids_unique"] = len(ids) == len(set(ids)) == 10
    manifest_payload = {k: v for k, v in manifest.items() if k != "authorization_manifest_id"}
    checks["manifest_identity"] = manifest["authorization_manifest_id"] == canonical(manifest_payload)
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 675,
        "gate": "fresh_training_authorization",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "authorization_manifest_id": manifest["authorization_manifest_id"],
        "authorized_optimizer_steps": manifest["authorized_optimizer_steps"],
        "preexecution_optimizer_steps": 0,
        "protected_open_count": 0,
        "claim_boundary": "Ten one-use run authorizations are valid; no optimizer step, trained model, protected access, capability claim, hardware, or deployment authority exists yet."
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: evidence[k] for k in ["passed", "checks_passed", "checks_total", "authorized_optimizer_steps", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

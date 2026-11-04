from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.external_training_campaign_readiness import AUTH_PHRASE, CampaignError, compile_campaign


def require(value: bool, message: str) -> None:
    if not value:
        raise AssertionError(message)


def main() -> int:
    checks = 0
    template = json.loads((ROOT / "examples/round643_external_campaign/campaign.json").read_text())
    with tempfile.TemporaryDirectory(prefix="wm643-") as td:
        workspace = Path(td)
        template_path = workspace / "campaign.json"
        template_path.write_text(json.dumps(template), encoding="utf-8")
        blocked = compile_campaign(template_path)
        require(not blocked["handoff_ready"] and blocked["status"] == "blocked_before_execution", "template did not block"); checks += 1
        require(len(blocked["blockers"]) >= 5, "template blockers incomplete"); checks += 1
        require(blocked["optimizer_steps"] == blocked["checkpoint_writes"] == blocked["blind_targets_opened"] == 0, "compiler executed lifecycle work"); checks += 1
        require(not blocked["hardware_dispatch_performed"] and not blocked["physical_execution_authorized"], "compiler escalated physical authority"); checks += 1

        payload = b'{"external":"candidate","records":[]}'
        (workspace / "dataset.json").write_bytes(payload)
        ready = copy.deepcopy(template)
        ready.update({"campaign_id": "external-campaign-643", "campaign_owner": "external-company", "independent_evaluation_owner": "independent-lab"})
        ready["dataset"].update({"path": "dataset.json", "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload), "declared_external": True, "license": "owner-declared-license", "provenance_statement": "owner-declared external collection"})
        ready["authorization"].update({"requested_by": "external-company", "accepted_at_utc": "2026-08-19T12:00:00Z", "phrase": AUTH_PHRASE, "permit_optimizer_steps": True, "permit_checkpoint_writes": True, "permit_blind_test": True})
        template_path.write_text(json.dumps(ready), encoding="utf-8")
        accepted = compile_campaign(template_path)
        require(accepted["handoff_ready"] and accepted["status"] == "handoff_ready_unverified", "complete handoff did not become ready"); checks += 1
        require(not accepted["authentic_training_accepted"], "readiness self-accepted authentic training"); checks += 1
        require(accepted["dataset_sha256"] == hashlib.sha256(payload).hexdigest() and accepted["dataset_bytes"] == len(payload), "dataset bytes not bound"); checks += 1
        require(accepted["next_command"] is not None, "ready handoff omitted command"); checks += 1
        require(compile_campaign(template_path)["readiness_receipt_id"] == accepted["readiness_receipt_id"], "receipt not deterministic"); checks += 1

        attacks = []
        for mutate in (
            lambda x: x.update({"round642_seal_identity": "0" * 64}),
            lambda x: x["dataset"].update({"path": "../dataset.json"}),
            lambda x: x["authority"].update({"hardware_dispatch_permitted": True}),
            lambda x: x.update({"unknown": True}),
        ):
            attacked = copy.deepcopy(ready); mutate(attacked); template_path.write_text(json.dumps(attacked), encoding="utf-8")
            try:
                result = compile_campaign(template_path)
                attacks.append(not result["handoff_ready"])
            except CampaignError:
                attacks.append(True)
        require(all(attacks), "structural attack accepted"); checks += 4

        attacked = copy.deepcopy(ready); attacked["independent_evaluation_owner"] = "external-company"; template_path.write_text(json.dumps(attacked), encoding="utf-8")
        require(not compile_campaign(template_path)["handoff_ready"], "same-owner evaluation accepted"); checks += 1
        attacked = copy.deepcopy(ready); attacked["dataset"]["repository_fixture"] = True; template_path.write_text(json.dumps(attacked), encoding="utf-8")
        require(not compile_campaign(template_path)["handoff_ready"], "repository fixture promoted"); checks += 1
        attacked = copy.deepcopy(ready); attacked["dataset"]["sha256"] = "f" * 64; template_path.write_text(json.dumps(attacked), encoding="utf-8")
        require(not compile_campaign(template_path)["handoff_ready"], "dataset substitution accepted"); checks += 1

        evidence = {
            "schema": "worldmodel.round643.external-campaign-readiness-evidence.v1",
            "status": "pass",
            "checks_passed": checks,
            "checks_total": 16,
            "round642_seal_identity": accepted["round642_seal_identity"],
            "readiness_receipt_id": accepted["readiness_receipt_id"],
            "repository_training_executed": False,
            "hardware_dispatch_performed": False,
            "authentic_training_accepted": False,
        }
        require(checks == 16, "check count differs")
        evidence["evidence_identity"] = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        output = ROOT / "data/round-643-external-campaign-readiness-evidence.json"
        output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

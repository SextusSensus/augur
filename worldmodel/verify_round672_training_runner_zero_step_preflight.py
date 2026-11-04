from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

from experiments.round672_training_runner_zero_step_harness import (
    Round672TrainingRunnerPreflightError,
    audit,
)
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
POLICY = ROOT / "specs/round672_gate6_training_runner_zero_step_preflight.json"
CERTIFICATE = ROOT / "data/round-672-training-runner-zero-step-preflight.json"
EVIDENCE = ROOT / "data/round-672-training-runner-zero-step-preflight-evidence.json"


def main() -> int:
    certificate = json.loads(CERTIFICATE.read_text())
    unsigned = dict(certificate)
    receipt = unsigned.pop("runner_preflight_receipt_id")
    replay = audit(ROOT, POLICY)
    checks = [
        {"name":"certificate_receipt","passed":receipt == hashlib.sha256(canonical(unsigned)).hexdigest(),"detail":receipt},
        {"name":"all_runner_checks","passed":certificate["checks_passed"] == certificate["checks_total"] == 19,"detail":"19/19"},
        {"name":"deterministic_replay","passed":replay["runner_preflight_receipt_id"] == receipt,"detail":replay["runner_preflight_receipt_id"]},
        {"name":"runner_source_bound","passed":certificate["runner_source_sha256"] == json.loads(POLICY.read_text())["runner_source"]["sha256"],"detail":certificate["runner_source_sha256"]},
        {"name":"zero_optimizer_state","passed":not certificate["optimizer_constructed"] and certificate["optimizer_steps_completed"] == 0 and not certificate["training_executed"],"detail":0},
        {"name":"no_persisted_probe_checkpoint","passed":not certificate["checkpoint_probe_persisted"],"detail":False},
        {"name":"authority_closed","passed":not certificate["hardware_dispatch_performed"] and not certificate["deployment_approved"] and not certificate["physical_execution_authorized"],"detail":"closed"},
    ]
    mutation = copy.deepcopy(json.loads(POLICY.read_text()))
    mutation["runner_source"]["sha256"] = "0" * 64
    with tempfile.TemporaryDirectory(prefix="round672-runner-policy-mutation-") as td:
        path = Path(td) / "policy.json"
        path.write_bytes(canonical(mutation))
        try:
            audit(ROOT, path)
            rejected = False
        except Round672TrainingRunnerPreflightError:
            rejected = True
    checks.append({"name":"runner_substitution_rejected","passed":rejected,"detail":"source hash mutation"})
    passed = sum(item["passed"] for item in checks)
    evidence = {"schema":"worldmodel.round672.training-runner-zero-step-preflight-evidence.v1","round":672,"gate":6,"status":"pass" if passed == len(checks) else "fail","policy_path":"specs/round672_gate6_training_runner_zero_step_preflight.json","policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"certificate_path":"data/round-672-training-runner-zero-step-preflight.json","certificate_sha256":hashlib.sha256(CERTIFICATE.read_bytes()).hexdigest(),"certificate_receipt_id":receipt,"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False}
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    EVIDENCE.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())

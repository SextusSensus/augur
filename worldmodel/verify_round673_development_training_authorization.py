from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

from src.round673_development_training_execution import (
    Round673TrainingExecutionError,
    execute_run,
)
from src.variable_scene_reasoning_contract import canonical


ROOT = Path(__file__).resolve().parent
AUTHORIZATION = ROOT / "data/round-673-development-training-authorization.json"
EVIDENCE = ROOT / "data/round-673-development-training-authorization-evidence.json"
ROUND672_FAILURE = ROOT / "data/round-672-positive-step-training-failure-evidence.json"
ROUND672_FAILURE_SHA256 = "bae6ee8db299c419914eb572e8f73f85da92c189f4e779da916ee5269cd8f5fd"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    authorization = json.loads(AUTHORIZATION.read_text())
    unsigned = dict(authorization)
    authorization_id = unsigned.pop("authorization_id")
    checks: list[dict[str, object]] = []

    def check(name: str, passed: bool, detail: object) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check(
        "authorization_identity",
        authorization_id == hashlib.sha256(canonical(unsigned)).hexdigest(),
        authorization_id,
    )
    check(
        "schema_status",
        authorization.get("schema") == "worldmodel.round673.development-training-authorization.v1"
        and authorization.get("status") == "authorized-one-use-before-step-one"
        and authorization.get("training_allowed") is True,
        authorization.get("status"),
    )
    for key in ("execution_preflight_evidence", "functional_rollout", "execution_source", "gate5_policy"):
        item = authorization[key]
        check(f"{key}_custody", sha256(ROOT / item["path"]) == item["sha256"], item["sha256"])
    preflight = json.loads((ROOT / authorization["execution_preflight_evidence"]["path"]).read_text())
    check(
        "preflight_identity_status",
        preflight.get("status") == "pass"
        and preflight.get("evidence_identity") == authorization["execution_preflight_evidence"]["evidence_identity"],
        preflight.get("evidence_identity"),
    )
    check(
        "semantics_custody",
        sha256(ROOT / authorization["semantics_policy"]) == authorization["semantics_policy_sha256"],
        authorization["semantics_policy_sha256"],
    )
    check(
        "round672_failure_immutable",
        authorization.get("round672_outputs_immutable") is True
        and authorization.get("round672_state_import_allowed") is False
        and sha256(ROUND672_FAILURE) == ROUND672_FAILURE_SHA256,
        ROUND672_FAILURE_SHA256,
    )

    runs = authorization["runs"]
    check("run_count", len(runs) == 11, len(runs))
    check("total_budget", sum(run["steps"] for run in runs.values()) == authorization["maximum_total_steps"] == 38000, 38000)
    check("unique_seeds", len({run["seed"] for run in runs.values()}) == 11, len({run["seed"] for run in runs.values()}))
    check("primary_budget", sum(run["steps"] for name, run in runs.items() if name.startswith("primary-member")) == 12000, 12000)
    ablations = {"state-only", "one-step-only", "no-body-adapter", "no-task-adapter", "no-relations"}
    check("ablation_budget", sum(run["steps"] for name, run in runs.items() if name in ablations) == 20000, 20000)
    check("specialist_budget", sum(run["steps"] for name, run in runs.items() if name.startswith("specialist-")) == 6000, 6000)
    check(
        "specialist_source_isolation",
        [runs[f"specialist-{name}"]["source_index"] for name in ("aloha", "droid", "panda")] == [0, 1, 2],
        [0, 1, 2],
    )
    outputs = [run["output"] for run in runs.values()]
    check(
        "fixed_unique_outputs",
        authorization.get("run_outputs_fixed") is True
        and len(set(outputs)) == 11
        and all(path.startswith("data/round673-development-training/") for path in outputs),
        len(set(outputs)),
    )
    check("outputs_absent", not any((ROOT / path).exists() for path in outputs), "absent")
    registry = ROOT / authorization["central_one_use_registry"]
    check("registry_absent", not registry.exists(), "absent")
    check(
        "zero_consumption",
        authorization.get("authorization_consumptions") == 0
        and authorization.get("optimizer_steps_completed") == 0
        and authorization.get("training_executed") is False,
        0,
    )
    check(
        "positive_step_policy",
        authorization.get("retry_after_positive_step_forbidden") is True
        and authorization.get("planned_boundary_resume_only") is True
        and authorization.get("terminal_checkpoint_required") is True,
        "fail-closed",
    )
    check(
        "protected_closed",
        authorization.get("external_seed_committed") is False
        and authorization.get("targets_created") is False
        and authorization.get("targets_opened") is False
        and authorization.get("protected_roles_allowed") == [],
        "closed",
    )
    check(
        "authority_closed",
        authorization.get("hardware_dispatch_performed") is False
        and authorization.get("deployment_approved") is False
        and authorization.get("physical_execution_authorized") is False,
        "closed",
    )

    with tempfile.TemporaryDirectory(prefix="round673-alternate-output-") as temporary:
        try:
            execute_run(ROOT, AUTHORIZATION, "primary-member-1", Path(temporary) / "alternate")
            rejected = False
        except Round673TrainingExecutionError:
            rejected = True
    check("alternate_output_rejected", rejected, "before consumption")
    check("alternate_probe_no_consumption", not registry.exists(), "absent")
    check("alternate_probe_no_authorized_output", not (ROOT / runs["primary-member-1"]["output"]).exists(), "absent")

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round673.development-training-authorization-evidence.v1",
        "round": 673,
        "gate": 5,
        "status": "pass" if passed == len(checks) else "fail",
        "authorization_path": "data/round-673-development-training-authorization.json",
        "authorization_sha256": sha256(AUTHORIZATION),
        "authorization_id": authorization_id,
        "checks_passed": passed,
        "checks_total": len(checks),
        "checks": checks,
        "authorized_runs": 11,
        "authorized_optimizer_steps": 38000,
        "authorization_consumptions": 0,
        "optimizer_steps_completed": 0,
        "training_executed": False,
        "progress_change_allowed": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    EVIDENCE.write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2))
    return 0 if evidence["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())

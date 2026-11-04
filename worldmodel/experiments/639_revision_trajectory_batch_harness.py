#!/usr/bin/env python3
"""Gate-2 recurrent factual/counterfactual trajectory batch audit."""

from __future__ import annotations
import argparse, copy, hashlib, json, shutil, sys, tempfile
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.body_conditioned_revision_trajectory_batch import (
    build_revision_batch,
    inspect_revision_batch,
    validate_batch,
)
from src.contracts import ContractValidationError

SOURCE = ROOT / "examples/round639_revision_batch/batch.json"
OBJECTIVE_PACKAGE = ROOT / "packages/round-639-failure-directed-revision-objective"
OBJECTIVE_SOURCE = ROOT / "examples/round639_revision_objective/objective.json"
PACKAGE = ROOT / "packages/round-639-revision-trajectory-batch"
EVIDENCE = {
    "seal": ROOT / "data/round-638-packaging-regression-seal-evidence.json",
    "verdict": ROOT / "data/round-638-lifecycle-subgroup-verdict-evidence.json",
    "long_horizon": ROOT / "data/round-638-long-horizon-metrics-evidence.json",
    "uncertainty": ROOT / "data/round-638-uncertainty-calibration-evidence.json",
    "counterfactual": ROOT
    / "data/round-638-counterfactual-effect-metrics-evidence.json",
}


def refused(fn: Callable[[], Any]) -> bool:
    try:
        fn()
    except (ContractValidationError, ValueError, KeyError, TypeError):
        return True
    return False


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    current = inspect_revision_batch(
        PACKAGE, SOURCE, OBJECTIVE_PACKAGE, OBJECTIVE_SOURCE, EVIDENCE
    )
    batch = current["batch"]
    raw = json.loads(SOURCE.read_text())
    controls = {}
    mutations = {}
    value = copy.deepcopy(raw)
    value["revision_objective_id"] = "0" * 64
    mutations["objective_substitution_refused"] = value
    value = copy.deepcopy(raw)
    value["lifecycle_role"] = "test"
    mutations["evaluation_role_refused"] = value
    value = copy.deepcopy(raw)
    value["causal_groups"][0]["causal_group_id"] = "round638-arm-contact-cal-a"
    mutations["round638_case_reuse_refused"] = value
    value = copy.deepcopy(raw)
    value["units"]["position"] = "cm"
    mutations["unit_substitution_refused"] = value
    value = copy.deepcopy(raw)
    value["horizon_steps"] = [1, 8]
    mutations["horizon_omission_refused"] = value
    value = copy.deepcopy(raw)
    value["causal_groups"][0]["history_valid"].pop()
    mutations["history_mask_mismatch_refused"] = value
    value = copy.deepcopy(raw)
    value["causal_groups"][0]["branches"].pop()
    mutations["incomplete_causal_pair_refused"] = value
    value = copy.deepcopy(raw)
    value["causal_groups"][0]["branches"][0]["actions"].pop()
    mutations["action_horizon_mismatch_refused"] = value
    value = copy.deepcopy(raw)
    value["causal_groups"][0]["branches"][0]["target_valid"] = [True, True]
    mutations["target_mask_mismatch_refused"] = value
    value = copy.deepcopy(raw)
    value["causal_groups"][0]["branches"][0]["targets"][0][4] = 0.5
    mutations["event_domain_refused"] = value
    value = copy.deepcopy(raw)
    value["authority"]["round638_evaluation_data_permitted"] = True
    mutations["evaluation_leakage_authority_refused"] = value
    for name, value in mutations.items():
        controls[name] = refused(
            lambda value=value: validate_batch(
                value, OBJECTIVE_PACKAGE, OBJECTIVE_SOURCE, EVIDENCE
            )
        )
    with tempfile.TemporaryDirectory(
        dir=ROOT, prefix="round639-revision-batch-"
    ) as directory:
        temp = Path(directory)
        first = temp / "first"
        second = temp / "second"
        build_revision_batch(
            SOURCE, OBJECTIVE_PACKAGE, OBJECTIVE_SOURCE, EVIDENCE, first
        )
        build_revision_batch(
            SOURCE, OBJECTIVE_PACKAGE, OBJECTIVE_SOURCE, EVIDENCE, second
        )
        names = sorted(x.relative_to(first) for x in first.rglob("*") if x.is_file())
        deterministic = all(
            (first / n).read_bytes()
            == (second / n).read_bytes()
            == (PACKAGE / n).read_bytes()
            for n in names
        )
        for key, file in (
            ("batch_tamper_refused", "revision_batch.json"),
            ("manifest_tamper_refused", "artifact_manifest.json"),
        ):
            damaged = temp / key
            shutil.copytree(PACKAGE, damaged)
            (damaged / file).write_bytes(b"bad")
            controls[key] = refused(
                lambda damaged=damaged: inspect_revision_batch(
                    damaged, SOURCE, OBJECTIVE_PACKAGE, OBJECTIVE_SOURCE, EVIDENCE
                )
            )
        relocated = temp / "deep/relocated"
        relocated.parent.mkdir(parents=True)
        shutil.copytree(PACKAGE, relocated)
        controls["relocation_verified"] = (
            inspect_revision_batch(
                relocated, SOURCE, OBJECTIVE_PACKAGE, OBJECTIVE_SOURCE, EVIDENCE
            )["batch"]
            == batch
        )
    checks = {
        "exact_revision_objective_lineage": batch["revision_objective_id"]
        == "ff32e2c6188ced87fa133ccf068a41e42d4d3043ce06132d99f64e6b37c4e0c4",
        "development_training_role_not_evaluation": batch["lifecycle_role"]
        == "development_training_fixture"
        and batch["evaluation_rows_consumed"] == 0,
        "two_complete_causal_groups": batch["causal_group_count"] == 2
        and batch["branch_count"] == 4,
        "arm_mobile_contact_obstacle_coverage": {
            g["embodiment_id"] for g in batch["causal_groups"]
        }
        == {"reference-arm-v1", "reference-mobile-v1"}
        and {g["regime"] for g in batch["causal_groups"]} == {"contact", "obstacle"},
        "shared_history_per_causal_pair": all(
            len(g["history"]) == len(g["history_valid"]) and len(g["branches"]) == 2
            for g in batch["causal_groups"]
        ),
        "exact_eight_step_action_sequences": batch["action_step_count"] == 32,
        "exact_horizon_1_4_8_targets": batch["horizon_steps"] == [1, 4, 8]
        and batch["trajectory_target_count"] == 12,
        "typed_state_action_event_domains": batch["state_components"][-2:]
        == ["contact_state", "constraint_state"]
        and batch["action_width"] == 3,
        "objective_role_and_evaluation_reuse_attacks_refused": all(
            controls[k]
            for k in (
                "objective_substitution_refused",
                "evaluation_role_refused",
                "round638_case_reuse_refused",
            )
        ),
        "unit_horizon_and_history_attacks_refused": all(
            controls[k]
            for k in (
                "unit_substitution_refused",
                "horizon_omission_refused",
                "history_mask_mismatch_refused",
            )
        ),
        "causal_action_target_attacks_refused": all(
            controls[k]
            for k in (
                "incomplete_causal_pair_refused",
                "action_horizon_mismatch_refused",
                "target_mask_mismatch_refused",
                "event_domain_refused",
            )
        ),
        "evaluation_leakage_authority_refused": controls[
            "evaluation_leakage_authority_refused"
        ],
        "package_tampering_refused": controls["batch_tamper_refused"]
        and controls["manifest_tamper_refused"],
        "byte_deterministic_and_relocatable": deterministic
        and controls["relocation_verified"],
        "zero_round638_cases_and_training_steps": batch["round638_case_ids_consumed"]
        == 0
        and batch["optimizer_steps"] == 0
        and not batch["actual_training_executed"],
        "no_hardware_deployment_or_actuation_authority": not any(
            batch["authority"][k]
            for k in (
                "hardware_dispatch_permitted",
                "deployment_approved",
                "physical_execution_authorized",
            )
        ),
    }
    checks = {k: bool(v) for k, v in checks.items()}
    if not all(checks.values()):
        raise AssertionError({k: v for k, v in checks.items() if not v})
    result = {
        "schema": "worldmodel.round639.revision-trajectory-batch-evidence.v1",
        "status": "pass",
        "seal_gate": 2,
        "seal_gate_closed": True,
        "revision_batch_id": batch["revision_batch_id"],
        "revision_objective_id": batch["revision_objective_id"],
        "causal_group_count": 2,
        "branch_count": 4,
        "trajectory_target_count": 12,
        "action_step_count": 32,
        "controls": controls,
        "checks": checks,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "round638_case_ids_consumed": 0,
        "evaluation_rows_consumed": 0,
        "actual_training_executed": False,
        "optimizer_steps": 0,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["evidence_identity"] = hashlib.sha256(
        json.dumps(
            result, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
    ).hexdigest()
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if a.output:
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(text)
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

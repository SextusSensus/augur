from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
POLICY_PATH = ROOT / "specs" / "round676_hdf5_train_only_audit.json"
ROLES_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
ROLE_VERIFY_PATH = ROOT / "build-round676-source" / "round676-fresh-role-verification.json"
ROUND675_ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
AUDITOR_PATH = ROOT / "audit_round676_hdf5_train_only.py"
AUDIT_OUTPUT_PATH = ROOT / "build-round676-source" / "round676-hdf5-train-only-audit.json"
OUT_PATH = ROOT / "build-round676-source" / "round676-hdf5-train-only-preflight.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists() or AUDIT_OUTPUT_PATH.exists():
        raise FileExistsError("HDF5 train-only preflight requires unopened audit state")
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLES_PATH.read_text(encoding="utf-8"))
    role_verify = json.loads(ROLE_VERIFY_PATH.read_text(encoding="utf-8"))
    old = json.loads(ROUND675_ROLES_PATH.read_text(encoding="utf-8"))
    source = AUDITOR_PATH.read_text(encoding="utf-8")
    new_train = {task: {int(row["episode_id"]) for row in rows["development_train"]} for task, rows in roles["assignments"].items()}
    new_protected = {task: {int(row["episode_id"]) for role, values in rows.items() if role != "development_train" for row in values} for task, rows in roles["assignments"].items()}
    old_all = {task: {int(row["episode_id"]) for values in rows.values() for row in values} for task, rows in old["assignments"].items()}
    checks = {
        "role_verification_exact": role_verify["passed"] is True and role_verify["evidence_id"] == policy["role_verification_evidence_id"],
        "role_commitment_exact": roles["role_commitment_id"] == policy["role_commitment_id"],
        "exact_120_train_ids": sum(len(values) for values in new_train.values()) == 120,
        "exact_120_new_protected_ids": sum(len(values) for values in new_protected.values()) == 120,
        "new_roles_disjoint": all(not new_train[task] & new_protected[task] for task in new_train),
        "old_roles_disjoint": all(not new_train[task] & old_all[task] for task in new_train),
        "episode_zero_disjoint": all(0 not in values for values in new_train.values()),
        "only_train_authorized": policy["authorized_value_role"] == "development_train" and policy["authorized_value_episode_count_total"] == 120,
        "all_prior_and_new_protected_forbidden": policy["all_round675_assigned_episode_groups_forbidden"] is True and len(policy["forbidden_round676_value_roles"]) == 4,
        "native_first_order": policy["native_commitment_order"][0] == "hash complete HDF5 bytes" and "read native arrays" in policy["native_commitment_order"],
        "no_cast_or_derived_data": all(policy[key] is True for key in ["working_cast_forbidden", "tensorization_forbidden", "normalization_forbidden", "negative_candidate_construction_forbidden"]),
        "no_execution_authority": all(policy[key] is True for key in ["training_forbidden", "calibration_forbidden", "protected_evaluation_forbidden"]),
        "auditor_exact_loader_scope": 'roles["assignments"][task]["development_train"]' in source,
        "auditor_forbidden_union": "round676_protected | round675_all | {0}" in source,
        "audit_output_absent": not AUDIT_OUTPUT_PATH.exists(),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "hdf5_train_only_pre_value_preflight",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "policy_sha256": hashlib.sha256(POLICY_PATH.read_bytes()).hexdigest(),
        "auditor_sha256": hashlib.sha256(AUDITOR_PATH.read_bytes()).hexdigest(),
        "authorized_group_count": 120,
        "hdf5_group_open_count": 0,
        "claim_boundary": "Pre-value scope verification only; no Round 676 HDF5 group, tensor, normalization, candidate, model, threshold, or protected value has opened.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "authorized_group_count", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

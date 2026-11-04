from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round676_action_causal_discrimination.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
ROUND675_ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
FAILED_AUDIT_PATH = ROOT / "build-round675-evaluation" / "round676-preregistration-audit.json"
AUDIT_PATH = ROOT / "build-round675-evaluation" / "round676-preregistration-audit-attempt-2.json"
COMMITMENT_PATH = ROOT / "build-round676-source" / "round676-fresh-role-commitment.json"
OUT_PATH = ROOT / "build-round676-source" / "round676-fresh-role-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def rank_hash(salt: str, task: str, episode: int) -> str:
    return hashlib.sha256(salt.encode() + b"\x00" + task.encode() + b"\x00" + str(episode).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("Round 676 role verification is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    old = json.loads(ROUND675_ROLES_PATH.read_text(encoding="utf-8"))
    failed_audit = json.loads(FAILED_AUDIT_PATH.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    commitment = json.loads(COMMITMENT_PATH.read_text(encoding="utf-8"))
    payload = {key: value for key, value in commitment.items() if key != "role_commitment_id"}
    salt = spec["fresh_role_assignment"]["salt"]
    counts = spec["fresh_role_assignment"]["per_task_counts"]
    recomputed, disjoint_checks, inventory_checks, exclusion_checks, rank_checks = {}, [], [], [], []
    for task, files in family["task_files"].items():
        metadata_path = ROOT / files["metadata"]
        raw = metadata_path.read_bytes()
        metadata = json.loads(raw)
        ids = [int(row["episode_id"]) for row in metadata["episodes"]]
        prior = {int(row["episode_id"]) for rows in old["assignments"][task].values() for row in rows}
        excluded = prior | {0}
        eligible = [episode for episode in ids if episode not in excluded]
        ranked = sorted(eligible, key=lambda episode: (rank_hash(salt, task, episode), str(episode)))
        cursor = 0
        recomputed[task] = {}
        for role, count in counts.items():
            recomputed[task][role] = ranked[cursor : cursor + count]
            observed = commitment["assignments"][task][role]
            rank_checks.append(
                [row["episode_id"] for row in observed] == recomputed[task][role]
                and [row["eligible_rank"] for row in observed] == list(range(cursor, cursor + count))
                and all(row["rank_sha256"] == rank_hash(salt, task, row["episode_id"]) for row in observed)
            )
            cursor += count
        assigned = [episode for rows in recomputed[task].values() for episode in rows]
        disjoint_checks.append(len(assigned) == len(set(assigned)) == 80 and not set(assigned) & prior and 0 not in assigned)
        inventory = commitment["inventories"][task]
        inventory_checks.append(
            inventory["metadata_sha256"] == hashlib.sha256(raw).hexdigest()
            and inventory["declared_episode_count"] == len(ids) == 1000
            and inventory["eligible_episode_count"] == len(eligible) == 959
            and inventory["eligible_episode_id_set_sha256"] == canonical(sorted(eligible))
        )
        exclusion = commitment["exclusions"][task]
        exclusion_checks.append(
            exclusion["round675_episode_count"] == len(prior) == 40
            and exclusion["episode_zero_excluded"] is True
            and exclusion["excluded_episode_count"] == len(excluded) == 41
            and exclusion["excluded_episode_id_set_sha256"] == canonical(sorted(excluded))
        )
    all_assigned = [(task, role, row["episode_id"]) for task, roles in commitment["assignments"].items() for role, rows in roles.items() for row in rows]
    checks = {
        "corrected_preregistration_audit_passed": audit["passed"] is True and audit["checks_passed"] == audit["checks_total"] == 19,
        "failed_audit_preserved": failed_audit["passed"] is False and audit["supersedes_failed_audit_evidence_id"] == failed_audit["evidence_id"],
        "spec_hash_exact": commitment["spec_sha256"] == audit["spec_sha256"] == sha(SPEC_PATH),
        "family_hash_exact": commitment["family_sha256"] == sha(FAMILY_PATH),
        "commitment_identity_exact": commitment["role_commitment_id"] == canonical(payload),
        "source_inventories_exact": all(inventory_checks),
        "round675_exclusions_exact": all(exclusion_checks),
        "ranking_recomputed_exact": all(rank_checks),
        "roles_disjoint_and_fresh_per_task": all(disjoint_checks),
        "counts_exact": all({role: len(rows) for role, rows in roles.items()} == counts for roles in commitment["assignments"].values()),
        "total_240_unique_task_role_keys": commitment["assigned_episode_count"] == len(all_assigned) == len(set(all_assigned)) == 240,
        "zero_round675_overlap": commitment["round675_overlap_count"] == 0,
        "assignment_inputs_exact": commitment["assignment_input_fields"] == ["env_id", "episode_id"],
        "zero_value_access": commitment["hdf5_opened"] is False and commitment["new_episode_values_opened"] is False and commitment["reward_success_terminal_or_outcome_fields_used"] is False,
        "zero_execution": commitment["training_started"] is False and commitment["calibration_started"] is False and commitment["protected_evaluation_started"] is False,
        "claim_boundary_noncapability": all(term in commitment["claim_boundary"].lower() for term in ["no hdf5 values", "training", "physical authority"]),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "fresh_role_commitment_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "role_commitment_id": commitment["role_commitment_id"],
        "assigned_episode_count": commitment["assigned_episode_count"],
        "round675_overlap_count": 0,
        "hdf5_opened": False,
        "new_episode_values_opened": False,
        "claim_boundary": "Fresh outcome-blind role identities are verified; HDF5 values, training, calibration, protected evaluation, capability, and product progress remain unopened.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "role_commitment_id", "assigned_episode_count", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

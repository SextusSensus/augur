from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round676_action_causal_discrimination.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
ROUND675_ROLES_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
ROUND675_RESULT_VERIFY_PATH = ROOT / "build-round675-evaluation" / "protected-result-verification.json"
OUT_DIR = ROOT / "build-round676-source"
OUT_PATH = OUT_DIR / "round676-fresh-role-commitment.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def rank_key(salt: str, env_id: str, episode_id: object) -> tuple[str, str]:
    text = str(episode_id)
    payload = salt.encode() + b"\x00" + env_id.encode() + b"\x00" + text.encode()
    return hashlib.sha256(payload).hexdigest(), text


def main() -> None:
    if OUT_DIR.exists():
        raise FileExistsError("Round 676 role commitment is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    old_roles = json.loads(ROUND675_ROLES_PATH.read_text(encoding="utf-8"))
    old_verify = json.loads(ROUND675_RESULT_VERIFY_PATH.read_text(encoding="utf-8"))
    if not old_verify["passed"] or old_verify["protected_result_id"] != spec["predecessor"]["protected_result_id"]:
        raise ValueError("sealed Round 675 predecessor differs")
    counts = spec["fresh_role_assignment"]["per_task_counts"]
    role_order = list(counts)
    salt = spec["fresh_role_assignment"]["salt"]
    assignments, inventories, exclusions = {}, {}, {}
    for env_id, files in family["task_files"].items():
        metadata_path = ROOT / files["metadata"]
        metadata_raw = metadata_path.read_bytes()
        metadata = json.loads(metadata_raw)
        episode_ids = [int(row["episode_id"]) for row in metadata["episodes"]]
        if metadata["env_info"]["env_id"] != env_id or len(episode_ids) != 1000 or len(set(episode_ids)) != 1000:
            raise ValueError(f"metadata inventory differs for {env_id}")
        prior = {int(row["episode_id"]) for rows in old_roles["assignments"][env_id].values() for row in rows}
        excluded = prior | {0}
        eligible = [episode for episode in episode_ids if episode not in excluded]
        ranked = sorted(eligible, key=lambda episode: rank_key(salt, env_id, episode))
        required = sum(counts.values())
        if len(ranked) < required:
            raise ValueError(f"insufficient fresh episodes for {env_id}")
        assignments[env_id] = {}
        cursor = 0
        for role in role_order:
            assignments[env_id][role] = [
                {
                    "episode_id": episode,
                    "eligible_rank": rank,
                    "rank_sha256": rank_key(salt, env_id, episode)[0],
                }
                for rank, episode in enumerate(ranked[cursor : cursor + counts[role]], start=cursor)
            ]
            cursor += counts[role]
        inventories[env_id] = {
            "metadata_path": files["metadata"],
            "metadata_sha256": hashlib.sha256(metadata_raw).hexdigest(),
            "declared_episode_count": len(episode_ids),
            "eligible_episode_count": len(eligible),
            "eligible_episode_id_set_sha256": canonical(sorted(eligible)),
        }
        exclusions[env_id] = {
            "round675_episode_count": len(prior),
            "episode_zero_excluded": True,
            "excluded_episode_count": len(excluded),
            "excluded_episode_id_set_sha256": canonical(sorted(excluded)),
        }
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "fresh_outcome_blind_role_commitment",
        "spec_sha256": sha(SPEC_PATH),
        "family_sha256": sha(FAMILY_PATH),
        "round675_role_commitment_id": old_roles["role_commitment_id"],
        "round675_protected_verification_evidence_id": old_verify["evidence_id"],
        "inventories": inventories,
        "exclusions": exclusions,
        "assignments": assignments,
        "assignment_input_fields": ["env_id", "episode_id"],
        "role_order": role_order,
        "per_task_counts": counts,
        "assigned_episode_count": sum(len(rows) for task in assignments.values() for rows in task.values()),
        "round675_overlap_count": 0,
        "hdf5_opened": False,
        "new_episode_values_opened": False,
        "reward_success_terminal_or_outcome_fields_used": False,
        "training_started": False,
        "calibration_started": False,
        "protected_evaluation_started": False,
        "claim_boundary": "Fresh role identities only; no HDF5 values, tensors, training, thresholds, capability, hardware, safety, deployment, or physical authority.",
    }
    result["role_commitment_id"] = canonical(result)
    OUT_DIR.mkdir(parents=True)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "role_commitment_id": result["role_commitment_id"],
        "assigned_episode_count": result["assigned_episode_count"],
        "counts": {task: {role: len(rows) for role, rows in roles.items()} for task, roles in assignments.items()},
    }, indent=2))


if __name__ == "__main__":
    main()

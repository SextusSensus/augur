from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASE_SPEC = json.loads((ROOT / "specs" / "round675_fresh_source_selection.json").read_text(encoding="utf-8"))
FAMILY_SPEC_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
FAMILY_SPEC = json.loads(FAMILY_SPEC_PATH.read_text(encoding="utf-8"))
OUT_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"


def digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def rank_key(env_id: str, episode_id: object) -> tuple[str, str]:
    episode_text = str(episode_id)
    salt = BASE_SPEC["role_assignment"]["salt"]
    payload = salt.encode() + b"\x00" + env_id.encode() + b"\x00" + episode_text.encode()
    return hashlib.sha256(payload).hexdigest(), episode_text


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("role commitment is immutable and already exists")
    ranges = BASE_SPEC["role_assignment"]["per_task_rank_ranges"]
    assignments: dict[str, dict[str, list[dict[str, object]]]] = {}
    inventories = {}
    for env_id, files in FAMILY_SPEC["task_files"].items():
        metadata_path = ROOT / files["metadata"]
        metadata_raw = metadata_path.read_bytes()
        metadata = json.loads(metadata_raw)
        if metadata["env_info"]["env_id"] != env_id:
            raise ValueError(f"environment mismatch for {env_id}")
        # Only episode_id crosses this boundary into assignment logic.
        episode_ids = [episode["episode_id"] for episode in metadata["episodes"]]
        if len(episode_ids) != files["declared_episode_count"] or len(set(map(str, episode_ids))) != len(episode_ids):
            raise ValueError(f"episode inventory mismatch for {env_id}")
        ranked = sorted(episode_ids, key=lambda episode_id: rank_key(env_id, episode_id))
        if len(ranked) < 40:
            raise ValueError(f"insufficient episodes for {env_id}")
        assignments[env_id] = {}
        for role, (start, end) in ranges.items():
            assignments[env_id][role] = [
                {"episode_id": episode_id, "rank": rank, "rank_sha256": rank_key(env_id, episode_id)[0]}
                for rank, episode_id in enumerate(ranked[start : end + 1], start=start)
            ]
        inventories[env_id] = {
            "metadata_sha256": hashlib.sha256(metadata_raw).hexdigest(),
            "episode_count": len(episode_ids),
            "episode_id_set_sha256": digest(sorted(map(str, episode_ids))),
        }
    result = {
        "schema_version": 1,
        "round": 675,
        "base_spec_sha256": hashlib.sha256((ROOT / "specs" / "round675_fresh_source_selection.json").read_bytes()).hexdigest(),
        "family_spec_sha256": hashlib.sha256(FAMILY_SPEC_PATH.read_bytes()).hexdigest(),
        "inventories": inventories,
        "assignments": assignments,
        "assignment_input_fields": ["env_id", "episode_id"],
        "hdf5_opened": False,
        "training_started": False,
        "calibration_or_test_targets_opened": False,
    }
    result["role_commitment_id"] = digest(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"role_commitment_id": result["role_commitment_id"], "counts": {task: {role: len(rows) for role, rows in roles.items()} for task, roles in assignments.items()}}, indent=2))


if __name__ == "__main__":
    main()

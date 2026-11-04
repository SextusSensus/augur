from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASE_PATH = ROOT / "specs" / "round675_fresh_source_selection.json"
FAMILY_PATH = ROOT / "specs" / "round675_materialized_source_family.json"
ROLE_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment.json"
MATERIAL_PATH = ROOT / "build-round675-source" / "round675-source-materialization.json"
OUT_PATH = ROOT / "build-round675-source" / "round675-fresh-role-commitment-verification.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def key(salt: str, env_id: str, episode_id: object) -> str:
    return hashlib.sha256(salt.encode() + b"\x00" + env_id.encode() + b"\x00" + str(episode_id).encode()).hexdigest()


def main() -> None:
    base = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    family = json.loads(FAMILY_PATH.read_text(encoding="utf-8"))
    roles = json.loads(ROLE_PATH.read_text(encoding="utf-8"))
    material = json.loads(MATERIAL_PATH.read_text(encoding="utf-8"))
    salt = base["role_assignment"]["salt"]
    ranges = base["role_assignment"]["per_task_rank_ranges"]
    checks: dict[str, bool] = {
        "materialization_commit_matches": material["dataset_commit"] == base["source"]["dataset_commit"],
        "freeze_evidence_matches": material["freeze_evidence_id"] == family["freeze_evidence_id"],
        "base_spec_bound": roles["base_spec_sha256"] == file_hash(BASE_PATH),
        "family_spec_bound": roles["family_spec_sha256"] == file_hash(FAMILY_PATH),
        "input_allowlist_exact": roles["assignment_input_fields"] == ["env_id", "episode_id"],
        "hdf5_closed_at_assignment": roles["hdf5_opened"] is False,
        "training_not_started": roles["training_started"] is False,
        "protected_targets_closed": roles["calibration_or_test_targets_opened"] is False,
    }
    all_selected: set[tuple[str, str]] = set()
    for env_id, paths in family["task_files"].items():
        metadata_bytes = (ROOT / paths["metadata"]).read_bytes()
        metadata = json.loads(metadata_bytes)
        episode_ids = [episode["episode_id"] for episode in metadata["episodes"]]
        ranked = sorted(episode_ids, key=lambda episode_id: (key(salt, env_id, episode_id), str(episode_id)))
        checks[f"{env_id}_metadata_hash"] = roles["inventories"][env_id]["metadata_sha256"] == hashlib.sha256(metadata_bytes).hexdigest()
        checks[f"{env_id}_inventory_1000"] = len(episode_ids) == 1000 == paths["declared_episode_count"]
        selected_for_task = []
        for role, (start, end) in ranges.items():
            actual = roles["assignments"][env_id][role]
            expected_ids = ranked[start : end + 1]
            checks[f"{env_id}_{role}_exact"] = [x["episode_id"] for x in actual] == expected_ids and [x["rank"] for x in actual] == list(range(start, end + 1)) and all(x["rank_sha256"] == key(salt, env_id, x["episode_id"]) for x in actual)
            selected_for_task.extend(map(str, expected_ids))
            all_selected.update((env_id, str(x)) for x in expected_ids)
        checks[f"{env_id}_roles_disjoint"] = len(selected_for_task) == 40 and len(set(selected_for_task)) == 40
        checks[f"{env_id}_h5_present_nonempty"] = (ROOT / paths["h5"]).stat().st_size > 0
    checks["all_120_task_episode_keys_unique"] = len(all_selected) == 120
    payload_without_id = {k: v for k, v in roles.items() if k != "role_commitment_id"}
    checks["role_commitment_identity"] = roles["role_commitment_id"] == canonical(payload_without_id)
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "materialized_source_and_role_commitment",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "role_commitment_id": roles["role_commitment_id"],
        "claim_boundary": "Roles are committed from metadata identifiers only; HDF5 arrays, training, calibration, and evaluation remain unopened."
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round675_fresh_source_selection.json"
OUT_DIR = ROOT / "build-round675-source"
OUT_PATH = OUT_DIR / "round675-fresh-source-freeze-audit.json"


def canonical_sha256(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    tasks = spec["tasks"]
    ranges = spec["role_assignment"]["per_task_rank_ranges"]
    flattened: list[int] = []
    for start, end in ranges.values():
        flattened.extend(range(start, end + 1))

    candidate_value_paths = [
        ROOT / "demos",
        ROOT / "data" / "round675-maniskill",
        ROOT / "build-round675-source" / "downloaded-trajectories",
    ]
    checks = {
        "round_is_675": spec["round"] == 675,
        "frozen_before_download": spec["status"] == "frozen_before_source_download_or_value_access",
        "predecessor_failure_bound": spec["predecessor_failure_evidence_id"] == "716edeec52eeb4d56fc05de17acfe91950da6b80273e0cfe42e28597c2553466",
        "release_commit_pinned": spec["source"]["release"] == "v3.0.1" and len(spec["source"]["git_commit"]) == 40,
        "dataset_commit_pinned": len(spec["source"]["dataset_commit"]) == 40 and spec["source"]["dataset_commit"] in spec["immutable_download_url_template"] and "/resolve/main/" not in spec["immutable_download_url_template"],
        "nonvisual_only": spec["source"]["visual_inputs_forbidden"] is True,
        "three_distinct_tasks": len(tasks) == 3 and len({x["env_id"] for x in tasks}) == 3,
        "three_distinct_regimes": len({x["regime"] for x in tasks}) == 3,
        "forty_required_each": all(x["required_eligible_episodes"] == 40 for x in tasks),
        "roles_cover_exactly_0_to_39": sorted(flattened) == list(range(40)),
        "roles_are_disjoint": len(flattened) == len(set(flattened)),
        "outcomes_forbidden_for_assignment": spec["eligibility"]["forbid_reward_success_fail_for_role_assignment"] is True and spec["role_assignment"]["assignment_may_use_targets_or_outcomes"] is False,
        "t_plus_one_required": spec["eligibility"]["require_t_plus_one_states"] is True,
        "native_dtype_before_cast": spec["custody"]["native_dtype_hashed_before_cast"] is True and spec["custody"]["working_tensor_cast_occurs_only_after_commitment_match"] is True,
        "old_initialization_forbidden": spec["custody"]["round673_checkpoints_initialization_forbidden"] is True,
        "one_use_zero_retry": spec["custody"]["single_use_calibration"] is True and spec["custody"]["zero_retry"] is True,
        "no_candidate_values_present": not any(path.exists() for path in candidate_value_paths),
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 675,
        "gate": "fresh_source_prevalue_freeze",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "spec_sha256": hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest(),
        "canonical_spec_id": canonical_sha256(spec),
        "candidate_value_paths_absent": [str(p.relative_to(ROOT)) for p in candidate_value_paths],
        "claim_boundary": "Source and roles are frozen; no trajectory value, training, evaluation, hardware, deployment, or physical authority claim is made."
    }
    evidence["evidence_id"] = canonical_sha256(evidence)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import PROVIDERS, TASKS
from src.round678_protected_comparison_custody import (
    Round678CustodyError,
    canonical_id,
    freeze_four_system_choices,
    sha256,
    validate_fresh_input_package,
)


ROOT = Path(__file__).resolve().parent
MODULE = ROOT / "src/round678_protected_comparison_custody.py"
CAMPAIGN = ROOT / "specs/round678_protected_comparison_campaign.json"
OUT = ROOT / "build-round678-comparison/protected-comparison-custody-preflight.json"


def rejected(callable_) -> bool:
    try:
        callable_()
    except Round678CustodyError:
        return True
    return False


def request_arrays(task: str, episode: int) -> dict[str, np.ndarray]:
    return {
        "state": np.full((4, 31), episode / 1000.0, dtype=np.float32),
        "node_feature_mask": np.ones((4, 31), dtype=np.bool_),
        "edge_index": np.zeros((2, 12), dtype=np.int64),
        "edge_features": np.zeros((12, 6), dtype=np.float32),
        "previous_action": np.zeros(8, dtype=np.float32),
        "candidate_actions": np.arange(64, dtype=np.float32).reshape(8, 8) / 64.0,
        "task_geometry": np.zeros(6, dtype=np.float32),
        "task_geometry_mask": np.ones(6, dtype=np.bool_),
        "task_id": np.asarray(task),
        "embodiment_id": np.asarray(0, dtype=np.int64),
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="round678-custody-preflight-") as tmp:
        root = Path(tmp)
        episodes = []
        for task_index, task in enumerate(TASKS):
            for local_index in range(30):
                episode = task_index * 30 + local_index
                path = root / f"request-{episode:03d}.npz"
                np.savez(path, **request_arrays(task, episode))
                episodes.append({
                    "episode_identity": f"round678-{task_index}-{local_index}",
                    "task_id": task,
                    "reset_identity": f"seed-{678000 + episode}",
                    "request_path": path.name,
                    "request_sha256": sha256(path),
                })
        manifest = {
            "schema": "worldmodel.round678.fresh-comparison-inputs.v1",
            "round": 678,
            "role": "protected_comparison",
            "source_revision": "synthetic-preflight-only",
            "source_revision_sha256": hashlib.sha256(b"synthetic-preflight-only").hexdigest(),
            "round676_overlap_count": 0,
            "episode_count": len(episodes),
            "episodes": episodes,
        }
        custody = validate_fresh_input_package(root, manifest)
        choices = []
        for episode in episodes:
            for provider_index, provider in enumerate(PROVIDERS):
                scores = [float(index + provider_index) for index in range(8)]
                choices.append({
                    "episode_identity": episode["episode_identity"],
                    "provider_id": provider,
                    "request_sha256": episode["request_sha256"],
                    "provider_artifact_sha256": hashlib.sha256(provider.encode()).hexdigest(),
                    "candidate_scores_commitment": canonical_id(scores),
                    "selected_candidate_index": 7,
                    "abstention_reason": None,
                    "wall_time_ns": 100 + provider_index,
                    "model_calls": 0 if provider == "persistence_or_analytic_controller" else 1,
                    "candidate_state_evaluations": 8,
                })
        freeze_a = freeze_four_system_choices(custody, manifest, choices)
        freeze_b = freeze_four_system_choices(custody, manifest, list(reversed(choices)))
        with_outcome = copy.deepcopy(manifest)
        with_outcome["episodes"][0]["reward"] = 1.0
        overlap = copy.deepcopy(manifest)
        overlap["round676_overlap_count"] = 1
        bad_hash = copy.deepcopy(manifest)
        bad_hash["episodes"][0]["request_sha256"] = "0" * 64
        missing_task_episode = copy.deepcopy(manifest)
        missing_task_episode["episodes"] = missing_task_episode["episodes"][:-1]
        missing_task_episode["episode_count"] -= 1
        missing_provider = choices[:-1]
        duplicate = choices + [dict(choices[0])]
        bad_lineage = copy.deepcopy(choices)
        bad_lineage[0]["request_sha256"] = "0" * 64
        bad_selection = copy.deepcopy(choices)
        bad_selection[0]["selected_candidate_index"] = 8
        bad_custody = dict(custody)
        bad_custody["protected_outcome_open_count"] = 1
        checks = {
            "valid_ninety_episode_package": custody["episode_count"] == 90 and custody["task_counts"] == {task: 30 for task in TASKS},
            "custody_identity_exact": custody["custody_id"] == canonical_id({key: value for key, value in custody.items() if key != "custody_id"}),
            "outcome_field_rejected": rejected(lambda: validate_fresh_input_package(root, with_outcome)),
            "round676_overlap_rejected": rejected(lambda: validate_fresh_input_package(root, overlap)),
            "request_hash_mismatch_rejected": rejected(lambda: validate_fresh_input_package(root, bad_hash)),
            "fewer_than_ninety_rejected": rejected(lambda: validate_fresh_input_package(root, missing_task_episode)),
            "all_360_choices_frozen": freeze_a["choice_count"] == 360 and freeze_a["all_four_systems_complete"],
            "choice_freeze_order_invariant": freeze_a == freeze_b,
            "choice_freeze_identity_exact": freeze_a["choice_freeze_id"] == canonical_id({key: value for key, value in freeze_a.items() if key != "choice_freeze_id"}),
            "missing_provider_choice_rejected": rejected(lambda: freeze_four_system_choices(custody, manifest, missing_provider)),
            "duplicate_choice_rejected": rejected(lambda: freeze_four_system_choices(custody, manifest, duplicate)),
            "request_lineage_mismatch_rejected": rejected(lambda: freeze_four_system_choices(custody, manifest, bad_lineage)),
            "out_of_range_selection_rejected": rejected(lambda: freeze_four_system_choices(custody, manifest, bad_selection)),
            "opened_custody_rejected": rejected(lambda: freeze_four_system_choices(bad_custody, manifest, choices)),
            "freeze_is_zero_open_zero_retry": freeze_a["protected_outcome_open_count_at_freeze"] == 0 and freeze_a["retry_authorized"] is False and freeze_a["postfreeze_mutation_allowed"] is False,
        }
    result = {
        "schema": "worldmodel.round678.protected-comparison-custody-preflight.v1",
        "round": 678,
        "passed": all(checks.values()),
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "module_sha256": sha256(MODULE),
        "campaign_sha256": sha256(CAMPAIGN),
        "synthetic_episode_count": 90,
        "synthetic_choice_count": 360,
        "training_started": False,
        "real_source_collected": False,
        "provider_execution_performed": False,
        "protected_outcome_open_count": 0,
        "hardware_dispatch_count": 0,
        "percentage_awarded": 0.0,
        "claim_boundary": "Synthetic custody mechanics only; no real source, model choice, outcome, comparative result, training, hardware, or deployment evidence.",
    }
    result["evidence_id"] = canonical_id(result)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("passed", "checks_passed", "checks_total", "module_sha256", "evidence_id")}, indent=2))
    if not result["passed"]:
        print(json.dumps({"failed_checks": [key for key, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()

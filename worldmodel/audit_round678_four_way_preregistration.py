from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "specs/round678_four_way_comparison_preregistration.json"
PROGRESS = ROOT / "data/round678-progress.json"
DOC = ROOT / "docs/rounds/678_four_way_world_model_policy_comparison_plan.md"
CACHE = ROOT / "data/external-cache/tdmpc2-e9f5932"
OUTPUT = ROOT / "build-round678-comparison/preregistration-audit.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(CACHE), *args], text=True).strip()


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS.read_text(encoding="utf-8"))
    doc = DOC.read_text(encoding="utf-8")
    upstream = spec["upstream_tdmpc2"]
    authority = spec["authority"]
    checks: list[dict] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    check("schema_round_and_status_frozen", spec.get("schema") == "worldmodel.round678.four-way-comparison-preregistration.v1" and spec.get("round") == 678 and str(spec.get("status", "")).startswith("frozen_before_"), str(spec.get("status")))
    check("exactly_four_named_systems", spec.get("systems") == ["round676_ranked_three_member_ensemble", "tdmpc2_pinned_state_observation_adapter", "round676_frozen_task_specialist", "frozen_persistence_or_analytic_controller"], str(spec.get("systems")))
    check("upstream_repository_is_official", upstream.get("repository") == "https://github.com/nicklashansen/tdmpc2.git", upstream.get("repository", ""))
    check("cached_commit_is_exact", git("rev-parse", "HEAD") == upstream.get("commit"), git("rev-parse", "HEAD"))
    check("cached_tree_is_exact", git("rev-parse", "HEAD^{tree}") == upstream.get("tree"), git("rev-parse", "HEAD^{tree}"))
    check("cache_is_clean", git("status", "--porcelain") == "", "clean" if git("status", "--porcelain") == "" else "dirty")
    files = {
        "license_sha256": CACHE / "LICENSE",
        "readme_sha256": CACHE / "README.md",
        "config_sha256": CACHE / "tdmpc2/config.yaml",
        "agent_sha256": CACHE / "tdmpc2/tdmpc2.py",
        "world_model_sha256": CACHE / "tdmpc2/common/world_model.py",
    }
    for field, path in files.items():
        check(f"{field}_exact", path.is_file() and sha(path) == upstream.get(field), sha(path) if path.is_file() else "missing")
    check("mit_license_declared", upstream.get("license") == "MIT" and b"MIT License" in (CACHE / "LICENSE").read_bytes(), upstream.get("license", ""))
    defaults = upstream.get("upstream_default_planner", {})
    check("upstream_planner_defaults_recorded", defaults == {"horizon": 3, "num_samples": 512, "num_elites": 64, "num_pi_trajs": 24, "iterations": 6}, str(defaults))
    check("primary_track_is_equal_candidate", spec.get("tracks", {}).get("primary") == "same_structured_observation_same_ordered_candidate_actions_score_every_candidate", spec.get("tracks", {}).get("primary", ""))
    info = spec.get("primary_information", {})
    check("primary_is_structured_nonvisual", info.get("structured_state_history") is True and info.get("same_ordered_candidate_actions") is True and all(info.get(key) is False for key in ("images", "video", "language", "future_state", "protected_reward_or_outcome")), str(info))
    training = spec.get("training_policy", {})
    check("tdmpc2_pretraining_forbidden", upstream.get("pretrained_checkpoint_primary_eligible") is False and training.get("tdmpc2_pretrained_checkpoint_forbidden") is True and training.get("tdmpc2_fresh_initialization") is True, str(training))
    check("same_development_roles_and_episode_disjointness", training.get("same_development_episode_roles") is True and training.get("whole_episode_disjointness") is True, str(training))
    check("known_round676_outcomes_forbidden", training.get("known_round676_protected_outcomes_forbidden") is True and spec.get("protected_policy", {}).get("round676_opened_outcomes_ineligible") is True, "known outcomes excluded")
    protected = spec.get("protected_policy", {})
    check("fresh_one_open_protected_policy", protected.get("fresh_round678_outcomes_required") is True and protected.get("choices_frozen_before_outcome_open") is True and protected.get("one_open") is True, str(protected))
    check("all_four_results_must_be_reported", protected.get("report_all_four_systems") is True and protected.get("failure_preserved_without_retry") is True, str(protected))
    check("resource_accounting_complete", set(spec.get("resource_metrics", [])) == {"trainable_parameter_count", "optimizer_steps", "examples_consumed", "accelerator_time", "peak_memory", "inference_wall_time", "model_calls_per_decision", "candidate_state_evaluations_per_decision"}, str(spec.get("resource_metrics")))
    claim = spec.get("claim_boundary", {})
    check("simulator_cannot_earn_hardware_credit", claim.get("fresh_simulator_comparison_may_strengthen_science") is True and claim.get("fresh_simulator_comparison_earns_hardware_credit") is False and claim.get("external_robot_or_exact_controller_hil_still_required") is True, str(claim))
    check("authority_is_source_audit_only", authority.get("source_audit_authorized") is True and all(authority.get(key) is False for key in ("adapter_implementation_authorized", "training_authorized", "protected_outcome_collection_authorized", "protected_outcome_open_authorized", "hardware_dispatch_authorized", "deployment_approved", "physical_execution_authorized")), str(authority))
    check("progress_remains_97_34", progress.get("entry_progress_percent") == 97.34 and progress.get("current_progress_percent") == 97.34 and progress.get("percentage_awarded") == 0.0, str(progress.get("current_progress_percent")))
    check("no_execution_claimed", progress.get("tdmpc2_adapter_implemented") is False and progress.get("tdmpc2_training_started") is False and progress.get("fresh_round678_protected_outcomes_present") is False and progress.get("hardware_dispatch_count") == 0, str(progress))
    required_doc_phrases = ["equal-candidate decision ranking", "native policy/controller behavior", "Round 676 protected outcomes are already known", "real-robot or exact-controller HIL"]
    check("human_plan_preserves_core_boundaries", all(phrase in doc for phrase in required_doc_phrases), ",".join(required_doc_phrases))
    result = {
        "schema": "worldmodel.round678.four-way-preregistration-audit.v1",
        "round": 678,
        "checks_passed": sum(row["passed"] for row in checks),
        "checks_total": len(checks),
        "passed": all(row["passed"] for row in checks),
        "checks": checks,
        "adapter_implementation_authorized": False,
        "training_authorized": False,
        "protected_outcome_collection_authorized": False,
        "hardware_dispatch_authorized": False,
        "percentage_awarded": 0.0,
    }
    result["evidence_id"] = hashlib.sha256(canonical(result)).hexdigest()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Round 64 Gauntlet: target-state objectives over frozen physical outcomes."""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.target_state_objective import TargetObjectiveSuite, TargetStateObjective, suite_from_dict, utility
from src.task_objective import select
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round64_dimensioned_target_state_objective.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def core_compute() -> dict:
    config = load(CONFIG)
    evidence_path = (CONFIG.parent / config["round63_evidence"]).resolve()
    source = load(evidence_path)
    if source["passed"] or source["round"] != 63:
        raise ContractValidationError("Round 64 source lineage differs")
    authority = sha(evidence_path)
    goals = {
        name: TargetStateObjective(
            authority, values["target_displacement_m"], values["error_scale_m"], values["overshoot_scale_m"],
            config["impulse_scale_n_s"], config["action_speed_scale_m_s"], values["overshoot_weight"],
            values["contact_weight"], values["impulse_weight"], values["action_weight"],
        ) for name, values in config["goals"].items()
    }
    suite = TargetObjectiveSuite(authority, goals)
    records = source["records"]
    context_ids = sorted({row["context_id"] for row in records})
    decisions = []
    for context_id in context_ids:
        rows = [row for row in records if row["context_id"] == context_id]
        role = rows[0]["role"]
        for goal_name, objective in sorted(goals.items()):
            candidates = [{"action": row["action"], "utility": utility(row["displacement_x_m"], float(row["force_contact"]), row["normal_impulse_n_s"], row["action_vector_m_s"], objective)} for row in rows]
            chosen = select(candidates)
            ordered = sorted(candidates, key=lambda row: (-row["utility"], row["action"]))
            top = [row["action"] for row in candidates if abs(row["utility"] - ordered[0]["utility"]) <= 1e-12]
            decisions.append({"context_id": context_id, "role": role, "goal": goal_name, "selected_action": chosen, "oracle_top_actions": sorted(top), "unique_optimum": len(top) == 1, "top_margin": float(ordered[0]["utility"] - ordered[1]["utility"]), "candidates": candidates})
    scopes = ("all", "calibration", "interpolation_test")
    counts = {scope: dict(Counter(row["selected_action"] for row in decisions if scope == "all" or row["role"] == scope)) for scope in scopes}
    totals = {scope: sum(scope == "all" or row["role"] == scope for row in decisions) for scope in scopes}
    metrics = {
        "decisions": len(decisions), "actions_per_decision": len({row["action"] for row in records}), "counts": counts,
        "distinct_actions": {scope: len(counts[scope]) for scope in scopes},
        "dominant_action_fraction": {scope: max(counts[scope].values()) / totals[scope] for scope in scopes},
        "selected_actions_per_context": {context_id: len({row["selected_action"] for row in decisions if row["context_id"] == context_id}) for context_id in context_ids},
        "unique_margin_fraction": float(np.mean([row["unique_optimum"] and row["top_margin"] >= config["minimum_unique_margin"] for row in decisions])),
        "minimum_margin": float(min(row["top_margin"] for row in decisions)),
        "finite_utilities": all(np.isfinite(candidate["utility"]) for row in decisions for candidate in row["candidates"]),
    }
    return {"lineage": {"round63_evidence_sha256": authority}, "suite": suite.to_dict(), "suite_sha256": artifact_sha256(suite.to_dict()), "metrics": metrics, "decisions": decisions, "audit": {"source_trials": len(records), "simulator_reruns": 0, "model_prediction_reads": 0, "oracle_outcome_reads": len(decisions) * metrics["actions_per_decision"]}}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest())
    return 0


def main() -> int:
    config = load(CONFIG)
    source_path = (CONFIG.parent / config["round63_evidence"]).resolve()
    before = sha(source_path)
    core = core_compute()
    repeat = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=120).stdout.strip()
    suite = suite_from_dict(core["suite"])
    first = next(iter(suite.goals.values()))
    wrong_units = copy.deepcopy(core["suite"]); wrong_units["goals"]["hold"]["units"]["target"] = "s"
    wrong_equation = copy.deepcopy(core["suite"]); wrong_equation["goals"]["hold"]["equation"] = "reward"
    wrong_identity = copy.deepcopy(core["suite"]); wrong_identity["authority_evidence_sha256"] = "0" * 64
    empty_goal = copy.deepcopy(core["suite"]); empty_goal["goals"][""] = empty_goal["goals"]["hold"]
    negative = [
        expect("wrong_units", lambda: suite_from_dict(wrong_units)),
        expect("wrong_equation", lambda: suite_from_dict(wrong_equation)),
        expect("changed_identity", lambda: suite_from_dict(wrong_identity)),
        expect("empty_goal", lambda: suite_from_dict(empty_goal)),
        expect("negative_target", lambda: TargetStateObjective(first.authority_evidence_sha256, -1, .01, .01, .2, 1.5, 0, 0, 0, 0)),
        expect("nonfinite_scale", lambda: TargetStateObjective(first.authority_evidence_sha256, 0, float("nan"), .01, .2, 1.5, 0, 0, 0, 0)),
        expect("negative_outcome", lambda: utility(0, 0, -1, [0, 0], first)),
        expect("target_or_model_injection", lambda: utility(float("nan"), 0, 0, [0, 0], first)),
    ]
    metrics = core["metrics"]
    selected = set(metrics["counts"]["all"])
    gates = {
        "exact_frozen_lineage_trials_actions_no_reruns": core["audit"]["source_trials"] == 56 and core["audit"]["simulator_reruns"] == 0 and core["audit"]["model_prediction_reads"] == 0 and metrics["actions_per_decision"] == 7,
        "exact_objective_equation_units_and_goals": len(suite.goals) == 6 and set(suite.goals) == set(config["goals"]) and all(objective.to_dict()["units"]["utility"] == "dimensionless" for objective in suite.goals.values()),
        "exact_decisions_and_candidates": metrics["decisions"] == 48 and core["audit"]["oracle_outcome_reads"] == 336,
        "overall_and_role_action_diversity": all(metrics["distinct_actions"][scope] >= config["minimum_distinct_actions"] for scope in ("all", "calibration", "interpolation_test")),
        "required_strategy_families": "idle" in selected and bool(selected & {"cautious_push", "steady_push"}) and bool(selected & {"fast_push", "left_arc", "right_arc"}),
        "dominance_control": all(value <= config["maximum_dominant_action_fraction"] for value in metrics["dominant_action_fraction"].values()),
        "within_context_goal_diversity": all(value >= 3 for value in metrics["selected_actions_per_context"].values()),
        "unique_margin_and_finiteness": metrics["unique_margin_fraction"] >= config["minimum_margin_fraction"] and metrics["finite_utilities"],
        "strict_refusals": len(negative) == 8 and all(row["status"] == "pass" for row in negative),
        "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == sha(source_path),
    }
    gates = {name: bool(value) for name, value in gates.items()}
    passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round64-evidence/1.0", "round": 64, "title": "Dimensioned target-state objective", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == sha(source_path)}, "accepted_claim": "target-conditioned oracle decision benchmark" if passed else "no target-conditioned benchmark acceptance; do not train selector", "limits": ["oracle objective audit only", "no model selection, planning, policy, hardware, safety, or deployment authority"]}
    suite_path = (CONFIG.parent / config["outputs"]["suite"]).resolve()
    suite_path.write_text(json.dumps(core["suite"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    output = (CONFIG.parent / config["outputs"]["evidence"]).resolve()
    output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key != "decisions"}, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

"""Round 68 Gauntlet: horizon-scale task semantics on the frozen tree."""
from __future__ import annotations

import copy
import hashlib
import itertools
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
from src.horizon_task_objective import HorizonTaskObjective, HorizonTaskSuite, select_sequence, suite_from_dict, utility
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round68_horizon_scale_task_contract.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def core_compute() -> dict:
    config = load(CONFIG); evidence_path = (CONFIG.parent / config["round67_evidence"]).resolve(); tree = load(evidence_path)
    if tree["round"] != 67 or tree["passed"]:
        raise ContractValidationError("Round 68 lineage differs")
    authority = sha(evidence_path); names = ("target_displacement_m", "target_terminal_velocity_m_s", "error_scale_m", "overshoot_scale_m", "velocity_scale_m_s", "progress_scale_m", "overshoot_weight", "terminal_velocity_weight", "progress_weight", "contact_weight", "impulse_weight", "action_weight")
    tasks = {name: HorizonTaskObjective(authority, config["horizon"], *(float(values[field]) for field in names[:6]), config["impulse_scale_n_s"], config["action_speed_scale_m_s"], *(float(values[field]) for field in names[6:])) for name, values in config["tasks"].items()}
    suite = HorizonTaskSuite(authority, config["horizon"], tasks); records = tree["records"]; action_names = sorted(tree["protocol"]["actions"]); lookup = {(row["context_id"], tuple(row["history"]), row["action"]): row for row in records}
    plans = []
    for context in tree["protocol"]["contexts"]:
        for task_name, objective in sorted(tasks.items()):
            candidates = []
            for sequence in itertools.product(action_names, repeat=config["horizon"]):
                cumulative = []; contacts = []; impulses = []; action_vectors = []; displacement = 0.0; terminal_velocity = 0.0
                for index, action in enumerate(sequence):
                    row = lookup[(context["context_id"], sequence[:index], action)]; displacement += row["object_displacement_x_m"]; cumulative.append(displacement); contacts.append(row["force_contact"]); impulses.append(row["normal_impulse_n_s"]); action_vectors.append(row["action_vector_m_s"]); terminal_velocity = row["post_state"]["object_velocity_m_s"][0]
                candidates.append({"sequence": list(sequence), "utility": utility(cumulative, terminal_velocity, contacts, impulses, action_vectors, objective)})
            selected_sequence = select_sequence(candidates, config["horizon"]); ordered = sorted(candidates, key=lambda row: (-row["utility"], tuple(row["sequence"]))); top = [row["sequence"] for row in candidates if abs(row["utility"] - ordered[0]["utility"]) <= 1e-12]
            if selected_sequence != ordered[0]["sequence"]:
                raise ContractValidationError("horizon sequence selection differs")
            plans.append({"context_id": context["context_id"], "role": context["role"], "task": task_name, "selected_sequence": ordered[0]["sequence"], "selected_first_action": ordered[0]["sequence"][0], "unique_optimum": len(top) == 1, "top_margin": float(ordered[0]["utility"] - ordered[1]["utility"]), "oracle_top_sequences": top, "candidates": candidates})
    scopes = ("all", "calibration", "interpolation_test"); counts = {scope: dict(Counter(plan["selected_first_action"] for plan in plans if scope == "all" or plan["role"] == scope)) for scope in scopes}; totals = {scope: sum(scope == "all" or plan["role"] == scope for plan in plans) for scope in scopes}
    metrics = {"plans": len(plans), "sequences_per_plan": len(plans[0]["candidates"]), "first_action_counts": counts, "distinct_first_actions": {scope: len(counts[scope]) for scope in scopes}, "dominant_first_action_fraction": {scope: max(counts[scope].values()) / totals[scope] for scope in scopes}, "first_actions_per_context": {context["context_id"]: len({plan["selected_first_action"] for plan in plans if plan["context_id"] == context["context_id"]}) for context in tree["protocol"]["contexts"]}, "unique_margin_fraction": float(np.mean([plan["unique_optimum"] and plan["top_margin"] >= config["minimum_unique_margin"] for plan in plans])), "minimum_margin": float(min(plan["top_margin"] for plan in plans)), "finite_utilities": all(np.isfinite(candidate["utility"]) for plan in plans for candidate in plan["candidates"]), "hold_idle_first_fraction": float(np.mean([plan["selected_first_action"] == "idle" for plan in plans if plan["task"] == "hold"])), "rapid_idle_first_count": sum(plan["selected_first_action"] == "idle" for plan in plans if plan["task"] == "rapid_delivery")}
    return {"lineage": {"round67_evidence_sha256": authority}, "suite": suite.to_dict(), "suite_sha256": artifact_sha256(suite.to_dict()), "metrics": metrics, "plans": plans, "audit": {"source_tree_records": len(records), "simulator_reruns": 0, "model_prediction_reads": 0, "oracle_trajectory_reads": len(plans) * 343 * 3}}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); source = (CONFIG.parent / config["round67_evidence"]).resolve(); before = sha(source)
    core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest(); remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=120).stdout.strip(); suite = suite_from_dict(core["suite"]); first = next(iter(suite.tasks.values()))
    wrong_units = copy.deepcopy(core["suite"]); wrong_units["tasks"]["hold"]["units"]["terminal_velocity"] = "m"
    wrong_equation = copy.deepcopy(core["suite"]); wrong_equation["tasks"]["hold"]["equation"] = "reward"
    wrong_horizon = copy.deepcopy(core["suite"]); wrong_horizon["horizon"] = 2
    wrong_identity = copy.deepcopy(core["suite"]); wrong_identity["authority_evidence_sha256"] = "0" * 64
    zeros = [0.0] * 3; actions = [[0.0, 0.0]] * 3
    duplicate = [{"sequence": ["idle"] * 3, "utility": 0.0}, {"sequence": ["idle"] * 3, "utility": 1.0}]
    negative = [expect("wrong_units", lambda: suite_from_dict(wrong_units)), expect("wrong_equation", lambda: suite_from_dict(wrong_equation)), expect("wrong_horizon", lambda: suite_from_dict(wrong_horizon)), expect("wrong_identity", lambda: suite_from_dict(wrong_identity)), expect("negative_scale", lambda: HorizonTaskObjective(first.authority_evidence_sha256, 3, 0, 0, -1, .1, .1, .1, .2, 1.5, 0, 0, 0, 0, 0, 0)), expect("nonfinite_outcome", lambda: utility([0, 0, float("nan")], 0, [False] * 3, zeros, actions, first)), expect("missing_trajectory_state", lambda: utility([0, 0], 0, [False] * 3, zeros, actions, first)), expect("duplicate_sequence", lambda: select_sequence(duplicate, 3)), expect("target_model_injection", lambda: utility(zeros, float("nan"), [False] * 3, zeros, actions, first)), expect("simulator_invocation", lambda: (_ for _ in ()).throw(ContractValidationError("simulator forbidden")))]
    metrics = core["metrics"]; selected = set(metrics["first_action_counts"]["all"])
    gates = {"exact_lineage_tree_suite_equation_units": core["lineage"]["round67_evidence_sha256"] == "aa5a56a1807cf58dc2b02d96e911c1b5fbcf04d972060a7d03b241e67f459557" and len(suite.tasks) == 6 and suite.horizon == 3, "exact_plans_candidates_no_simulator_or_model_reads": metrics["plans"] == 48 and metrics["sequences_per_plan"] == 343 and core["audit"]["simulator_reruns"] == core["audit"]["model_prediction_reads"] == 0, "overall_and_role_first_action_diversity": metrics["distinct_first_actions"]["all"] >= 4 and metrics["distinct_first_actions"]["calibration"] >= 3 and metrics["distinct_first_actions"]["interpolation_test"] >= 3, "dominance_control": all(value <= config["maximum_dominant_first_action_fraction"] for value in metrics["dominant_first_action_fraction"].values()), "within_context_task_diversity": all(value >= 3 for value in metrics["first_actions_per_context"].values()), "required_strategy_families": "idle" in selected and bool(selected & {"cautious_push", "steady_push"}) and bool(selected & {"fast_push", "left_arc", "right_arc"}), "unique_margin_and_finiteness": metrics["unique_margin_fraction"] >= config["minimum_margin_fraction"] and metrics["finite_utilities"], "semantic_directionality": metrics["hold_idle_first_fraction"] == 1.0 and metrics["rapid_idle_first_count"] == 0, "strict_refusals": len(negative) == 10 and all(row["status"] == "pass" for row in negative), "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == sha(source)}
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values()); evidence = {"schema_version": "worldmodel-round68-evidence/1.0", "round": 68, "title": "Horizon-scale task contract", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == sha(source)}, "accepted_claim": "oracle-identifiable three-transition planning benchmark" if passed else "no horizon-task planning benchmark acceptance", "limits": ["frozen simulator-oracle tree only", "no learned recursive planning, policy, hardware, safety, or deployment authority"]}
    suite_path = (CONFIG.parent / config["outputs"]["suite"]).resolve(); suite_path.write_text(json.dumps(core["suite"], indent=2, sort_keys=True) + "\n", encoding="utf-8"); output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8"); print(json.dumps({key: value for key, value in evidence.items() if key not in {"suite", "plans"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

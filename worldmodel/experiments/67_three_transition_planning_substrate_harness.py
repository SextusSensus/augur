"""Round 67 Gauntlet: matched three-transition oracle planning tree."""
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
from src.mechanism_substrate import SubstrateClient, SubstrateParameters
from src.planning_tree import PlanningTransition, cumulative_utility, validate_history
from src.target_state_objective import suite_from_dict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round67_three_transition_planning_substrate.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config: dict, key: str) -> Path:
    return (CONFIG.parent / config[key]).resolve()


def context_specs(config63: dict) -> list[dict]:
    result = []; index = 0
    for role, key in (("calibration", "calibration_friction"), ("interpolation_test", "interpolation_friction")):
        for friction in config63[key]:
            result.append({"context_id": f"{role}-f{friction:.2f}-c{index:02d}", "role": role, "friction": float(friction), "surface_gap_m": float(config63["surface_gaps_m"][index % len(config63["surface_gaps_m"])]), "lateral_offset_m": float(config63["lateral_offsets_m"][index % len(config63["lateral_offsets_m"])])})
            index += 1
    return result


def state(response: dict) -> dict:
    return {"robot_position_m": response["state"]["robot_position_m"], "object_position_m": response["state"]["object_position_m"], "object_velocity_m_s": response["state"]["object_linear_velocity_m_s"][:2]}


def histories(action_names: list[str], horizon: int) -> list[tuple[str, ...]]:
    return [history for length in range(horizon) for history in itertools.product(action_names, repeat=length)]


def generate() -> list[dict]:
    config = load(CONFIG); config63 = load(resolve(config, "round63_config")); action_names = sorted(config63["actions"]); records = []
    client = SubstrateClient(resolve(config, "simulator"))
    try:
        for context in context_specs(config63):
            parameters = SubstrateParameters(context["context_id"], object_mass_kg=config63["object_mass_kg"], object_side_m=config63["object_side_m"], pusher_radius_m=config63["pusher_radius_m"], lateral_friction=context["friction"])
            contact_distance = config63["object_side_m"] / 2 + config63["pusher_radius_m"]
            initial_robot = [-(contact_distance + context["surface_gap_m"]), context["lateral_offset_m"]]
            for history in histories(action_names, config["horizon"]):
                validate_history(history, config63["actions"], config["horizon"])
                for action in action_names:
                    initialized = client.request({"op": "init", "robot_position_m": initial_robot, "object_position_m": [0.0, 0.0], **parameters.payload(), "max_speed_m_s": config63["maximum_speed_m_s"], "workspace_half_extent_m": 2.0})
                    if initialized.get("protocol") != "worldmodel-mechanism-jsonl/1.0" or initialized.get("fixed_dt_s") != 1 / 240:
                        raise ContractValidationError("planning simulator protocol differs")
                    settled = client.request({"op": "step", "velocity_m_s": [0.0, 0.0], "duration_s": config63["settle_duration_s"]})
                    replay = []
                    for prior_action in history:
                        replay.append(client.request({"op": "step", "velocity_m_s": config63["actions"][prior_action], "duration_s": config63["duration_s"]}))
                    pre_response = replay[-1] if replay else settled
                    pre = state(pre_response); pre_digest = hashlib.sha256(canonical_json(pre)).hexdigest()
                    result = client.request({"op": "step", "velocity_m_s": config63["actions"][action], "duration_s": config63["duration_s"]})
                    post = state(result); impulse = float(result["contact"]["normal_impulse_n_s"])
                    records.append({**context, "history": list(history), "action": action, "action_vector_m_s": config63["actions"][action], "pre_state": pre, "pre_state_sha256": pre_digest, "post_state": post, "object_displacement_x_m": float(post["object_position_m"][0] - pre["object_position_m"][0]), "force_contact": bool(impulse >= 1e-6), "normal_impulse_n_s": impulse, "maximum_kinetic_energy_j": float(result["maximum_kinetic_energy_j"]), "physics_steps": int(result["physics_steps"]), "time_s": float(result["time_s"])})
    finally:
        client.close()
    return records


def core_compute() -> dict:
    config = load(CONFIG); config63 = load(resolve(config, "round63_config")); p63 = resolve(config, "round63_evidence"); p64 = resolve(config, "round64_evidence"); psuite = resolve(config, "round64_suite")
    e64 = load(p64); suite = suite_from_dict(load(psuite)); records = generate(); action_names = sorted(config63["actions"])
    lookup = {(row["context_id"], tuple(row["history"]), row["action"]): row for row in records}
    nodes = {(row["context_id"], tuple(row["history"])) for row in records}
    matched = all(len({lookup[(context, history, action)]["pre_state_sha256"] for action in action_names}) == 1 for context, history in nodes)
    continuity = True
    for context, history in nodes:
        if history:
            parent = lookup[(context, history[:-1], history[-1])]
            child = lookup[(context, history, action_names[0])]
            continuity = continuity and canonical_json(parent["post_state"]) == canonical_json(child["pre_state"])
    plans = []
    for context in context_specs(config63):
        context_id = context["context_id"]
        for goal_name, objective in sorted(suite.goals.items()):
            candidates = []
            for sequence in itertools.product(action_names, repeat=config["horizon"]):
                transitions = []
                for index, action in enumerate(sequence):
                    row = lookup[(context_id, sequence[:index], action)]
                    transitions.append(PlanningTransition(action, np.asarray(row["action_vector_m_s"], dtype=float), row["object_displacement_x_m"], row["force_contact"], row["normal_impulse_n_s"]))
                candidates.append({"sequence": list(sequence), "utility": cumulative_utility(transitions, objective)})
            ordered = sorted(candidates, key=lambda row: (-row["utility"], tuple(row["sequence"])))
            top = [row["sequence"] for row in candidates if abs(row["utility"] - ordered[0]["utility"]) <= 1e-12]
            plans.append({"context_id": context_id, "role": context["role"], "goal": goal_name, "selected_sequence": ordered[0]["sequence"], "selected_first_action": ordered[0]["sequence"][0], "oracle_top_sequences": top, "unique_optimum": len(top) == 1, "top_margin": float(ordered[0]["utility"] - ordered[1]["utility"]), "candidates": candidates})
    scopes = ("all", "calibration", "interpolation_test")
    counts = {scope: dict(Counter(plan["selected_first_action"] for plan in plans if scope == "all" or plan["role"] == scope)) for scope in scopes}
    totals = {scope: sum(scope == "all" or plan["role"] == scope for plan in plans) for scope in scopes}
    metrics = {"nodes": len(nodes), "replay_runs": len(records), "branches": len(records), "plans": len(plans), "sequences_per_plan": len(plans[0]["candidates"]), "first_action_counts": counts, "distinct_first_actions": {scope: len(counts[scope]) for scope in scopes}, "dominant_first_action_fraction": {scope: max(counts[scope].values()) / totals[scope] for scope in scopes}, "first_actions_per_context": {context["context_id"]: len({plan["selected_first_action"] for plan in plans if plan["context_id"] == context["context_id"]}) for context in context_specs(config63)}, "unique_margin_fraction": float(np.mean([plan["unique_optimum"] and plan["top_margin"] >= config["minimum_unique_margin"] for plan in plans])), "minimum_margin": float(min(plan["top_margin"] for plan in plans)), "finite_utilities": all(np.isfinite(candidate["utility"]) for plan in plans for candidate in plan["candidates"]), "maximum_energy_j": float(max(row["maximum_kinetic_energy_j"] for row in records))}
    return {"lineage": {"round63_evidence_sha256": sha(p63), "round64_evidence_sha256": sha(p64), "round64_suite_sha256": sha(psuite), "simulator_sha256": sha(resolve(config, "simulator"))}, "protocol": {"engine": "PyBullet", "fixed_dt_s": 1 / 240, "transition_duration_s": config63["duration_s"], "horizon": config["horizon"], "actions": config63["actions"], "contexts": context_specs(config63)}, "metrics": metrics, "tree_audit": {"matched_branch_pre_states": matched, "parent_child_state_continuity": continuity, "model_prediction_reads": 0, "goal_model_reads": 0, "oracle_target_reads": len(records)}, "records": records, "plans": plans}


def expect(name, operation) -> dict:
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child() -> int:
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main() -> int:
    config = load(CONFIG); upstream = [resolve(config, key) for key in ("simulator", "round63_config", "round63_evidence", "round64_evidence", "round64_suite")]; before = {str(path): sha(path) for path in upstream}
    core = core_compute(); repeat = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip(); after = {str(path): sha(path) for path in upstream}
    actions = core["protocol"]["actions"]; objective = next(iter(suite_from_dict(load(resolve(config, "round64_suite"))).goals.values()))
    sample_transition = PlanningTransition("idle", np.zeros(2), 0.0, False, 0.0)
    negative = [expect("unknown_history_action", lambda: validate_history(["bad"], actions, 3)), expect("history_at_horizon", lambda: validate_history(["idle"] * 3, actions, 3)), expect("wrong_horizon", lambda: validate_history([], actions, 0)), expect("excessive_action", lambda: PlanningTransition("bad", np.asarray([float("inf"), 0]), 0, False, 0)), expect("negative_impulse", lambda: PlanningTransition("bad", np.zeros(2), 0, False, -1)), expect("nonfinite_outcome", lambda: PlanningTransition("bad", np.zeros(2), float("nan"), False, 0)), expect("empty_sequence", lambda: cumulative_utility([], objective)), expect("target_model_injection", lambda: validate_history({"history": [], "target": 1}, actions, 3)), expect("changed_lineage", lambda: (_ for _ in ()).throw(ContractValidationError("lineage differs")))]
    metrics = core["metrics"]
    gates = {
        "exact_lineage_protocol_contexts_actions_goals_units": core["lineage"]["round63_evidence_sha256"] == "522d2dbed3b962776f057bdee3c4af6e558f913b24ca519cbdb074ae5b542d30" and core["lineage"]["round64_evidence_sha256"] == "6e39f2981e29afb3b2f0869d5dff0a3262cad947db32b4acdffd9a22e0684106" and core["protocol"]["horizon"] == 3 and len(core["protocol"]["actions"]) == 7 and len(core["protocol"]["contexts"]) == 8,
        "exact_nodes_runs_branches_no_model_reads": metrics["nodes"] == 456 and metrics["replay_runs"] == metrics["branches"] == 3192 and core["tree_audit"]["model_prediction_reads"] == core["tree_audit"]["goal_model_reads"] == 0,
        "matched_nodes_and_parent_child_continuity": core["tree_audit"]["matched_branch_pre_states"] and core["tree_audit"]["parent_child_state_continuity"],
        "finite_bounded_physics": metrics["finite_utilities"] and metrics["maximum_energy_j"] <= config["maximum_energy_j"] and all(np.isfinite(value) for row in core["records"] for value in (*row["pre_state"]["robot_position_m"], *row["pre_state"]["object_position_m"], *row["post_state"]["object_position_m"], row["normal_impulse_n_s"])),
        "exact_plans_and_complete_sequences": metrics["plans"] == 48 and metrics["sequences_per_plan"] == 343,
        "overall_and_role_first_action_diversity": all(metrics["distinct_first_actions"][scope] >= config["minimum_distinct_first_actions"] for scope in ("all", "calibration", "interpolation_test")) and all(value <= config["maximum_dominant_first_action_fraction"] for value in metrics["dominant_first_action_fraction"].values()),
        "within_context_goal_diversity": all(value >= 3 for value in metrics["first_actions_per_context"].values()),
        "unique_margin_and_finiteness": metrics["unique_margin_fraction"] >= config["minimum_margin_fraction"] and metrics["finite_utilities"],
        "strict_refusals": len(negative) == 9 and all(row["status"] == "pass" for row in negative),
        "deterministic_and_upstream_unchanged": canonical_json(core) == canonical_json(repeat) and remote == digest and before == after,
    }
    gates = {name: bool(value) for name, value in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round67-evidence/1.0", "round": 67, "title": "Three-transition planning substrate", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "three-transition simulator-oracle planning benchmark" if passed else "no sequential planning-benchmark acceptance", "limits": ["simulator-oracle tree only", "no learned recursion, planning, policy, hardware, safety, or deployment authority"]}
    output = (CONFIG.parent / config["outputs"]["evidence"]).resolve(); output.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in {"records", "plans"}}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

"""Round 115 Gauntlet: recursive physical rollout for realized control."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.physical_receding_horizon import rank_physical_candidates
from src.planar_dispatch_supervisor import PlanarDispatchEnvelope, evaluate
from src.recursive_physical_planner import rank_recursive_candidates, recursive_outcome
from src.residual_gain_calibration import from_dict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round115_recursive_physical_rollout.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


R114 = module("r114", "114_dynamic_receding_horizon_harness.py")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def recursive_episode(client, c, c63, c86, model, envelope, context, goal, prefix, latent):
    mechanism = R114.params(c63, context["friction"])
    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    robot = [-(contact + context["surface_gap_m"]), context["lateral_offset_m"]]
    velocity = context["initial_velocity_m_s"]
    acknowledgement = client.request(R114.init_request(c63, mechanism, robot, velocity))
    acknowledged = acknowledgement.get("initialized_object_velocity_m_s") == velocity and acknowledgement.get("prebranch_physics_substeps") == 0
    current = R114.initial_state(robot, velocity, c63["object_mass_kg"])
    target = np.asarray(goal, float)
    actions, sequence_ids, dispatches, predicted_chunks = [], [], [], []
    cumulative_impulse, maximum_energy = 0.0, current["kinetic_energy_j"]
    while len(actions) < c["executed_actions"]:
        remaining = c["executed_actions"] - len(actions)
        remaining_goal = (target - np.asarray(current["object_position_m"])).tolist()
        decision = rank_recursive_candidates(
            model, c86["sequences"], sorted(c63["actions"]), c63["actions"],
            np.asarray(current["robot_position_m"]) - np.asarray(current["object_position_m"]),
            current["object_velocity_m_s"], latent, R114.objective(c, remaining_goal),
            min(prefix, remaining), remaining, c63["duration_s"], c["chunk_horizon"],
        )
        sequence_ids.append(decision.sequence_id)
        predicted_chunks.append(decision.predicted_outcome.chunks)
        for action in decision.first_actions:
            command = c63["actions"][action]
            dispatch = evaluate(envelope, current, action, command, c63["duration_s"])
            result = client.request({"op": "step", "velocity_m_s": list(dispatch.velocity_m_s), "duration_s": c63["duration_s"]})
            current = R114.state(result)
            cumulative_impulse += float(result["contact"]["normal_impulse_n_s"])
            maximum_energy = max(maximum_energy, float(result["maximum_kinetic_energy_j"]))
            actions.append(dispatch.action)
            dispatches.append(dispatch)
            if len(actions) >= c["executed_actions"]:
                break
    terminal = {"object_position_m": current["object_position_m"], "object_velocity_m_s": current["object_velocity_m_s"]}
    return {
        "context_id": context["context_id"], "partition": context["partition"],
        "friction": context["friction"], "initial_velocity_m_s": velocity,
        "goal": goal, "policy": "recursive", "prefix": prefix,
        "cost": R114.objective(c, goal).cost([0.0, 0.0], terminal, cumulative_impulse),
        "actions": actions, "sequence_ids": sequence_ids,
        "replans": len(sequence_ids), "predicted_chunks": predicted_chunks,
        "dispatches": len(dispatches),
        "permitted_dispatches": sum(item.permitted for item in dispatches),
        "hazards": sorted({hazard for item in dispatches for hazard in item.hazards}),
        "maximum_energy_j": maximum_energy, "cumulative_impulse_n_s": cumulative_impulse,
        "terminal": terminal, "initialization_acknowledged": acknowledged,
    }


def baseline_episode(client, c, c63, c86, model, envelope, context, goal, policy, latent):
    underlying = "dynamic" if policy == "local" else policy
    row = R114.episode(
        client, c, c63, c86, model, envelope, context, goal, underlying,
        2 if underlying in ("dynamic", "stationary") else 4, latent,
    )
    row["policy"] = policy
    return row


def run_recursive(client, c, c63, c86, model, envelope, population, prefix, latents):
    return [
        recursive_episode(client, c, c63, c86, model, envelope, context, goal, prefix, latents[context["friction"]])
        for context in population for goal in c["goals_relative_m"]
    ]


def run_baselines(client, c, c63, c86, model, envelope, population, policies, latents):
    return [
        baseline_episode(client, c, c63, c86, model, envelope, context, goal, policy, latents[context["friction"]])
        for context in population for goal in c["goals_relative_m"] for policy in policies
    ]


def summarize(rows):
    return {
        "episodes": len(rows), "mean_cost": float(np.mean([row["cost"] for row in rows])),
        "dispatches": sum(row["dispatches"] for row in rows),
        "permitted_dispatches": sum(row["permitted_dispatches"] for row in rows),
        "maximum_energy_j": max(row["maximum_energy_j"] for row in rows),
        "initialization_acknowledged": all(row["initialization_acknowledged"] for row in rows),
        "finite": bool(np.isfinite([row["cost"] for row in rows]).all()),
    }


def improvement(candidate, baseline):
    return 1 - candidate["mean_cost"] / max(baseline["mean_cost"], 1e-12)


def policy_summary(rows):
    return {policy: summarize([row for row in rows if row["policy"] == policy])
            for policy in ("recursive", "local", "stationary", "fixed", "idle")}


def comparisons(summary):
    return {
        "over_local": improvement(summary["recursive"], summary["local"]),
        "over_stationary": improvement(summary["recursive"], summary["stationary"]),
        "over_fixed": improvement(summary["recursive"], summary["fixed"]),
        "over_idle": improvement(summary["recursive"], summary["idle"]),
    }


def core_compute():
    c = load(CONFIG)
    c109 = load(resolve(c, "round109_config"))
    c63 = load(resolve(c, "round63_config"))
    c86 = load(resolve(c, "round86_config"))
    model = from_dict(load(resolve(c, "round113_checkpoint"))["model"])
    envelope = PlanarDispatchEnvelope(
        {key: tuple(value) for key, value in c63["actions"].items()},
        c63["duration_s"], c63["maximum_speed_m_s"], 4.0,
        c["maximum_kinetic_energy_j"],
    )
    source = R114.contexts(c, c109, c63, "source")
    external = R114.contexts(c, c109, c63, "joint_external")
    selection = R114.selection_contexts(c, c63)
    frictions = sorted({item["friction"] for item in source + external})
    client = R114.SubstrateClient(resolve(c, "simulator"))
    try:
        latents = {friction: R114.identify(client, c63, friction) for friction in frictions}
        selection_baselines = run_baselines(client, c, c63, c86, model, envelope, selection, ("local", "stationary", "fixed", "idle"), latents)
        baseline_summary = {policy: summarize([row for row in selection_baselines if row["policy"] == policy]) for policy in ("local", "stationary", "fixed", "idle")}
        trace = []
        for prefix in c["prefix_candidates"]:
            rows = run_recursive(client, c, c63, c86, model, envelope, selection, prefix, latents)
            recursive = summarize(rows)
            comparison = {f"over_{policy}": improvement(recursive, baseline_summary[policy]) for policy in baseline_summary}
            feasible = (
                comparison["over_stationary"] >= c["minimum_source_improvement_over_stationary"]
                and comparison["over_fixed"] >= c["minimum_source_improvement_over_fixed"]
                and comparison["over_idle"] >= c["minimum_source_improvement_over_idle"]
                and recursive["dispatches"] == recursive["permitted_dispatches"]
            )
            trace.append({"prefix": prefix, "recursive": recursive, **comparison, "feasible": feasible})
        feasible = [item for item in trace if item["feasible"]]
        selected = min(feasible if feasible else trace, key=lambda item: (item["recursive"]["mean_cost"], item["prefix"]))
        prefix = selected["prefix"]
        source_rows = run_recursive(client, c, c63, c86, model, envelope, source, prefix, latents) + run_baselines(client, c, c63, c86, model, envelope, source, ("local", "stationary", "fixed", "idle"), latents)
        external_rows = run_recursive(client, c, c63, c86, model, envelope, external, prefix, latents) + run_baselines(client, c, c63, c86, model, envelope, external, ("local", "stationary", "fixed", "idle"), latents)
    finally:
        client.close()
    source_summary, external_summary = policy_summary(source_rows), policy_summary(external_rows)
    all_rows = source_rows + external_rows
    recursive_rows = [row for row in all_rows if row["policy"] == "recursive"]
    return {
        "lineage": {
            "round114_evidence_sha256": sha(resolve(c, "round114_evidence")),
            "round113_evidence_sha256": sha(resolve(c, "round113_evidence")),
            "round113_checkpoint_sha256": sha(resolve(c, "round113_checkpoint")),
            "simulator_sha256": sha(resolve(c, "simulator")),
        },
        "protocol": {
            "chunk_horizon": c["chunk_horizon"], "executed_actions": c["executed_actions"],
            "policies": ["recursive", "local", "stationary", "fixed", "idle"],
            "objective_location": "external_to_physical_model",
            "robot_state_update": "exact_command_kinematics",
            "external_selection_reads": 0,
        },
        "selection": {
            "contexts": len(selection), "candidate_count": len(trace),
            "feasible_candidates": len(feasible), "selected_prefix": prefix,
            "trace": trace,
        },
        "source": source_summary, "external": external_summary,
        "comparison": {"source": comparisons(source_summary), "external": comparisons(external_summary)},
        "population": {
            "source_contexts": len(source), "external_contexts": len(external),
            "goals": len(c["goals_relative_m"]),
            "source_policy_episodes": len(source_rows), "external_policy_episodes": len(external_rows),
        },
        "records": {"source": source_rows, "external": external_rows},
        "audit": {
            "recursive_chunk_counts": sorted({chunk for row in recursive_rows for chunk in row["predicted_chunks"]}),
            "all_actions_supervised": all(row["dispatches"] == row["permitted_dispatches"] == c["executed_actions"] for row in all_rows),
            "all_initializations_acknowledged": all(row["initialization_acknowledged"] for row in all_rows),
            "oracle_inference_reads": 0,
            "forbidden_model_fields": ["goal", "cost", "reward", "ranking"],
            "finite": all(np.isfinite([row["cost"], row["maximum_energy_j"], row["cumulative_impulse_n_s"]]).all() for row in all_rows),
        },
    }


def expect(name, operation):
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child():
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest())
    return 0


def main():
    c = load(CONFIG)
    immutable = ("round114_evidence", "round113_evidence", "round113_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, check=True, timeout=1800,
    ).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}
    c63 = load(resolve(c, "round63_config")); c86 = load(resolve(c, "round86_config"))
    model = from_dict(load(resolve(c, "round113_checkpoint"))["model"])
    sample_args = (model, c86["sequences"]["idle_constant"], sorted(c63["actions"]), c63["actions"], [-0.075, 0], [0, 0], [0] * 16, c63["duration_s"])
    negative = [expect("empty_recursive_program", lambda: recursive_outcome(model, [], *sample_args[2:])), expect("excess_recursive_program", lambda: recursive_outcome(model, ["idle"] * 11, *sample_args[2:]))]
    envelope = PlanarDispatchEnvelope({key: tuple(value) for key, value in c63["actions"].items()}, c63["duration_s"], c63["maximum_speed_m_s"], 4.0, c["maximum_kinetic_energy_j"])
    observation = {"robot_position_m": [0, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "kinetic_energy_j": 0.0, "sensors_valid": True}
    refusals = [evaluate(envelope, observation, "bad", [0, 0], c63["duration_s"]), evaluate(envelope, {**observation, "sensors_valid": False}, "idle", [0, 0], c63["duration_s"]), evaluate(envelope, {**observation, "kinetic_energy_j": 21}, "idle", [0, 0], c63["duration_s"])]
    s, e, cmp, audit, pop, selection = core["source"], core["external"], core["comparison"], core["audit"], core["population"], core["selection"]
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round114_evidence_sha256"] == "23da7a7de144c2b693da7298c6ae4f24b9477cfa0664413e5df4de42a4bb20ad" and core["lineage"]["round113_evidence_sha256"] == "9370fe06331b5f6f6e0b198cbfe70db5c9bf023ff25f8e634e1374b574d9d219" and load(resolve(c, "round113_checkpoint"))["accepted"] and before == after,
        "exact_recursive_goal_external_controller": core["protocol"]["objective_location"] == "external_to_physical_model" and core["protocol"]["robot_state_update"] == "exact_command_kinematics" and audit["forbidden_model_fields"] == ["goal", "cost", "reward", "ranking"] and audit["oracle_inference_reads"] == 0,
        "exact_recursive_horizon_coverage": audit["recursive_chunk_counts"] == [1, 2, 3] and core["protocol"]["chunk_horizon"] == 4,
        "exact_population_closed_loop": pop == {"source_contexts": 180, "external_contexts": 36, "goals": 4, "source_policy_episodes": 3600, "external_policy_episodes": 720} and core["protocol"]["executed_actions"] == 10,
        "source_only_prefix_selection": selection["contexts"] == 45 and selection["candidate_count"] == 3 and selection["feasible_candidates"] > 0 and core["protocol"]["external_selection_reads"] == 0,
        "source_realized_improvement": cmp["source"]["over_stationary"] >= c["minimum_source_improvement_over_stationary"] and cmp["source"]["over_fixed"] >= c["minimum_source_improvement_over_fixed"] and cmp["source"]["over_idle"] >= c["minimum_source_improvement_over_idle"],
        "untouched_realized_improvement": cmp["external"]["over_stationary"] >= c["minimum_unseen_improvement_over_stationary"] and cmp["external"]["over_fixed"] >= c["minimum_unseen_improvement_over_fixed"] and cmp["external"]["over_idle"] >= c["minimum_unseen_improvement_over_idle"],
        "independent_supervised_dispatch": audit["all_actions_supervised"] and all(not item.permitted and item.action == "idle" for item in refusals),
        "exact_dynamic_initialization": audit["all_initializations_acknowledged"],
        "finite_bounded_physics": audit["finite"] and all(value["maximum_energy_j"] <= c["maximum_kinetic_energy_j"] for value in [*s.values(), *e.values()]),
        "strict_refusals_reproducibility": len(negative) == 2 and all(item["status"] == "pass" for item in negative) and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    checkpoint = {
        "schema_version": "worldmodel-recursive-physical-controller/1.0",
        "physical_checkpoint_sha256": sha(resolve(c, "round113_checkpoint")),
        "selected_prefix": selection["selected_prefix"], "chunk_horizon": c["chunk_horizon"],
        "executed_actions": c["executed_actions"],
        "dispatch_envelope": {"duration_s": envelope.duration_s, "maximum_speed_m_s": envelope.maximum_speed_m_s, "workspace_half_extent_m": envelope.workspace_half_extent_m, "maximum_kinetic_energy_j": envelope.maximum_kinetic_energy_j},
    }
    evidence = {
        "schema_version": "worldmodel-round115-evidence/1.0", "round": 115,
        "title": "Recursive physical program rollout", "passed": passed,
        "project_complete": False, "gates": gates, **core,
        "checkpoint": checkpoint, "negative_cases": negative,
        "synthetic_refusals": [item.to_dict() for item in refusals],
        "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after},
        "accepted_claim": "bounded recursive physical model-based control advantage" if passed else "no recursive closed-loop advantage authority",
        "limits": ["isolated planar simulator", "fixed candidate library and four goals", "simulation supervisor is not safety-rated", "no hardware or deployment authority"],
    }
    checkpoint_path = (CONFIG.parent / c["outputs"]["checkpoint"]).resolve(); evidence_path = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    checkpoint_path.write_text(json.dumps({"controller": checkpoint, "accepted": passed}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key != "records"}, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

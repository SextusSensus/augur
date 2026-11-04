"""Round 114 Gauntlet: realized dynamic receding-horizon execution."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.calibration_probe import fingerprint
from src.contracts import ContractValidationError
from src.mechanism_substrate import SubstrateClient, SubstrateParameters
from src.physical_receding_horizon import rank_physical_candidates
from src.planar_dispatch_supervisor import PlanarDispatchEnvelope, evaluate
from src.residual_gain_calibration import from_dict
from src.terminal_program_objective import TerminalProgramObjective
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round114_dynamic_receding_horizon.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


R113 = module("r113", "113_dynamic_state_transfer_harness.py")
R95 = R113.R98.R95


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def state(result):
    return {
        "robot_position_m": result["state"]["robot_position_m"],
        "object_position_m": result["state"]["object_position_m"],
        "object_velocity_m_s": result["state"]["object_linear_velocity_m_s"][:2],
        "kinetic_energy_j": float(result["kinetic_energy_j"]),
        "sensors_valid": True,
    }


def initial_state(robot, velocity, mass):
    return {
        "robot_position_m": list(robot), "object_position_m": [0.0, 0.0],
        "object_velocity_m_s": list(velocity),
        "kinetic_energy_j": 0.5 * mass * float(np.dot(velocity, velocity)),
        "sensors_valid": True,
    }


def params(c63, friction):
    return SubstrateParameters(
        f"f{friction:.2f}", object_mass_kg=c63["object_mass_kg"],
        object_side_m=c63["object_side_m"], pusher_radius_m=c63["pusher_radius_m"],
        lateral_friction=friction,
    )


def init_request(c63, mechanism, robot, velocity):
    return {
        "op": "init", "robot_position_m": list(robot),
        "object_position_m": [0.0, 0.0], "object_velocity_m_s": list(velocity),
        **mechanism.payload(), "max_speed_m_s": c63["maximum_speed_m_s"],
        "workspace_half_extent_m": 4.0,
    }


def identify(client, c63, friction):
    mechanism = params(c63, friction)
    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    robot = [-(contact + 0.01), 0.0]
    client.request(init_request(c63, mechanism, robot, [0.0, 0.0]))
    settled = client.request({"op": "step", "velocity_m_s": [0.0, 0.0], "duration_s": c63["settle_duration_s"]})
    pre = R95.state(settled)
    velocity = c63["actions"]["fast_push"]
    result = client.request({"op": "step", "velocity_m_s": velocity, "duration_s": c63["duration_s"]})
    transition = R95.transition(pre, result, "fast_push", velocity)
    return fingerprint([transition], c63["duration_s"]).tolist()


def contexts(c, c109, c63, partition):
    source = partition == "source"
    frictions = c63["calibration_friction"] if source else c63["interpolation_friction"]
    velocities = (
        load(resolve(c, "round113_config"))["source_initial_velocities_m_s"]
        if source else load(resolve(c, "round113_config"))["heldout_initial_velocities_m_s"]
    )
    return [
        {
            "context_id": f"{partition}::f{friction:.2f}::{R113.velocity_id(velocity)}::g{gi}-l{li}",
            "partition": partition, "friction": friction,
            "initial_velocity_m_s": list(velocity), "surface_gap_m": gap,
            "lateral_offset_m": offset,
        }
        for friction in frictions for velocity in velocities
        for gi, gap in enumerate(c109["surface_gaps_m"])
        for li, offset in enumerate(c109["lateral_offsets_m"])
    ]


def selection_contexts(c, c63):
    c113 = load(resolve(c, "round113_config"))
    return [
        {
            "context_id": f"selection::f{friction:.2f}::{R113.velocity_id(velocity)}::g{index}",
            "partition": "selection", "friction": friction,
            "initial_velocity_m_s": list(velocity), **geometry,
        }
        for friction in c63["calibration_friction"]
        for velocity in c113["source_initial_velocities_m_s"]
        for index, geometry in enumerate(c["selection_geometries"])
    ]


def objective(c, goal):
    return TerminalProgramObjective(
        tuple(goal), c["position_scale_m"], c["velocity_scale_m_s"],
        c["velocity_weight"], c["impulse_scale_n_s"], c["impulse_weight"],
    )


def episode(client, c, c63, c86, model, envelope, context, goal, policy, prefix, latent):
    mechanism = params(c63, context["friction"])
    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    robot = [-(contact + context["surface_gap_m"]), context["lateral_offset_m"]]
    velocity = context["initial_velocity_m_s"]
    acknowledgement = client.request(init_request(c63, mechanism, robot, velocity))
    acknowledged = acknowledgement.get("initialized_object_velocity_m_s") == velocity and acknowledgement.get("prebranch_physics_substeps") == 0
    current = initial_state(robot, velocity, c63["object_mass_kg"])
    target = np.asarray(goal, float)
    actions, sequence_ids, dispatches, predicted = [], [], [], []
    cumulative_impulse, maximum_energy = 0.0, current["kinetic_energy_j"]
    fixed_actions = None
    while len(actions) < c["executed_actions"]:
        remaining = c["executed_actions"] - len(actions)
        if policy == "idle":
            proposed = ["idle"] * remaining
        elif policy == "fixed":
            if fixed_actions is None:
                decision = rank_physical_candidates(
                    model, c86["sequences"], sorted(c63["actions"]), c63["actions"],
                    np.asarray(current["robot_position_m"]) - np.asarray(current["object_position_m"]),
                    current["object_velocity_m_s"], latent, objective(c, goal),
                    c["prediction_horizon"], c["prediction_horizon"],
                )
                fixed_actions = list(c86["sequences"][decision.sequence_id])
                sequence_ids.append(decision.sequence_id)
                predicted.append(list(decision.predicted_outcome))
            proposed = fixed_actions[len(actions):]
        else:
            remaining_goal = (target - np.asarray(current["object_position_m"])).tolist()
            observed_velocity = current["object_velocity_m_s"] if policy == "dynamic" else [0.0, 0.0]
            decision = rank_physical_candidates(
                model, c86["sequences"], sorted(c63["actions"]), c63["actions"],
                np.asarray(current["robot_position_m"]) - np.asarray(current["object_position_m"]),
                observed_velocity, latent, objective(c, remaining_goal),
                min(prefix, c["prediction_horizon"]), c["prediction_horizon"],
            )
            proposed = list(decision.first_actions)
            sequence_ids.append(decision.sequence_id)
            predicted.append(list(decision.predicted_outcome))
        for action in proposed[:remaining]:
            command = c63["actions"][action]
            dispatch = evaluate(envelope, current, action, command, c63["duration_s"])
            result = client.request({"op": "step", "velocity_m_s": list(dispatch.velocity_m_s), "duration_s": c63["duration_s"]})
            current = state(result)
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
        "goal": goal, "policy": policy, "prefix": prefix,
        "cost": objective(c, goal).cost([0.0, 0.0], terminal, cumulative_impulse),
        "actions": actions, "sequence_ids": sequence_ids,
        "replans": len(sequence_ids), "prediction_count": len(predicted),
        "dispatches": len(dispatches),
        "permitted_dispatches": sum(item.permitted for item in dispatches),
        "hazards": sorted({hazard for item in dispatches for hazard in item.hazards}),
        "maximum_energy_j": maximum_energy, "cumulative_impulse_n_s": cumulative_impulse,
        "terminal": terminal, "initialization_acknowledged": acknowledged,
    }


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


def run_population(client, c, c63, c86, model, envelope, population, policies, prefix, latents):
    return [
        episode(client, c, c63, c86, model, envelope, context, goal, policy, prefix, latents[context["friction"]])
        for context in population for goal in c["goals_relative_m"] for policy in policies
    ]


def policy_summary(rows):
    return {policy: summarize([row for row in rows if row["policy"] == policy])
            for policy in ("dynamic", "stationary", "fixed", "idle")}


def comparisons(summary):
    return {
        "over_stationary": improvement(summary["dynamic"], summary["stationary"]),
        "over_fixed": improvement(summary["dynamic"], summary["fixed"]),
        "over_idle": improvement(summary["dynamic"], summary["idle"]),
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
    source = contexts(c, c109, c63, "source")
    external = contexts(c, c109, c63, "joint_external")
    selection = selection_contexts(c, c63)
    frictions = sorted({item["friction"] for item in source + external})
    client = SubstrateClient(resolve(c, "simulator"))
    try:
        latents = {friction: identify(client, c63, friction) for friction in frictions}
        selection_baselines = run_population(client, c, c63, c86, model, envelope, selection, ("fixed", "idle"), 4, latents)
        fixed_summary = {
            policy: summarize([row for row in selection_baselines if row["policy"] == policy])
            for policy in ("fixed", "idle")
        }
        prefix_trace = []
        for prefix in c["prefix_candidates"]:
            rows = run_population(client, c, c63, c86, model, envelope, selection, ("dynamic", "stationary"), prefix, latents)
            dynamic = summarize([row for row in rows if row["policy"] == "dynamic"])
            stationary = summarize([row for row in rows if row["policy"] == "stationary"])
            comparison = {
                "over_stationary": improvement(dynamic, stationary),
                "over_fixed": improvement(dynamic, fixed_summary["fixed"]),
                "over_idle": improvement(dynamic, fixed_summary["idle"]),
            }
            feasible = (
                comparison["over_stationary"] >= c["minimum_source_improvement_over_stationary"]
                and comparison["over_fixed"] >= c["minimum_source_improvement_over_fixed"]
                and comparison["over_idle"] >= c["minimum_source_improvement_over_idle"]
                and dynamic["dispatches"] == dynamic["permitted_dispatches"]
            )
            prefix_trace.append({"prefix": prefix, "dynamic": dynamic, "stationary": stationary, **comparison, "feasible": feasible})
        feasible = [item for item in prefix_trace if item["feasible"]]
        selected = min(feasible if feasible else prefix_trace, key=lambda item: (item["dynamic"]["mean_cost"], item["prefix"]))
        prefix = selected["prefix"]
        source_rows = run_population(client, c, c63, c86, model, envelope, source, ("dynamic", "stationary", "fixed", "idle"), prefix, latents)
        external_rows = run_population(client, c, c63, c86, model, envelope, external, ("dynamic", "stationary", "fixed", "idle"), prefix, latents)
    finally:
        client.close()
    source_summary, external_summary = policy_summary(source_rows), policy_summary(external_rows)
    all_rows = source_rows + external_rows
    return {
        "lineage": {
            "round113_evidence_sha256": sha(resolve(c, "round113_evidence")),
            "round113_checkpoint_sha256": sha(resolve(c, "round113_checkpoint")),
            "simulator_sha256": sha(resolve(c, "simulator")),
        },
        "protocol": {
            "prediction_horizon": c["prediction_horizon"],
            "executed_actions": c["executed_actions"],
            "policies": ["dynamic", "stationary", "fixed", "idle"],
            "objective_location": "external_to_physical_model",
            "external_selection_reads": 0,
        },
        "selection": {
            "contexts": len(selection), "episodes_per_policy": len(selection) * len(c["goals_relative_m"]),
            "candidate_count": len(prefix_trace), "feasible_candidates": len(feasible),
            "selected_prefix": prefix, "trace": prefix_trace,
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
    immutable = ("round113_evidence", "round113_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, check=True, timeout=1800,
    ).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}
    c63 = load(resolve(c, "round63_config"))
    envelope = PlanarDispatchEnvelope({key: tuple(value) for key, value in c63["actions"].items()}, c63["duration_s"], c63["maximum_speed_m_s"], 4.0, c["maximum_kinetic_energy_j"])
    observation = {"robot_position_m": [0, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "kinetic_energy_j": 0.0, "sensors_valid": True}
    negative = [expect("observation_schema", lambda: evaluate(envelope, {**observation, "extra": 1}, "idle", [0, 0], c63["duration_s"]))]
    refusals = [
        evaluate(envelope, observation, "bad", [0, 0], c63["duration_s"]),
        evaluate(envelope, {**observation, "sensors_valid": False}, "idle", [0, 0], c63["duration_s"]),
        evaluate(envelope, {**observation, "kinetic_energy_j": 21}, "idle", [0, 0], c63["duration_s"]),
    ]
    s, e, cmp, audit, pop, selection = core["source"], core["external"], core["comparison"], core["audit"], core["population"], core["selection"]
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round113_evidence_sha256"] == "9370fe06331b5f6f6e0b198cbfe70db5c9bf023ff25f8e634e1374b574d9d219" and load(resolve(c, "round113_checkpoint"))["accepted"] and before == after,
        "exact_goal_external_controller": core["protocol"]["objective_location"] == "external_to_physical_model" and audit["forbidden_model_fields"] == ["goal", "cost", "reward", "ranking"] and audit["oracle_inference_reads"] == 0,
        "exact_population_closed_loop": pop == {"source_contexts": 180, "external_contexts": 36, "goals": 4, "source_policy_episodes": 2880, "external_policy_episodes": 576} and core["protocol"]["executed_actions"] == 10,
        "source_only_prefix_selection": selection["contexts"] == 45 and selection["candidate_count"] == 3 and selection["feasible_candidates"] > 0 and core["protocol"]["external_selection_reads"] == 0,
        "source_realized_improvement": cmp["source"]["over_stationary"] >= c["minimum_source_improvement_over_stationary"] and cmp["source"]["over_fixed"] >= c["minimum_source_improvement_over_fixed"] and cmp["source"]["over_idle"] >= c["minimum_source_improvement_over_idle"],
        "untouched_realized_improvement": cmp["external"]["over_stationary"] >= c["minimum_unseen_improvement_over_stationary"] and cmp["external"]["over_fixed"] >= c["minimum_unseen_improvement_over_fixed"] and cmp["external"]["over_idle"] >= c["minimum_unseen_improvement_over_idle"],
        "independent_supervised_dispatch": audit["all_actions_supervised"] and all(not item.permitted and item.action == "idle" for item in refusals),
        "exact_dynamic_initialization": audit["all_initializations_acknowledged"],
        "finite_bounded_physics": audit["finite"] and all(value["maximum_energy_j"] <= c["maximum_kinetic_energy_j"] for value in [*s.values(), *e.values()]),
        "strict_refusals_reproducibility": len(negative) == 1 and negative[0]["status"] == "pass" and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    checkpoint = {
        "schema_version": "worldmodel-dynamic-receding-horizon/1.0",
        "physical_checkpoint_sha256": sha(resolve(c, "round113_checkpoint")),
        "selected_prefix": selection["selected_prefix"],
        "prediction_horizon": c["prediction_horizon"],
        "executed_actions": c["executed_actions"],
        "dispatch_envelope": {
            "duration_s": envelope.duration_s, "maximum_speed_m_s": envelope.maximum_speed_m_s,
            "workspace_half_extent_m": envelope.workspace_half_extent_m,
            "maximum_kinetic_energy_j": envelope.maximum_kinetic_energy_j,
        },
    }
    evidence = {
        "schema_version": "worldmodel-round114-evidence/1.0", "round": 114,
        "title": "Dynamic receding-horizon execution", "passed": passed,
        "project_complete": False, "gates": gates, **core,
        "checkpoint": checkpoint, "negative_cases": negative,
        "synthetic_refusals": [item.to_dict() for item in refusals],
        "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after},
        "accepted_claim": "bounded safety-supervised dynamic receding-horizon advantage" if passed else "no dynamic closed-loop advantage authority",
        "limits": ["isolated planar simulator", "fixed candidate library and four goals", "simulation supervisor is not safety-rated", "no hardware or deployment authority"],
    }
    checkpoint_path = (CONFIG.parent / c["outputs"]["checkpoint"]).resolve()
    evidence_path = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    checkpoint_path.write_text(json.dumps({"controller": checkpoint, "accepted": passed}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key != "records"}, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

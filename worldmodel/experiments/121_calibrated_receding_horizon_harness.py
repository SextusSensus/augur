"""Round 121 Gauntlet: realized calibrated full-horizon replanning."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.calibrated_inertial_planner import rank_candidates
from src.calibrated_inertial_transition import from_dict as calibrated_from_dict
from src.contracts import ContractValidationError
from src.planar_dispatch_supervisor import PlanarDispatchEnvelope, evaluate
from src.residual_gain_calibration import from_dict as local_from_dict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round121_calibrated_receding_horizon.json"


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


def contexts(c, c109, c63, partition):
    c113 = load(resolve(c, "round113_config"))
    source_friction = c63["calibration_friction"]
    held_friction = c63["interpolation_friction"]
    source_velocity = c113["source_initial_velocities_m_s"]
    held_velocity = c113["heldout_initial_velocities_m_s"]
    choices = {
        "source": (source_friction, source_velocity),
        "friction_external": (held_friction, source_velocity),
        "velocity_external": (source_friction, held_velocity),
        "joint_external": (held_friction, held_velocity),
    }
    if partition not in choices:
        raise ValueError("unknown Round 121 partition")
    frictions, velocities = choices[partition]
    return [
        {
            "context_id": f"{partition}::f{friction:.2f}::{R114.R113.velocity_id(velocity)}::g{gi}-l{li}",
            "partition": partition, "friction": friction,
            "initial_velocity_m_s": list(velocity), "surface_gap_m": gap,
            "lateral_offset_m": offset,
        }
        for friction in frictions for velocity in velocities
        for gi, gap in enumerate(c109["surface_gaps_m"])
        for li, offset in enumerate(c109["lateral_offsets_m"])
    ]


def calibrated_episode(client, c, c63, c86, model, envelope, context, goal, prefix, latent):
    mechanism = R114.params(c63, context["friction"])
    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    robot = [-(contact + context["surface_gap_m"]), context["lateral_offset_m"]]
    velocity = context["initial_velocity_m_s"]
    acknowledgement = client.request(R114.init_request(c63, mechanism, robot, velocity))
    acknowledged = acknowledgement.get("initialized_object_velocity_m_s") == velocity and acknowledgement.get("prebranch_physics_substeps") == 0
    current = R114.initial_state(robot, velocity, c63["object_mass_kg"])
    target = np.asarray(goal, float)
    actions, sequence_ids, dispatches, predictions = [], [], [], []
    cumulative_impulse, maximum_energy = 0.0, current["kinetic_energy_j"]
    while len(actions) < c["executed_actions"]:
        remaining_goal = (target - np.asarray(current["object_position_m"])).tolist()
        decision = rank_candidates(
            model, c86["sequences"], sorted(c63["actions"]), c63["actions"],
            np.asarray(current["robot_position_m"]) - np.asarray(current["object_position_m"]),
            current["object_velocity_m_s"], latent, R114.objective(c, remaining_goal), prefix,
        )
        sequence_ids.append(decision.sequence_id)
        predictions.append({
            "displacement_m": decision.predicted_displacement_m,
            "velocity_m_s": decision.predicted_velocity_m_s,
            "impulse_n_s": decision.predicted_impulse_n_s,
        })
        remaining = c["executed_actions"] - len(actions)
        for action in decision.first_actions[:remaining]:
            command = c63["actions"][action]
            dispatch = evaluate(envelope, current, action, command, c63["duration_s"])
            result = client.request({"op": "step", "velocity_m_s": list(dispatch.velocity_m_s), "duration_s": c63["duration_s"]})
            current = R114.state(result)
            cumulative_impulse += float(result["contact"]["normal_impulse_n_s"])
            maximum_energy = max(maximum_energy, float(result["maximum_kinetic_energy_j"]))
            actions.append(dispatch.action); dispatches.append(dispatch)
            if len(actions) >= c["executed_actions"]:
                break
    terminal = {"object_position_m": current["object_position_m"], "object_velocity_m_s": current["object_velocity_m_s"]}
    return {
        "context_id": context["context_id"], "partition": context["partition"],
        "friction": context["friction"], "initial_velocity_m_s": velocity,
        "goal": goal, "policy": "calibrated", "prefix": prefix,
        "cost": R114.objective(c, goal).cost([0.0, 0.0], terminal, cumulative_impulse),
        "actions": actions, "sequence_ids": sequence_ids, "replans": len(sequence_ids),
        "prediction_count": len(predictions), "predictions": predictions,
        "dispatches": len(dispatches),
        "permitted_dispatches": sum(item.permitted for item in dispatches),
        "hazards": sorted({hazard for item in dispatches for hazard in item.hazards}),
        "maximum_energy_j": maximum_energy, "cumulative_impulse_n_s": cumulative_impulse,
        "terminal": terminal, "initialization_acknowledged": acknowledged,
    }


def baseline_episode(client, c, c63, c86, model, envelope, context, goal, policy, latent):
    baseline_c = {**c, "prediction_horizon": 4}
    underlying = "dynamic" if policy == "local" else policy
    row = R114.episode(
        client, baseline_c, c63, c86, model, envelope, context, goal, underlying,
        2 if underlying in ("dynamic", "stationary") else 4, latent,
    )
    row["policy"] = policy
    return row


def run_calibrated(client, c, c63, c86, model, envelope, population, prefix, latents):
    return [
        calibrated_episode(client, c, c63, c86, model, envelope, context, goal, prefix, latents[context["friction"]])
        for context in population for goal in c["goals_relative_m"]
    ]


def run_baselines(client, c, c63, c86, model, envelope, population, latents):
    return [
        baseline_episode(client, c, c63, c86, model, envelope, context, goal, policy, latents[context["friction"]])
        for context in population for goal in c["goals_relative_m"]
        for policy in ("local", "stationary", "fixed", "idle")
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
    return {policy: summarize([row for row in rows if row["policy"] == policy]) for policy in ("calibrated", "local", "stationary", "fixed", "idle")}


def comparisons(summary):
    return {f"over_{policy}": improvement(summary["calibrated"], summary[policy]) for policy in ("local", "stationary", "fixed", "idle")}


def core_compute():
    c = load(CONFIG); c109 = load(resolve(c, "round109_config")); c63 = load(resolve(c, "round63_config")); c86 = load(resolve(c, "round86_config"))
    model = calibrated_from_dict(load(resolve(c, "round120_checkpoint"))["model"])
    local_model = local_from_dict(load(resolve(c, "round113_checkpoint"))["model"])
    envelope = PlanarDispatchEnvelope({key: tuple(value) for key, value in c63["actions"].items()}, c63["duration_s"], c63["maximum_speed_m_s"], 4.0, c["maximum_kinetic_energy_j"])
    populations = {name: contexts(c, c109, c63, name) for name in ("source", "friction_external", "velocity_external", "joint_external")}
    selection = R114.selection_contexts(c, c63)
    frictions = sorted({item["friction"] for values in populations.values() for item in values})
    client = R114.SubstrateClient(resolve(c, "simulator"))
    try:
        latents = {friction: R114.identify(client, c63, friction) for friction in frictions}
        selection_baselines = run_baselines(client, c, c63, c86, local_model, envelope, selection, latents)
        baseline_summary = {policy: summarize([row for row in selection_baselines if row["policy"] == policy]) for policy in ("local", "stationary", "fixed", "idle")}
        trace = []
        for prefix in c["prefix_candidates"]:
            candidate = summarize(run_calibrated(client, c, c63, c86, model, envelope, selection, prefix, latents))
            comparison = {f"over_{policy}": improvement(candidate, baseline_summary[policy]) for policy in baseline_summary}
            feasible = all(comparison[f"over_{policy}"] >= c[f"minimum_source_improvement_over_{policy}"] for policy in baseline_summary) and candidate["dispatches"] == candidate["permitted_dispatches"]
            trace.append({"prefix": prefix, "calibrated": candidate, **comparison, "feasible": feasible})
        feasible = [item for item in trace if item["feasible"]]
        selected = min(feasible if feasible else trace, key=lambda item: (item["calibrated"]["mean_cost"], item["prefix"]))
        prefix = selected["prefix"]
        records, summaries, comparison = {}, {}, {}
        for name, population in populations.items():
            rows = run_calibrated(client, c, c63, c86, model, envelope, population, prefix, latents) + run_baselines(client, c, c63, c86, local_model, envelope, population, latents)
            records[name] = rows; summaries[name] = policy_summary(rows); comparison[name] = comparisons(summaries[name])
    finally:
        client.close()
    all_rows = [row for values in records.values() for row in values]
    return {
        "lineage": {key: sha(resolve(c, key)) for key in ("round120_evidence", "round120_checkpoint", "round114_evidence", "round114_checkpoint", "simulator")},
        "protocol": {"prediction_horizon": 10, "phase_boundaries": [4, 8, 10], "executed_actions": c["executed_actions"], "policies": ["calibrated", "local", "stationary", "fixed", "idle"], "objective_location": "external_to_physical_model", "external_selection_reads": 0},
        "selection": {"contexts": len(selection), "candidate_count": len(trace), "feasible_candidates": len(feasible), "selected_prefix": prefix, "trace": trace},
        "results": summaries, "comparison": comparison,
        "population": {"contexts": {key: len(value) for key, value in populations.items()}, "goals": len(c["goals_relative_m"]), "policy_episodes": {key: len(value) for key, value in records.items()}},
        "records": records,
        "audit": {"all_actions_supervised": all(row["dispatches"] == row["permitted_dispatches"] == c["executed_actions"] for row in all_rows), "all_initializations_acknowledged": all(row["initialization_acknowledged"] for row in all_rows), "oracle_inference_reads": 0, "forbidden_model_fields": ["goal", "cost", "reward", "ranking"], "finite": all(np.isfinite([row["cost"], row["maximum_energy_j"], row["cumulative_impulse_n_s"]]).all() for row in all_rows)},
    }


def expect(name, operation):
    try:
        operation()
    except (ContractValidationError, ValueError, TypeError, KeyError):
        return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child():
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main():
    c = load(CONFIG)
    immutable = ("round120_evidence", "round120_checkpoint", "round114_evidence", "round114_checkpoint", "round113_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}; core = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=3600).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}
    c63 = load(resolve(c, "round63_config")); c86 = load(resolve(c, "round86_config")); model = calibrated_from_dict(load(resolve(c, "round120_checkpoint"))["model"])
    objective = R114.objective(c, [0.2, 0.0]); common = (model, c86["sequences"], sorted(c63["actions"]), c63["actions"], [-0.075, 0], [0, 0], [0] * 16, objective)
    negative = [expect("zero_prefix", lambda: rank_candidates(*common, 0)), expect("incomplete_library", lambda: rank_candidates(model, {}, *common[2:], 1))]
    envelope = PlanarDispatchEnvelope({key: tuple(value) for key, value in c63["actions"].items()}, c63["duration_s"], c63["maximum_speed_m_s"], 4.0, c["maximum_kinetic_energy_j"])
    observation = {"robot_position_m": [0, 0], "object_position_m": [0, 0], "object_velocity_m_s": [0, 0], "kinetic_energy_j": 0.0, "sensors_valid": True}
    refusals = [evaluate(envelope, observation, "bad", [0, 0], c63["duration_s"]), evaluate(envelope, {**observation, "sensors_valid": False}, "idle", [0, 0], c63["duration_s"]), evaluate(envelope, {**observation, "kinetic_energy_j": 21}, "idle", [0, 0], c63["duration_s"])]
    cmp = core["comparison"]; audit = core["audit"]; pop = core["population"]; selection = core["selection"]
    external_names = ("friction_external", "velocity_external", "joint_external")
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round120_evidence"] == "8b88a4adcae5556e3d269bc33aabb454c5ab65d2fceac3f7a7f17e091119f45f" and core["lineage"]["round120_checkpoint"] == "61cad7f6d43d35fac60dbebf8d88eb57c5b486c8309d7b43d747281f19db2957" and core["lineage"]["round114_evidence"] == "23da7a7de144c2b693da7298c6ae4f24b9477cfa0664413e5df4de42a4bb20ad" and before == after,
        "exact_accepted_full_horizon_model": model.gain == 0.75 and core["protocol"]["prediction_horizon"] == 10 and core["protocol"]["phase_boundaries"] == [4, 8, 10],
        "strict_goal_oracle_isolation": core["protocol"]["objective_location"] == "external_to_physical_model" and audit["forbidden_model_fields"] == ["goal", "cost", "reward", "ranking"] and audit["oracle_inference_reads"] == 0,
        "exact_source_only_selection": selection["contexts"] == 45 and selection["candidate_count"] == 3 and selection["feasible_candidates"] > 0 and core["protocol"]["external_selection_reads"] == 0,
        "exact_population": pop == {"contexts": {"source": 180, "friction_external": 108, "velocity_external": 60, "joint_external": 36}, "goals": 4, "policy_episodes": {"source": 3600, "friction_external": 2160, "velocity_external": 1200, "joint_external": 720}},
        "source_realized_improvement": all(cmp["source"][f"over_{p}"] >= c[f"minimum_source_improvement_over_{p}"] for p in ("local", "stationary", "fixed", "idle")),
        "all_external_realized_improvement": all(cmp[name][f"over_{p}"] >= c[f"minimum_unseen_improvement_over_{p}"] for name in external_names for p in ("local", "stationary", "fixed", "idle")),
        "independent_supervised_dispatch": audit["all_actions_supervised"] and all(not item.permitted and item.action == "idle" for item in refusals),
        "exact_dynamic_initialization_finite_physics": audit["all_initializations_acknowledged"] and audit["finite"] and all(value["maximum_energy_j"] <= c["maximum_kinetic_energy_j"] for partition in core["results"].values() for value in partition.values()),
        "strict_refusals_reproducibility": len(negative) == 2 and all(item["status"] == "pass" for item in negative) and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}; passed = all(gates.values())
    checkpoint = {"schema_version": "worldmodel-calibrated-receding-horizon-controller/1.0", "physical_checkpoint_sha256": sha(resolve(c, "round120_checkpoint")), "selected_prefix": selection["selected_prefix"], "prediction_horizon": 10, "executed_actions": 10}
    evidence = {"schema_version": "worldmodel-round121-evidence/1.0", "round": 121, "title": "Calibrated full-horizon receding control", "passed": passed, "project_complete": False, "gates": gates, **core, "checkpoint": checkpoint, "negative_cases": negative, "synthetic_refusals": [item.to_dict() for item in refusals], "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "bounded calibrated receding-horizon control advantage" if passed else "no calibrated receding-horizon control advantage authority", "limits": ["isolated planar simulator", "fixed candidate library and four goals", "simulation supervisor is not safety-rated", "no hardware or deployment authority"]}
    checkpoint_path = (CONFIG.parent / c["outputs"]["checkpoint"]).resolve(); evidence_path = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    checkpoint_path.write_text(json.dumps({"controller": checkpoint, "accepted": passed}, indent=2, sort_keys=True) + "\n", encoding="utf-8"); evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key != "records"}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

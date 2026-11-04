"""Round 117 Gauntlet: depth-balanced phase-aware physical transition."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.phase_aware_physical_transition import core_payload, fit, from_dict, predict
from src.residual_gain_calibration import from_dict as base_from_dict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round117_phase_aware_transition.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


R116 = module("r116", "116_teacher_forced_closed_error_audit_harness.py")
R114, R113, R98, R97 = R116.R114, R116.R113, R116.R98, R116.R97


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def partition(friction_role, velocity_role):
    if friction_role == "source_friction" and velocity_role == "source_velocity":
        return "source"
    if friction_role == "source_friction": return "velocity_external"
    if velocity_role == "source_velocity": return "friction_external"
    return "joint_external"


def generate(c, c109, c63, c86):
    c113 = load(resolve(c, "round113_config"))
    friction_roles = [
        *(('source_friction', value) for value in c63['calibration_friction']),
        *(('heldout_friction', value) for value in c63['interpolation_friction']),
    ]
    velocity_roles = [
        *(('source_velocity', value) for value in c113['source_initial_velocities_m_s']),
        *(('heldout_velocity', value) for value in c113['heldout_initial_velocities_m_s']),
    ]
    names = tuple(sorted(c63["actions"])); contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    rows, acknowledgements = [], []
    client = R114.SubstrateClient(resolve(c, "simulator"))
    try:
        latents = {friction: R114.identify(client, c63, friction) for _, friction in friction_roles}
        for friction_role, friction in friction_roles:
            mechanism = R114.params(c63, friction); latent = latents[friction]
            for velocity_role, velocity_value in velocity_roles:
                velocity = [float(value) for value in velocity_value]; part = partition(friction_role, velocity_role)
                for gi, gap in enumerate(c109["surface_gaps_m"]):
                    for li, offset in enumerate(c109["lateral_offsets_m"]):
                        robot = [-(contact + gap), offset]
                        context_id = f"f{friction:.2f}::{R113.velocity_id(velocity)}::g{gi}-l{li}"
                        for sequence_id, sequence in sorted(c86["sequences"].items()):
                            ack = client.request(R114.init_request(c63, mechanism, robot, velocity))
                            acknowledgements.append(ack.get("initialized_object_velocity_m_s") == velocity and ack.get("prebranch_physics_substeps") == 0)
                            initial = R114.initial_state(robot, velocity, c63["object_mass_kg"])
                            states = {0: initial}; impulses = {0: 0.0}; current = initial; impulse = 0.0
                            for action_index, action in enumerate(sequence, 1):
                                result = client.request({"op": "step", "velocity_m_s": c63["actions"][action], "duration_s": c63["duration_s"]})
                                current = R114.state(result); impulse += float(result["contact"]["normal_impulse_n_s"])
                                if action_index in c["terminal_depths"]:
                                    states[action_index] = current; impulses[action_index] = impulse
                            for start, terminal in zip(c["training_depths"], c["terminal_depths"]):
                                pre, post = states[start], states[terminal]
                                chunk = sequence[start:terminal]
                                payload = {
                                    "robot_object_relative_m": (np.asarray(pre["robot_position_m"]) - np.asarray(pre["object_position_m"])).tolist(),
                                    "object_velocity_m_s": pre["object_velocity_m_s"],
                                    "progress": start / 10.0,
                                    "ordered_actions": R116.onehot(chunk, names),
                                    "episode_latent": latent,
                                    "valid_chunk_length": len(chunk),
                                }
                                local_target = [
                                    *(np.asarray(post["object_position_m"]) - np.asarray(pre["object_position_m"])),
                                    *post["object_velocity_m_s"], impulses[terminal] - impulses[start],
                                ]
                                cumulative_target = [*post["object_position_m"], *post["object_velocity_m_s"], impulses[terminal]]
                                rows.append({
                                    "row_id": f"{context_id}::{sequence_id}::s{start}",
                                    "group_id": f"{context_id}::s{start}", "context_id": context_id,
                                    "sequence_id": sequence_id, "partition": part, "friction": friction,
                                    "start_depth": start, "terminal_depth": terminal,
                                    "prior_position_m": pre["object_position_m"], "prior_impulse_n_s": impulses[start],
                                    "payload": payload, "target": local_target,
                                    "cumulative_target": cumulative_target,
                                })
    finally:
        client.close()
    return rows, {"trajectory_count": len(acknowledgements), "all_initializations_acknowledged": all(acknowledgements)}


def cumulative(rows, local_values):
    values = np.asarray(local_values).copy()
    values[:, :2] += np.asarray([row["prior_position_m"] for row in rows])
    values[:, 4] += np.asarray([row["prior_impulse_n_s"] for row in rows])
    return values


def evaluation_rows(rows):
    return [{**row, "target": row["cumulative_target"]} for row in rows]


def floor_for(c99, rows):
    ranges = []
    for group_id in sorted({row["group_id"] for row in rows}):
        group = [row for row in rows if row["group_id"] == group_id]
        for goal in c99["goals_relative_m"]:
            costs = [R98.cost(c99, goal, row["cumulative_target"]) for row in group]
            ranges.append(max(costs) - min(costs))
    return float(np.quantile([value for value in ranges if value > 1e-12], 0.1))


def summarize(c99, rows, local_values, floor):
    values = cumulative(rows, local_values); erows = evaluation_rows(rows)
    ranking = R98.ranking(c99, erows, values, floor); records = ranking.pop("records")
    ranking["records_sha256"] = hashlib.sha256(canonical_json(records)).hexdigest()
    return {"physical": R97.metrics(erows, values), "ranking": ranking}


def candidate_cv(c, c99, source, base, ridge, weight):
    values = np.zeros((len(source), 5))
    fold_trace = []
    for friction in sorted({row["friction"] for row in source}):
        train = [row for row in source if row["friction"] != friction]
        indices = [i for i, row in enumerate(source) if row["friction"] == friction]
        held = [source[i] for i in indices]
        model = fit(
            [row["payload"] for row in train], [row["target"] for row in train],
            [row["group_id"] for row in train], base, ridge=ridge,
            absolute_weight=weight, upstream_identity=sha(resolve(c, "round113_checkpoint")),
        )
        values[indices] = predict(model, [row["payload"] for row in held])
        fold_trace.append({"friction": friction, "rows": len(held)})
    depths = {}
    for terminal in c["terminal_depths"]:
        indices = [i for i, row in enumerate(source) if row["terminal_depth"] == terminal]
        selected = [source[i] for i in indices]; floor = floor_for(c99, selected)
        depths[str(terminal)] = summarize(c99, selected, values[indices], floor)
    feasible = all(
        item["physical"]["aggregate_error"] <= c["maximum_source_physical_error"]
        and item["ranking"]["normalized_regret"] <= c["maximum_source_ranking_regret"]
        for item in depths.values()
    )
    return {
        "ridge": ridge, "absolute_weight": weight, "depths": depths,
        "worst_depth_regret": max(item["ranking"]["normalized_regret"] for item in depths.values()),
        "worst_depth_physical": max(item["physical"]["aggregate_error"] for item in depths.values()),
        "aggregate_regret": float(np.mean([item["ranking"]["normalized_regret"] for item in depths.values()])),
        "aggregate_physical": float(np.mean([item["physical"]["aggregate_error"] for item in depths.values()])),
        "folds": fold_trace, "feasible": feasible, "values": values,
    }


def clean(candidate):
    return {key: value for key, value in candidate.items() if key != "values"}


def core_compute():
    c = load(CONFIG); c109 = load(resolve(c, "round109_config"))
    c63 = load(resolve(c, "round63_config")); c86 = load(resolve(c, "round86_config")); c99 = load(resolve(c, "round99_config"))
    base = base_from_dict(load(resolve(c, "round113_checkpoint"))["model"])
    rows, generation = generate(c, c109, c63, c86)
    source = [row for row in rows if row["partition"] == "source"]
    trace = [candidate_cv(c, c99, source, base, ridge, weight) for ridge in c["ridge_candidates"] for weight in c["absolute_consistency_weights"]]
    feasible = [candidate for candidate in trace if candidate["feasible"]]
    selected = min(
        feasible if feasible else trace,
        key=lambda item: (item["worst_depth_regret"], item["worst_depth_physical"], item["aggregate_regret"], item["aggregate_physical"], item["absolute_weight"], item["ridge"]),
    )
    model = fit(
        [row["payload"] for row in source], [row["target"] for row in source],
        [row["group_id"] for row in source], base, ridge=selected["ridge"],
        absolute_weight=selected["absolute_weight"], upstream_identity=sha(resolve(c, "round113_checkpoint")),
    )
    results = {"source": selected["depths"]}
    for part in ("velocity_external", "friction_external", "joint_external"):
        part_rows = [row for row in rows if row["partition"] == part]; local = predict(model, [row["payload"] for row in part_rows])
        results[part] = {}
        for terminal in c["terminal_depths"]:
            indices = [i for i, row in enumerate(part_rows) if row["terminal_depth"] == terminal]
            selected_rows = [part_rows[i] for i in indices]
            source_depth = [row for row in source if row["terminal_depth"] == terminal]
            results[part][str(terminal)] = summarize(c99, selected_rows, local[indices], floor_for(c99, source_depth))
    depth_counts = {part: {str(depth): sum(row["partition"] == part and row["terminal_depth"] == depth for row in rows) for depth in c["terminal_depths"]} for part in ("source", "velocity_external", "friction_external", "joint_external")}
    return {
        "lineage": {"round116_evidence_sha256": sha(resolve(c, "round116_evidence")), "round113_checkpoint_sha256": sha(resolve(c, "round113_checkpoint")), "simulator_sha256": sha(resolve(c, "simulator"))},
        "protocol": {"training_depths": c["training_depths"], "terminal_depths": c["terminal_depths"], "depth_balanced": True, "external_selection_reads": 0, "forbidden_inference_fields": ["goal", "cost", "reward", "ranking", "terminal_truth"]},
        "generation": generation,
        "population": {"rows": len(rows), "source_rows": len(source), "depth_partition_rows": depth_counts},
        "selection": {"candidate_count": len(trace), "feasible_candidates": len(feasible), "selected": clean(selected), "trace": [clean(item) for item in trace]},
        "results": results, "checkpoint": model.to_dict(), "checkpoint_sha256": artifact_sha256(model.to_dict()),
        "audit": {"oracle_inference_reads": 0, "finite": all(item["physical"]["finite"] for part in results.values() for item in part.values())},
    }


def expect(name, operation):
    try: operation()
    except (ContractValidationError, ValueError, TypeError, KeyError): return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child():
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main():
    c = load(CONFIG); immutable = ("round116_evidence", "round113_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}; core = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=1800).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}
    bad = copy.deepcopy(core["checkpoint"]); bad["ridge"] = 0
    sample = {"robot_object_relative_m": [0, 0], "object_velocity_m_s": [0, 0], "progress": 0.0, "ordered_actions": [[1,0,0,0,0,0,0]] * 10, "episode_latent": [0] * 16, "valid_chunk_length": 4}
    negative = [expect("goal_leak", lambda: core_payload({**sample, "goal": [0, 0]})), expect("bad_chunk_length", lambda: core_payload({**sample, "valid_chunk_length": 0})), expect("bad_checkpoint", lambda: from_dict(bad)), expect("empty_predict", lambda: predict(from_dict(core["checkpoint"]), []))]
    p, protocol, selection, results, audit = core["population"], core["protocol"], core["selection"], core["results"], core["audit"]
    source_pass = all(item["physical"]["aggregate_error"] <= c["maximum_source_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_source_ranking_regret"] for item in results["source"].values())
    external_pass = all(item["physical"]["aggregate_error"] <= c["maximum_unseen_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_unseen_ranking_regret"] and item["ranking"]["spearman"] >= c["minimum_unseen_ranking_spearman"] for part, depths in results.items() if part != "source" for item in depths.values())
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round116_evidence_sha256"] == "716ba7327e5ae37d2abf065dc9a954f198dc244a216aae3c03ce5f691b5e8405" and load(resolve(c, "round113_checkpoint"))["accepted"] and before == after,
        "exact_depth_balanced_population": protocol["depth_balanced"] and p["rows"] == 13824 and p["source_rows"] == 6480 and all(len(set(counts.values())) == 1 for counts in p["depth_partition_rows"].values()),
        "exact_phase_chunk_semantics": protocol["training_depths"] == [0,4,8] and protocol["terminal_depths"] == [4,8,10],
        "exact_source_selection": selection["candidate_count"] == 4 and selection["feasible_candidates"] > 0 and protocol["external_selection_reads"] == 0,
        "all_source_depth_authority": source_pass,
        "all_external_depth_authority": external_pass,
        "strict_goal_independent_runtime": protocol["forbidden_inference_fields"] == ["goal", "cost", "reward", "ranking", "terminal_truth"] and audit["oracle_inference_reads"] == 0,
        "strict_refusals_reproducibility": len(negative) == 4 and all(item["status"] == "pass" for item in negative) and audit["finite"] and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round117-evidence/1.0", "round": 117, "title": "Depth-balanced phase-aware transition", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "teacher-forced phase-aware physical transition authority at every depth" if passed else "no phase-aware transition authority", "limits": ["teacher-forced true-state evaluation", "isolated planar simulator", "fixed program depths and prescribed states", "no closed recursion, hardware, or deployment authority"]}
    checkpoint_path = (CONFIG.parent / c["outputs"]["checkpoint"]).resolve(); evidence_path = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    checkpoint_path.write_text(json.dumps({"model": core["checkpoint"], "accepted": passed}, indent=2, sort_keys=True) + "\n", encoding="utf-8"); evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in ("checkpoint", "selection")}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

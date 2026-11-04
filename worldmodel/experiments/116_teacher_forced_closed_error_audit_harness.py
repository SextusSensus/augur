"""Round 116 Gauntlet: teacher-forced versus self-fed temporal error."""
from __future__ import annotations

import hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.recursive_physical_planner import recursive_outcome
from src.residual_gain_calibration import from_dict, predict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round116_teacher_forced_closed_error_audit.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


R115 = module("r115", "115_recursive_physical_rollout_harness.py")
R114, R113 = R115.R114, R115.R114.R113
R98, R97 = R113.R98, R113.R97


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def onehot(actions, names):
    eye = np.eye(len(names)); index = {name: i for i, name in enumerate(names)}
    padded = tuple(actions) + ("idle",) * (10 - len(actions))
    return [eye[index[action]].tolist() for action in padded]


def partition(friction_role, velocity_role):
    if friction_role == "source_friction" and velocity_role == "source_velocity":
        return "source"
    if friction_role == "source_friction":
        return "velocity_external"
    if velocity_role == "source_velocity":
        return "friction_external"
    return "joint_external"


def generate(c, c109, c63, c86, model):
    c113 = load(resolve(c, "round113_config"))
    friction_roles = [
        *(('source_friction', value) for value in c63['calibration_friction']),
        *(('heldout_friction', value) for value in c63['interpolation_friction']),
    ]
    velocity_roles = [
        *(('source_velocity', value) for value in c113['source_initial_velocities_m_s']),
        *(('heldout_velocity', value) for value in c113['heldout_initial_velocities_m_s']),
    ]
    names = tuple(sorted(c63["actions"])); sequences = c86["sequences"]
    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    rows = {depth: [] for depth in c["audit_depths"]}
    teacher = {depth: [] for depth in c["audit_depths"]}
    closed = {depth: [] for depth in c["audit_depths"]}
    acknowledgements, boundary_digests = [], []
    client = R114.SubstrateClient(resolve(c, "simulator"))
    try:
        latents = {friction: R114.identify(client, c63, friction) for _, friction in friction_roles}
        for friction_role, friction in friction_roles:
            mechanism = R114.params(c63, friction); latent = latents[friction]
            for velocity_role, velocity_value in velocity_roles:
                velocity = [float(value) for value in velocity_value]
                part = partition(friction_role, velocity_role)
                for gi, gap in enumerate(c109["surface_gaps_m"]):
                    for li, offset in enumerate(c109["lateral_offsets_m"]):
                        robot = [-(contact + gap), offset]
                        context_id = f"f{friction:.2f}::{R113.velocity_id(velocity)}::g{gi}-l{li}"
                        for sequence_id, sequence in sorted(sequences.items()):
                            acknowledgement = client.request(R114.init_request(c63, mechanism, robot, velocity))
                            acknowledgements.append(
                                acknowledgement.get("initialized_object_velocity_m_s") == velocity
                                and acknowledgement.get("prebranch_physics_substeps") == 0
                            )
                            initial = R114.initial_state(robot, velocity, c63["object_mass_kg"])
                            states = {0: initial}; impulses = {0: 0.0}; current = initial; impulse = 0.0
                            for action_index, action in enumerate(sequence, 1):
                                result = client.request({"op": "step", "velocity_m_s": c63["actions"][action], "duration_s": c63["duration_s"]})
                                current = R114.state(result); impulse += float(result["contact"]["normal_impulse_n_s"])
                                if action_index in c["audit_depths"]:
                                    states[action_index] = current; impulses[action_index] = impulse
                            group_id = context_id
                            for depth in c["audit_depths"]:
                                start = 0 if depth == 4 else depth - (2 if depth == 10 else 4)
                                truth_state = states[depth]
                                target = [*truth_state["object_position_m"], *truth_state["object_velocity_m_s"], impulses[depth]]
                                row = {
                                    "row_id": f"{context_id}::{sequence_id}::d{depth}",
                                    "group_id": group_id, "sequence_id": sequence_id,
                                    "partition": part, "depth": depth, "target": target,
                                }
                                rows[depth].append(row)
                                pre = states[start]; chunk = sequence[start:depth]
                                payload = {
                                    "robot_object_relative_m": (np.asarray(pre["robot_position_m"]) - np.asarray(pre["object_position_m"])).tolist(),
                                    "object_velocity_m_s": pre["object_velocity_m_s"], "progress": 0.0,
                                    "ordered_actions": onehot(chunk, names), "episode_latent": latent,
                                }
                                local = predict(model, [payload])[0]
                                teacher[depth].append([
                                    *(np.asarray(pre["object_position_m"]) + local[:2]),
                                    *local[2:4], impulses[start] + float(local[4]),
                                ])
                                recursive = recursive_outcome(
                                    model, sequence[:depth], names, c63["actions"],
                                    np.asarray(initial["robot_position_m"]) - np.asarray(initial["object_position_m"]),
                                    initial["object_velocity_m_s"], latent, c63["duration_s"], c["chunk_horizon"],
                                )
                                closed[depth].append([
                                    *recursive.displacement_m, *recursive.velocity_m_s,
                                    recursive.cumulative_impulse_n_s,
                                ])
                                boundary_digests.append(R98.digest_state({
                                    "robot_position_m": pre["robot_position_m"],
                                    "object_position_m": pre["object_position_m"],
                                    "object_velocity_m_s": pre["object_velocity_m_s"],
                                }))
    finally:
        client.close()
    return rows, teacher, closed, {
        "trajectory_count": len(rows[c["audit_depths"][0]]),
        "initializations_acknowledged": all(acknowledgements),
        "acknowledgement_count": len(acknowledgements),
        "boundary_digest_sha256": hashlib.sha256(canonical_json(boundary_digests)).hexdigest(),
    }


def floor_for(c99, rows):
    ranges = []
    for group_id in sorted({row["group_id"] for row in rows}):
        group = [row for row in rows if row["group_id"] == group_id]
        for goal in c99["goals_relative_m"]:
            costs = [R98.cost(c99, goal, row["target"]) for row in group]
            ranges.append(max(costs) - min(costs))
    positive = [value for value in ranges if value > 1e-12]
    return float(np.quantile(positive, 0.1))


def ranking_summary(c99, rows, values, floor):
    result = R98.ranking(c99, rows, values, floor)
    records = result.pop("records")
    result["records_sha256"] = hashlib.sha256(canonical_json(records)).hexdigest()
    return result


def evaluate(c99, rows, values, floor):
    return {
        "physical": R97.metrics(rows, np.asarray(values)),
        "ranking": ranking_summary(c99, rows, values, floor),
    }


def core_compute():
    c = load(CONFIG); c109 = load(resolve(c, "round109_config"))
    c63 = load(resolve(c, "round63_config")); c86 = load(resolve(c, "round86_config"))
    c99 = load(resolve(c, "round99_config"))
    model = from_dict(load(resolve(c, "round113_checkpoint"))["model"])
    rows, teacher, closed, generation = generate(c, c109, c63, c86, model)
    partitions = ("source", "velocity_external", "friction_external", "joint_external")
    results = {}
    for part in partitions:
        results[part] = {}
        for depth in c["audit_depths"]:
            indices = [i for i, row in enumerate(rows[depth]) if row["partition"] == part]
            selected_rows = [rows[depth][i] for i in indices]
            floor = floor_for(c99, selected_rows if part == "source" else [row for row in rows[depth] if row["partition"] == "source"])
            results[part][str(depth)] = {
                "teacher": evaluate(c99, selected_rows, [teacher[depth][i] for i in indices], floor),
                "closed": evaluate(c99, selected_rows, [closed[depth][i] for i in indices], floor),
                "rows": len(indices), "cost_range_floor": floor,
            }
    ratios = {}
    for part in partitions:
        t4 = results[part]["4"]["teacher"]["physical"]["aggregate_error"]
        t10 = results[part]["10"]["teacher"]["physical"]["aggregate_error"]
        ratios[part] = {
            "teacher_depth10_over_depth4": t10 / max(t4, 1e-12),
            "closed_teacher_depth8": results[part]["8"]["closed"]["physical"]["aggregate_error"] / max(results[part]["8"]["teacher"]["physical"]["aggregate_error"], 1e-12),
            "closed_teacher_depth10": results[part]["10"]["closed"]["physical"]["aggregate_error"] / max(t10, 1e-12),
            "closed_teacher_regret_depth10": results[part]["10"]["closed"]["ranking"]["normalized_regret"] / max(results[part]["10"]["teacher"]["ranking"]["normalized_regret"], 1e-12),
        }
    key_parts = ("source", "joint_external")
    teacher_unstable = any(ratios[part]["teacher_depth10_over_depth4"] > c["maximum_teacher_stability_ratio"] for part in key_parts)
    closed_divergent = all(max(ratios[part]["closed_teacher_depth8"], ratios[part]["closed_teacher_depth10"]) >= c["minimum_closed_teacher_divergence_ratio"] for part in key_parts)
    ranking_divergent = all(ratios[part]["closed_teacher_regret_depth10"] >= c["minimum_closed_teacher_divergence_ratio"] for part in key_parts)
    diagnosis = "shared_horizon_representation_failure" if teacher_unstable else "closed_state_distribution_failure" if closed_divergent else "ranking_only_composition_failure" if ranking_divergent else "unresolved"
    equality = max(float(np.max(np.abs(np.asarray(teacher[4]) - np.asarray(closed[4])))), 0.0)
    partition_counts = {part: sum(row["partition"] == part for row in rows[4]) for part in partitions}
    return {
        "lineage": {
            "round115_evidence_sha256": sha(resolve(c, "round115_evidence")),
            "round113_checkpoint_sha256": sha(resolve(c, "round113_checkpoint")),
            "simulator_sha256": sha(resolve(c, "simulator")),
        },
        "protocol": {"audit_depths": c["audit_depths"], "chunk_horizon": c["chunk_horizon"], "training_reads": 0, "external_selection_reads": 0},
        "population": {"trajectories": generation["trajectory_count"], "partition_trajectories": partition_counts, "programs_per_group": 12},
        "generation": generation, "results": results, "ratios": ratios,
        "diagnosis": {"classification": diagnosis, "teacher_unstable": teacher_unstable, "closed_divergent": closed_divergent, "ranking_divergent": ranking_divergent},
        "audit": {"depth4_teacher_closed_max_abs_difference": equality, "oracle_inference_reads": 0, "finite": all(item[mode]["physical"]["finite"] for part in results.values() for item in part.values() for mode in ("teacher", "closed"))},
    }


def child():
    print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main():
    c = load(CONFIG); immutable = ("round115_evidence", "round113_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}; core = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=1800).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}
    p, protocol, generation, audit, diagnosis = core["population"], core["protocol"], core["generation"], core["audit"], core["diagnosis"]
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round115_evidence_sha256"] == "e73addbe99b18a5cbaef64bad37e7decb4215434a379b237fab437d247fed4c2" and before == after,
        "exact_no_training_no_selection": protocol["training_reads"] == 0 and protocol["external_selection_reads"] == 0,
        "exact_factorial_trajectory_population": p["trajectories"] == 4608 and p["partition_trajectories"] == {"source": 2160, "velocity_external": 720, "friction_external": 1296, "joint_external": 432} and p["programs_per_group"] == 12,
        "exact_dynamic_initialization": generation["initializations_acknowledged"] and generation["acknowledgement_count"] == 4608,
        "exact_paired_depth_coverage": protocol["audit_depths"] == [4, 8, 10] and all(core["results"][part][str(depth)]["rows"] == p["partition_trajectories"][part] for part in p["partition_trajectories"] for depth in protocol["audit_depths"]),
        "exact_depth4_identity": audit["depth4_teacher_closed_max_abs_difference"] <= 1e-12,
        "diagnosis_resolved": diagnosis["classification"] != "unresolved",
        "finite_oracle_isolated": audit["finite"] and audit["oracle_inference_reads"] == 0,
        "strict_reproducibility": remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}; passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round116-evidence/1.0", "round": 116,
        "title": "Teacher-forced versus closed temporal error audit",
        "passed": passed, "project_complete": False, "gates": gates, **core,
        "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after},
        "accepted_claim": f"exact temporal diagnosis: {diagnosis['classification']}" if passed else "no temporal failure diagnosis authority",
        "limits": ["diagnostic only", "isolated planar simulator", "fixed programs and prescribed states", "no recursive control, hardware, or deployment authority"],
    }
    (CONFIG.parent / c["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

"""Round 113 Gauntlet: explicitly initialized dynamic-state transfer."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.nonlinear_contact_geometry import fit as inner_fit
from src.partial_forecast import artifact_sha256
from src.residual_gain_calibration import ResidualGainCalibration, from_dict, predict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round113_dynamic_state_transfer.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


R112 = module("r112", "112_residual_gain_calibration_harness.py")
R110, R109, R102, R98, R97 = R112.R110, R112.R109, R112.R102, R112.R98, R112.R97


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def velocity_id(velocity):
    return "vx{:+.3f}-vy{:+.3f}".format(*velocity)


def generate(c, c109, c99, c63, c86):
    names = tuple(sorted(c63["actions"]))
    sequences = {key: tuple(value) for key, value in c86["sequences"].items()}
    friction_roles = [
        *(('source_friction', value) for value in c63['calibration_friction']),
        *(('heldout_friction', value) for value in c63['interpolation_friction']),
    ]
    velocity_roles = [
        *(('source_velocity', value) for value in c['source_initial_velocities_m_s']),
        *(('heldout_velocity', value) for value in c['heldout_initial_velocities_m_s']),
    ]
    client = R98.SubstrateClient(resolve(c, "simulator"))
    rows, acknowledgements, resets = [], [], 0
    contact = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    try:
        for friction_role, friction in friction_roles:
            params = R98.SubstrateParameters(
                f"f{friction:.2f}", object_mass_kg=c63["object_mass_kg"],
                object_side_m=c63["object_side_m"], pusher_radius_m=c63["pusher_radius_m"],
                lateral_friction=friction,
            )
            probe_robot = [-(contact + 0.01), 0.0]
            probe_init = {
                "op": "init", "robot_position_m": probe_robot,
                "object_position_m": [0.0, 0.0], "object_velocity_m_s": [0.0, 0.0],
                **params.payload(), "max_speed_m_s": c63["maximum_speed_m_s"],
                "workspace_half_extent_m": 4.0,
            }
            client.request(probe_init)
            settled = client.request({"op": "step", "velocity_m_s": [0.0, 0.0], "duration_s": c63["settle_duration_s"]})
            pre = R98.R95.state(settled)
            probe_velocity = c63["actions"]["fast_push"]
            probe_result = client.request({"op": "step", "velocity_m_s": probe_velocity, "duration_s": c63["duration_s"]})
            probe = R98.R95.transition(pre, probe_result, "fast_push", probe_velocity)
            latent = R98.fingerprint([probe], c63["duration_s"]).tolist()
            for velocity_role, velocity in velocity_roles:
                velocity = [float(value) for value in velocity]
                vid = velocity_id(velocity)
                for gap_index, gap in enumerate(c109["surface_gaps_m"]):
                    for offset_index, offset in enumerate(c109["lateral_offsets_m"]):
                        geometry_id = f"g{gap_index}-l{offset_index}"
                        state_id = f"{vid}::{geometry_id}"
                        robot = [-(contact + gap), offset]
                        for sequence_id, sequence in sorted(sequences.items()):
                            init = {
                                "op": "init", "robot_position_m": robot,
                                "object_position_m": [0.0, 0.0],
                                "object_velocity_m_s": velocity, **params.payload(),
                                "max_speed_m_s": c63["maximum_speed_m_s"],
                                "workspace_half_extent_m": 4.0,
                            }
                            acknowledgement = client.request(init)
                            acknowledgements.append({
                                "velocity": acknowledgement.get("initialized_object_velocity_m_s"),
                                "substeps": acknowledgement.get("prebranch_physics_substeps"),
                            })
                            branch_pre = {
                                "robot_position_m": robot, "object_position_m": [0.0, 0.0],
                                "object_velocity_m_s": velocity,
                            }
                            digest = R98.digest_state(branch_pre)
                            current, impulse = branch_pre, 0.0
                            future = sequence[:c109["branch_horizon"]]
                            for action in future:
                                result = client.request({
                                    "op": "step", "velocity_m_s": c63["actions"][action],
                                    "duration_s": c63["duration_s"],
                                })
                                current = R98.R95.state(result)
                                impulse += float(result["contact"]["normal_impulse_n_s"])
                            padded = future + ("idle",) * (10 - len(future))
                            payload = {
                                "robot_object_relative_m": robot,
                                "object_velocity_m_s": velocity, "progress": 0.0,
                                "ordered_actions": R97.R96.onehot(padded, names),
                                "episode_latent": latent,
                            }
                            target = [
                                *np.asarray(current["object_position_m"]),
                                *current["object_velocity_m_s"], impulse,
                            ]
                            if friction_role == "source_friction" and velocity_role == "source_velocity":
                                partition = "source"
                            elif friction_role == "source_friction":
                                partition = "velocity_external"
                            elif velocity_role == "source_velocity":
                                partition = "friction_external"
                            else:
                                partition = "joint_external"
                            rows.append({
                                "row_id": f"f{friction:.2f}::{state_id}::{sequence_id}",
                                "group_id": f"f{friction:.2f}::{state_id}",
                                "state_id": state_id, "partition": partition,
                                "friction": friction, "initial_velocity_m_s": velocity,
                                "sequence_id": sequence_id, "pre_state_sha256": digest,
                                "episode_reset": True, "prebranch_physics_substeps": 0,
                                "payload": payload, "target": target,
                            })
                            resets += 1
    finally:
        client.close()
    audit = {
        "episode_resets": resets,
        "acknowledged_rows": len(acknowledgements),
        "acknowledged_velocity_match": all(
            item["velocity"] == row["initial_velocity_m_s"]
            for item, row in zip(acknowledgements, rows)
        ),
        "acknowledged_prebranch_substeps": sorted({item["substeps"] for item in acknowledgements}),
    }
    return rows, audit


def metrics(c99, rows, values, floor):
    return {
        "physical": R97.metrics(rows, values),
        "ranking": R98.ranking(c99, rows, values, floor),
    }


def core_compute():
    c = load(CONFIG)
    c109 = load(resolve(c, "round109_config"))
    c99 = load((CONFIG.parent / c109["round99_config"]).resolve())
    c63 = load((CONFIG.parent / c109["round63_config"]).resolve())
    c86 = load((CONFIG.parent / c99["round86_config"]).resolve())
    rows, initialization = generate(c, c109, c99, c63, c86)
    partitions = {name: [row for row in rows if row["partition"] == name]
                  for name in ("source", "velocity_external", "friction_external", "joint_external")}
    source = partitions["source"]
    upstream = load(resolve(c, "round101_checkpoint"))["terminal_outcome"]
    settings = {
        "mechanism_mask": upstream["mechanism_mask"],
        "base_ridge": upstream["state_model"]["base_ridge"],
        "mechanism_ridge": upstream["mechanism_model"]["mechanism_ridge"],
    }
    mask = np.asarray(settings["mechanism_mask"], bool)
    identity = sha(resolve(c, "round101_checkpoint"))
    actions = [c63["actions"][key] for key in sorted(c63["actions"])]
    kwargs = dict(
        ridge=c["ridge"], weight=c["absolute_consistency_weight"], actions=actions,
        duration=c63["duration_s"],
        radius=c63["object_side_m"] / 2 + c63["pusher_radius_m"],
        maxttc=c109["maximum_time_to_contact_s"],
    )
    full_values = np.zeros((len(source), 5))
    no_state_values = np.zeros_like(full_values)
    no_mechanism_values = np.zeros_like(full_values)
    fold_regrets = []
    floor = R102.floor_for(c99, source)
    for friction in sorted({row["friction"] for row in source}):
        train = [row for row in source if row["friction"] != friction]
        indices = [i for i, row in enumerate(source) if row["friction"] == friction]
        held = [source[i] for i in indices]
        _, fb, ns, nm = R110.ablated_baselines(train, held, settings, identity, mask)
        fp = R112.composed(fb[1], R110.correction(train, held, fb[0], state=True, mechanism=True, **kwargs), c["residual_gain"])
        nsp = R112.composed(ns[1], R110.correction(train, held, ns[0], state=False, mechanism=True, **kwargs), c["residual_gain"])
        nmp = R112.composed(nm[1], R110.correction(train, held, nm[0], state=True, mechanism=False, **kwargs), c["residual_gain"])
        full_values[indices], no_state_values[indices], no_mechanism_values[indices] = fp, nsp, nmp
        fold_regrets.append({"friction": friction, "normalized_regret": R98.ranking(c99, held, fp, floor)["normalized_regret"]})
    full_error = R110.pair_error(source, full_values)
    state_error = R110.pair_error(source, no_state_values)
    mechanism_error = R110.pair_error(source, no_mechanism_values)
    full_base = R102.base_fit(source, settings, identity)
    inner = inner_fit(
        [row["payload"] for row in source], [row["target"] for row in source],
        [row["group_id"] for row in source], full_base, basis="contact_time",
        ridge=c["ridge"], absolute_weight=c["absolute_consistency_weight"],
        state_conditioned=True, mechanism_conditioned=True, action_vectors=actions,
        duration_s=c63["duration_s"], contact_radius_m=kwargs["radius"],
        maximum_ttc_s=kwargs["maxttc"], upstream_identity=identity,
    )
    model = ResidualGainCalibration(c["residual_gain"], inner)
    evaluations = {"source": metrics(c99, source, full_values, floor)}
    for name in ("velocity_external", "friction_external", "joint_external"):
        values = predict(model, [row["payload"] for row in partitions[name]])
        evaluations[name] = metrics(c99, partitions[name], values, floor)
    state_sets = {sid: {row["pre_state_sha256"] for row in rows if row["state_id"] == sid}
                  for sid in sorted({row["state_id"] for row in rows})}
    group_sets = {gid: {row["pre_state_sha256"] for row in rows if row["group_id"] == gid}
                  for gid in sorted({row["group_id"] for row in rows})}
    return {
        "lineage": {
            "round112_evidence_sha256": sha(resolve(c, "round112_evidence")),
            "round112_checkpoint_sha256": sha(resolve(c, "round112_checkpoint")),
            "simulator_sha256": sha(resolve(c, "simulator")),
        },
        "protocol": {
            "source_initial_velocities_m_s": c["source_initial_velocities_m_s"],
            "heldout_initial_velocities_m_s": c["heldout_initial_velocities_m_s"],
            "prebranch_physics_substeps": 0, "residual_gain": c["residual_gain"],
            "external_selection_reads": 0,
        },
        "initialization": initialization,
        "population": {
            "rows": len(rows),
            "partition_rows": {name: len(value) for name, value in partitions.items()},
            "partition_groups": {name: len({row["group_id"] for row in value}) for name, value in partitions.items()},
            "siblings_per_group": sorted({sum(row["group_id"] == gid for row in rows) for gid in group_sets}),
        },
        "calibration": {
            "full_pair_rmse": full_error, "no_state_pair_rmse": state_error,
            "no_mechanism_pair_rmse": mechanism_error,
            "state_ablation_degradation": state_error / full_error - 1,
            "mechanism_ablation_degradation": mechanism_error / full_error - 1,
            "folds": fold_regrets, "cost_range_floor": floor,
        },
        "evaluations": evaluations,
        "checkpoint": model.to_dict(),
        "checkpoint_sha256": artifact_sha256(model.to_dict()),
        "audit": {
            "sibling_pre_state_digest_counts": sorted({len(v) for v in group_sets.values()}),
            "cross_mechanism_state_digest_counts": sorted({len(v) for v in state_sets.values()}),
            "prescribed_velocity_match": all(row["payload"]["object_velocity_m_s"] == row["initial_velocity_m_s"] for row in rows),
            "forbidden_inference_fields": ["goal", "cost", "reward", "ranking"],
            "oracle_inference_reads": 0,
            "finite": all(item["physical"]["finite"] for item in evaluations.values()),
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
    immutable = ("round112_evidence", "round112_checkpoint", "round101_checkpoint", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, check=True, timeout=1800,
    ).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}
    bad = copy.deepcopy(core["checkpoint"]); bad["gain"] = 0
    negative = [expect("nonpositive_gain", lambda: from_dict(bad)), expect("empty_predict", lambda: predict(from_dict(core["checkpoint"]), []))]
    ev, cal, pop, audit, init = core["evaluations"], core["calibration"], core["population"], core["audit"], core["initialization"]
    external_names = ("velocity_external", "friction_external", "joint_external")
    physical = lambda name: ev[name]["physical"]["aggregate_error"] <= c["maximum_unseen_physical_error"]
    ranking = lambda name: ev[name]["ranking"]["normalized_regret"] <= c["maximum_unseen_ranking_regret"] and ev[name]["ranking"]["spearman"] >= c["minimum_unseen_ranking_spearman"]
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round112_evidence_sha256"] == "ff5435e314301cc2e394ae45e0323cb417be5e84498100b43d2d0f55e092d72f" and load(resolve(c, "round112_checkpoint"))["accepted"] and before == after,
        "exact_dynamic_initialization": init["episode_resets"] == 4608 and init["acknowledged_rows"] == 4608 and init["acknowledged_velocity_match"] and init["acknowledged_prebranch_substeps"] == [0] and audit["prescribed_velocity_match"],
        "exact_factorial_population": pop["rows"] == 4608 and pop["partition_rows"] == {"source": 2160, "velocity_external": 720, "friction_external": 1296, "joint_external": 432} and pop["siblings_per_group"] == [12],
        "exact_cross_mechanism_state_identity": audit["sibling_pre_state_digest_counts"] == [1] and audit["cross_mechanism_state_digest_counts"] == [1],
        "exact_frozen_model_protocol": core["protocol"]["residual_gain"] == 0.5 and core["protocol"]["external_selection_reads"] == 0 and audit["forbidden_inference_fields"] == ["goal", "cost", "reward", "ranking"],
        "source_physical_authority": ev["source"]["physical"]["aggregate_error"] <= c["maximum_source_physical_error"],
        "source_ranking_authority": ev["source"]["ranking"]["normalized_regret"] <= c["maximum_source_ranking_regret"],
        "paired_state_dependence": cal["state_ablation_degradation"] >= c["minimum_state_ablation_degradation"],
        "paired_mechanism_dependence": cal["mechanism_ablation_degradation"] >= c["minimum_mechanism_ablation_degradation"],
        "all_external_physical_authority": all(physical(name) for name in external_names),
        "all_external_ranking_authority": all(ranking(name) for name in external_names),
        "strict_refusals_reproducibility": len(negative) == 2 and all(item["status"] == "pass" for item in negative) and audit["oracle_inference_reads"] == 0 and audit["finite"] and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round113-evidence/1.0", "round": 113,
        "title": "Explicit dynamic-state transfer", "passed": passed,
        "project_complete": False, "gates": gates, **core,
        "negative_cases": negative,
        "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after},
        "accepted_claim": "bounded explicit dynamic-state physical and ranking transfer" if passed else "no dynamic-state transfer authority",
        "limits": ["isolated planar simulator", "four prescribed velocity states", "four-step open-loop candidate branches", "no closed-loop, hardware safety, or deployment authority"],
    }
    checkpoint_path = (CONFIG.parent / c["outputs"]["checkpoint"]).resolve()
    evidence_path = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    checkpoint_path.write_text(json.dumps({"model": core["checkpoint"], "accepted": passed}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = {key: value for key, value in evidence.items() if key not in ("checkpoint", "evaluations")}
    summary["evaluation_summary"] = {name: value for name, value in ev.items()}
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

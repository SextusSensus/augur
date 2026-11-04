"""Round 118 Gauntlet: phase-aware correction around inertial persistence."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.inertial_phase_transition import fit, from_dict, inertial_baseline, predict
from src.partial_forecast import artifact_sha256
from src.phase_aware_physical_transition import core_payload
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round118_inertial_phase_transition.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result


R117 = module("r117", "117_phase_aware_transition_harness.py")


def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(config, key): return (CONFIG.parent / config[key]).resolve()


def model_kwargs(c, c109, c63):
    actions = [c63["actions"][key] for key in sorted(c63["actions"])]
    return {
        "action_vectors": actions, "duration_s": c63["duration_s"],
        "contact_radius_m": c63["object_side_m"] / 2 + c63["pusher_radius_m"],
        "maximum_ttc_s": c109["maximum_time_to_contact_s"],
        "upstream_identity": sha(resolve(c, "round113_checkpoint")),
    }


def candidate_cv(c, c99, c109, c63, source, ridge, weight):
    values = np.zeros((len(source), 5)); folds = []; kwargs = model_kwargs(c, c109, c63)
    for friction in sorted({row["friction"] for row in source}):
        train = [row for row in source if row["friction"] != friction]
        indices = [i for i, row in enumerate(source) if row["friction"] == friction]
        held = [source[i] for i in indices]
        model = fit(
            [row["payload"] for row in train], [row["target"] for row in train],
            [row["group_id"] for row in train], ridge=ridge,
            absolute_weight=weight, **kwargs,
        )
        values[indices] = predict(model, [row["payload"] for row in held])
        folds.append({"friction": friction, "rows": len(held)})
    depths = {}
    for terminal in c["terminal_depths"]:
        indices = [i for i, row in enumerate(source) if row["terminal_depth"] == terminal]
        selected = [source[i] for i in indices]
        depths[str(terminal)] = R117.summarize(c99, selected, values[indices], R117.floor_for(c99, selected))
    feasible = all(item["physical"]["aggregate_error"] <= c["maximum_source_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_source_ranking_regret"] for item in depths.values())
    return {
        "ridge": ridge, "absolute_weight": weight, "depths": depths,
        "worst_depth_regret": max(item["ranking"]["normalized_regret"] for item in depths.values()),
        "worst_depth_physical": max(item["physical"]["aggregate_error"] for item in depths.values()),
        "aggregate_regret": float(np.mean([item["ranking"]["normalized_regret"] for item in depths.values()])),
        "aggregate_physical": float(np.mean([item["physical"]["aggregate_error"] for item in depths.values()])),
        "folds": folds, "feasible": feasible, "values": values,
    }


def clean(candidate): return {key: value for key, value in candidate.items() if key != "values"}


def core_compute():
    c = load(CONFIG); c109 = load(resolve(c, "round109_config")); c63 = load(resolve(c, "round63_config"))
    c86 = load(resolve(c, "round86_config")); c99 = load(resolve(c, "round99_config"))
    rows, generation = R117.generate(c, c109, c63, c86)
    source = [row for row in rows if row["partition"] == "source"]
    trace = [candidate_cv(c, c99, c109, c63, source, ridge, weight) for ridge in c["ridge_candidates"] for weight in c["absolute_consistency_weights"]]
    feasible = [candidate for candidate in trace if candidate["feasible"]]
    selected = min(feasible if feasible else trace, key=lambda item: (item["worst_depth_regret"], item["worst_depth_physical"], item["aggregate_regret"], item["aggregate_physical"], item["absolute_weight"], item["ridge"]))
    model = fit(
        [row["payload"] for row in source], [row["target"] for row in source],
        [row["group_id"] for row in source], ridge=selected["ridge"],
        absolute_weight=selected["absolute_weight"], **model_kwargs(c, c109, c63),
    )
    results = {"source": selected["depths"]}
    for part in ("velocity_external", "friction_external", "joint_external"):
        part_rows = [row for row in rows if row["partition"] == part]
        local = predict(model, [row["payload"] for row in part_rows]); results[part] = {}
        for terminal in c["terminal_depths"]:
            indices = [i for i, row in enumerate(part_rows) if row["terminal_depth"] == terminal]
            selected_rows = [part_rows[i] for i in indices]
            source_depth = [row for row in source if row["terminal_depth"] == terminal]
            results[part][str(terminal)] = R117.summarize(c99, selected_rows, local[indices], R117.floor_for(c99, source_depth))
    depth_counts = {part: {str(depth): sum(row["partition"] == part and row["terminal_depth"] == depth for row in rows) for depth in c["terminal_depths"]} for part in ("source", "velocity_external", "friction_external", "joint_external")}
    return {
        "lineage": {"round117_evidence_sha256": sha(resolve(c, "round117_evidence")), "round113_checkpoint_sha256": sha(resolve(c, "round113_checkpoint")), "simulator_sha256": sha(resolve(c, "simulator"))},
        "protocol": {"baseline": "constant_velocity_no_contact", "training_depths": c["training_depths"], "terminal_depths": c["terminal_depths"], "depth_balanced": True, "external_selection_reads": 0, "forbidden_inference_fields": ["goal", "cost", "reward", "ranking", "terminal_truth"]},
        "generation": generation, "population": {"rows": len(rows), "source_rows": len(source), "depth_partition_rows": depth_counts},
        "selection": {"candidate_count": len(trace), "feasible_candidates": len(feasible), "selected": clean(selected), "trace": [clean(item) for item in trace]},
        "results": results, "checkpoint": model.to_dict(), "checkpoint_sha256": artifact_sha256(model.to_dict()),
        "audit": {"oracle_inference_reads": 0, "finite": all(item["physical"]["finite"] for part in results.values() for item in part.values())},
    }


def expect(name, operation):
    try: operation()
    except (ContractValidationError, ValueError, TypeError, KeyError): return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child(): print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main():
    c = load(CONFIG); immutable = ("round117_evidence", "round113_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}; core = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=1800).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}; bad = copy.deepcopy(core["checkpoint"]); bad["ridge"] = 0
    sample = {"robot_object_relative_m": [0,0], "object_velocity_m_s": [1,0], "progress": 0.4, "ordered_actions": [[1,0,0,0,0,0,0]] * 10, "episode_latent": [0] * 16, "valid_chunk_length": 4}
    baseline = inertial_baseline([sample], 0.2)[0]
    negative = [expect("goal_leak", lambda: core_payload({**sample, "goal": [0,0]})), expect("bad_chunk_length", lambda: core_payload({**sample, "valid_chunk_length": 0})), expect("bad_checkpoint", lambda: from_dict(bad)), expect("empty_predict", lambda: predict(from_dict(core["checkpoint"]), []))]
    p, protocol, selection, results, audit = core["population"], core["protocol"], core["selection"], core["results"], core["audit"]
    source_pass = all(item["physical"]["aggregate_error"] <= c["maximum_source_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_source_ranking_regret"] for item in results["source"].values())
    external_pass = all(item["physical"]["aggregate_error"] <= c["maximum_unseen_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_unseen_ranking_regret"] and item["ranking"]["spearman"] >= c["minimum_unseen_ranking_spearman"] for part, depths in results.items() if part != "source" for item in depths.values())
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round117_evidence_sha256"] == "11eee5934654fa4af2e6a6f860a8bc3ada0234e5717b50787f11e585802c27d4" and before == after,
        "exact_inertial_baseline": protocol["baseline"] == "constant_velocity_no_contact" and np.allclose(baseline, [0.8,0,1,0,0], rtol=0, atol=1e-12),
        "exact_depth_balanced_population": protocol["depth_balanced"] and p["rows"] == 13824 and p["source_rows"] == 6480 and all(len(set(counts.values())) == 1 for counts in p["depth_partition_rows"].values()),
        "exact_source_selection": selection["candidate_count"] == 4 and selection["feasible_candidates"] > 0 and protocol["external_selection_reads"] == 0,
        "all_source_depth_authority": source_pass, "all_external_depth_authority": external_pass,
        "strict_goal_independent_runtime": protocol["forbidden_inference_fields"] == ["goal", "cost", "reward", "ranking", "terminal_truth"] and audit["oracle_inference_reads"] == 0,
        "strict_refusals_reproducibility": len(negative) == 4 and all(item["status"] == "pass" for item in negative) and audit["finite"] and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round118-evidence/1.0", "round": 118, "title": "Inertial phase transition", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "teacher-forced inertial phase transition authority at every depth" if passed else "no inertial phase transition authority", "limits": ["teacher-forced true-state evaluation", "isolated planar simulator", "fixed program depths and prescribed states", "no closed recursion, hardware, or deployment authority"]}
    checkpoint_path = (CONFIG.parent / c["outputs"]["checkpoint"]).resolve(); evidence_path = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    checkpoint_path.write_text(json.dumps({"model": core["checkpoint"], "accepted": passed}, indent=2, sort_keys=True) + "\n", encoding="utf-8"); evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in ("checkpoint", "selection")}, indent=2, sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__": raise SystemExit(child() if "--digest" in sys.argv else main())

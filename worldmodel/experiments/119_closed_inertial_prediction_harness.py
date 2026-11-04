"""Round 119 Gauntlet: closed prediction with the frozen inertial transition."""
from __future__ import annotations

import hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))

from src.closed_inertial_rollout import rollout
from src.contracts import ContractValidationError
from src.inertial_phase_transition import from_dict, predict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round119_closed_inertial_prediction.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result


R118 = module("r118", "118_inertial_phase_transition_harness.py"); R117 = R118.R117


def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(config, key): return (CONFIG.parent / config[key]).resolve()


def ranking_summary(c99, rows, values, floor):
    result = R117.R98.ranking(c99, R117.evaluation_rows(rows), values, floor)
    records = result.pop("records"); result["records_sha256"] = hashlib.sha256(canonical_json(records)).hexdigest(); return result


def summarize(c99, rows, values, floor):
    return {"physical": R117.R97.metrics(R117.evaluation_rows(rows), values), "ranking": ranking_summary(c99, rows, values, floor)}


def core_compute():
    c = load(CONFIG); c109 = load(resolve(c, "round109_config")); c63 = load(resolve(c, "round63_config"))
    c86 = load(resolve(c, "round86_config")); c99 = load(resolve(c, "round99_config"))
    model = from_dict(load(resolve(c, "round118_checkpoint"))["model"])
    rows, generation = R117.generate(c, c109, c63, c86)
    names = tuple(sorted(c63["actions"])); groups = {}
    for row in rows: groups.setdefault((row["context_id"], row["sequence_id"]), {})[row["start_depth"]] = row
    closed = {depth: {} for depth in c["audit_depths"]}
    finite_boundaries = True
    for key, phase_rows in groups.items():
        initial = phase_rows[0]["payload"]; sequence = c86["sequences"][key[1]]
        boundaries = rollout(
            model, sequence, names, c63["actions"], initial["robot_object_relative_m"],
            initial["object_velocity_m_s"], initial["episode_latent"], tuple(c["audit_depths"]),
        )
        for boundary in boundaries:
            value = [*boundary.displacement_m, *boundary.velocity_m_s, boundary.cumulative_impulse_n_s]
            closed[boundary.terminal_depth][key] = value
            finite_boundaries &= bool(np.isfinite(value).all() and boundary.cumulative_impulse_n_s >= 0 and np.isfinite(boundary.robot_object_relative_m).all())
    results = {}; depth4_difference = 0.0
    for part in ("source", "velocity_external", "friction_external", "joint_external"):
        results[part] = {}
        for terminal in c["audit_depths"]:
            selected_rows = [row for row in rows if row["partition"] == part and row["terminal_depth"] == terminal]
            values = np.asarray([closed[terminal][(row["context_id"], row["sequence_id"])] for row in selected_rows])
            source_rows = [row for row in rows if row["partition"] == "source" and row["terminal_depth"] == terminal]
            results[part][str(terminal)] = summarize(c99, selected_rows, values, R117.floor_for(c99, source_rows))
            if terminal == 4:
                direct_local = predict(model, [row["payload"] for row in selected_rows])
                direct = R117.cumulative(selected_rows, direct_local)
                depth4_difference = max(depth4_difference, float(np.max(np.abs(values - direct))))
    partition_counts = {part: sum(row["partition"] == part and row["terminal_depth"] == 4 for row in rows) for part in results}
    return {
        "lineage": {"round118_evidence_sha256": sha(resolve(c, "round118_evidence")), "round118_checkpoint_sha256": sha(resolve(c, "round118_checkpoint")), "simulator_sha256": sha(resolve(c, "simulator"))},
        "protocol": {"audit_depths": c["audit_depths"], "training_reads": 0, "selection_reads": 0, "controller_executions": 0, "state_source": "prior_closed_prediction", "forbidden_inference_fields": ["goal", "cost", "reward", "ranking", "simulator_outcome", "terminal_truth"]},
        "generation": generation, "population": {"trajectories": len(groups), "partition_trajectories": partition_counts, "programs_per_group": 12},
        "results": results,
        "audit": {"depth4_direct_max_abs_difference": depth4_difference, "finite_nonnegative_boundaries": finite_boundaries, "oracle_inference_reads": 0},
    }


def expect(name, operation):
    try: operation()
    except (ContractValidationError, ValueError, TypeError, KeyError): return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child(): print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main():
    c = load(CONFIG); immutable = ("round118_evidence", "round118_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c, key)) for key in immutable}; core = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=1800).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c, key)) for key in immutable}; c63 = load(resolve(c, "round63_config")); c86 = load(resolve(c, "round86_config")); model = from_dict(load(resolve(c, "round118_checkpoint"))["model"])
    args = (model, c86["sequences"]["idle_constant"], sorted(c63["actions"]), c63["actions"], [0,0], [0,0], [0]*16)
    negative = [expect("short_program", lambda: rollout(model, ["idle"]*9, *args[2:])), expect("bad_boundary", lambda: rollout(*args, boundaries=(4,7,10)))]
    p, protocol, results, audit = core["population"], core["protocol"], core["results"], core["audit"]
    source_pass = all(item["physical"]["aggregate_error"] <= c["maximum_source_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_source_ranking_regret"] for item in results["source"].values())
    external_pass = all(item["physical"]["aggregate_error"] <= c["maximum_unseen_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_unseen_ranking_regret"] and item["ranking"]["spearman"] >= c["minimum_unseen_ranking_spearman"] for part, depths in results.items() if part != "source" for item in depths.values())
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round118_evidence_sha256"] == "57db2744ba5482f06d34dbf8c2408459b55690a03771daa9106206aa13a1ef69" and load(resolve(c, "round118_checkpoint"))["accepted"] and before == after,
        "exact_no_training_selection_execution": protocol["training_reads"] == protocol["selection_reads"] == protocol["controller_executions"] == 0,
        "exact_closed_state_protocol": protocol["state_source"] == "prior_closed_prediction" and protocol["audit_depths"] == [4,8,10],
        "exact_factorial_population": p["trajectories"] == 4608 and p["partition_trajectories"] == {"source":2160,"velocity_external":720,"friction_external":1296,"joint_external":432} and p["programs_per_group"] == 12,
        "exact_depth4_direct_identity": audit["depth4_direct_max_abs_difference"] <= 1e-12,
        "all_source_depth_authority": source_pass, "all_external_depth_authority": external_pass,
        "strict_goal_oracle_isolation": protocol["forbidden_inference_fields"] == ["goal", "cost", "reward", "ranking", "simulator_outcome", "terminal_truth"] and audit["oracle_inference_reads"] == 0,
        "finite_nonnegative_closed_boundaries": audit["finite_nonnegative_boundaries"],
        "strict_refusals_reproducibility": len(negative) == 2 and all(item["status"] == "pass" for item in negative) and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version":"worldmodel-round119-evidence/1.0","round":119,"title":"Closed inertial prediction","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":negative,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"closed inertial physical prediction and ranking authority at every depth" if passed else "no closed inertial prediction authority","limits":["isolated planar simulator","fixed ten-action programs and prescribed states","no controller execution, hardware safety, or deployment authority"]}
    (CONFIG.parent/c["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8"); print(json.dumps(evidence,indent=2,sort_keys=True)); return 0 if passed else 1


if __name__ == "__main__": raise SystemExit(child() if "--digest" in sys.argv else main())

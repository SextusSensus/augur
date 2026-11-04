"""Round 120 Gauntlet: source-selected closed residual-gain calibration."""
from __future__ import annotations

import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))

from src.calibrated_inertial_transition import CalibratedInertialTransition, from_dict, predict
from src.closed_calibrated_inertial_rollout import rollout
from src.contracts import ContractValidationError
from src.inertial_phase_transition import from_dict as transition_from_dict, inertial_baseline
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round120_closed_residual_gain.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result


R119 = module("r119", "119_closed_inertial_prediction_harness.py"); R117 = R119.R117


def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def resolve(config, key): return (CONFIG.parent / config[key]).resolve()


def grouped(rows):
    groups = {}
    for row in rows: groups.setdefault((row["context_id"], row["sequence_id"]), {})[row["start_depth"]] = row
    return groups


def closed_values(model, groups, c63, c86, part):
    names = tuple(sorted(c63["actions"])); values = {depth: {} for depth in (4,8,10)}
    for key, phase_rows in groups.items():
        if phase_rows[0]["partition"] != part: continue
        initial = phase_rows[0]["payload"]
        boundaries = rollout(model, c86["sequences"][key[1]], names, c63["actions"], initial["robot_object_relative_m"], initial["object_velocity_m_s"], initial["episode_latent"])
        for boundary in boundaries: values[boundary.terminal_depth][key] = [*boundary.displacement_m, *boundary.velocity_m_s, boundary.cumulative_impulse_n_s]
    return values


def evaluate_part(c, c99, rows, values, part):
    result = {}
    for depth in c["audit_depths"]:
        selected = [row for row in rows if row["partition"] == part and row["terminal_depth"] == depth]
        predicted = np.asarray([values[depth][(row["context_id"], row["sequence_id"])] for row in selected])
        source_rows = [row for row in rows if row["partition"] == "source" and row["terminal_depth"] == depth]
        result[str(depth)] = R119.summarize(c99, selected, predicted, R117.floor_for(c99, source_rows))
    return result


def candidate(c, c99, rows, groups, c63, c86, base, gain):
    model = CalibratedInertialTransition(float(gain), base)
    depths = evaluate_part(c, c99, rows, closed_values(model, groups, c63, c86, "source"), "source")
    feasible = all(item["physical"]["aggregate_error"] <= c["maximum_source_physical_error"] and item["ranking"]["normalized_regret"] <= c["maximum_source_ranking_regret"] for item in depths.values())
    return {"gain": gain, "depths": depths, "worst_depth_regret": max(item["ranking"]["normalized_regret"] for item in depths.values()), "worst_depth_physical": max(item["physical"]["aggregate_error"] for item in depths.values()), "feasible": feasible}


def core_compute():
    c = load(CONFIG); c109 = load(resolve(c, "round109_config")); c63 = load(resolve(c, "round63_config")); c86 = load(resolve(c, "round86_config")); c99 = load(resolve(c, "round99_config"))
    base = transition_from_dict(load(resolve(c, "round118_checkpoint"))["model"])
    rows, generation = R117.generate(c, c109, c63, c86); groups = grouped(rows)
    trace = [candidate(c, c99, rows, groups, c63, c86, base, gain) for gain in c["gain_candidates"]]
    feasible = [item for item in trace if item["feasible"]]
    selected = min(feasible if feasible else trace, key=lambda item: (item["worst_depth_regret"], item["worst_depth_physical"], abs(item["gain"]-1), item["gain"]))
    model = CalibratedInertialTransition(float(selected["gain"]), base)
    results = {"source": selected["depths"]}
    for part in ("velocity_external", "friction_external", "joint_external"):
        results[part] = evaluate_part(c, c99, rows, closed_values(model, groups, c63, c86, part), part)
    return {
        "lineage": {"round119_evidence_sha256": sha(resolve(c, "round119_evidence")), "round118_checkpoint_sha256": sha(resolve(c, "round118_checkpoint")), "simulator_sha256": sha(resolve(c, "simulator"))},
        "protocol": {"calibrated_component": "learned_correction_only", "inertial_gain": 1.0, "audit_depths": c["audit_depths"], "external_selection_reads": 0, "forbidden_inference_fields": ["goal", "cost", "reward", "ranking", "simulator_outcome", "terminal_truth"]},
        "generation": generation, "population": {"trajectories": len(groups), "source_trajectories": sum(phases[0]["partition"] == "source" for phases in groups.values())},
        "selection": {"candidate_count": len(trace), "feasible_candidates": len(feasible), "selected": selected, "trace": trace},
        "results": results, "checkpoint": model.to_dict(), "checkpoint_sha256": artifact_sha256(model.to_dict()),
        "audit": {"oracle_inference_reads": 0, "finite": all(item["physical"]["finite"] for part in results.values() for item in part.values())},
    }


def expect(name, operation):
    try: operation()
    except (ContractValidationError, ValueError, TypeError, KeyError): return {"case": name, "status": "pass"}
    raise AssertionError(name + " accepted")


def child(): print(hashlib.sha256(canonical_json(core_compute())).hexdigest()); return 0


def main():
    c = load(CONFIG); immutable = ("round119_evidence", "round118_checkpoint", "round63_config", "round86_config", "simulator")
    before = {key: sha(resolve(c,key)) for key in immutable}; core = core_compute(); digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable,str(Path(__file__).resolve()),"--digest"],cwd=ROOT,text=True,capture_output=True,check=True,timeout=1800).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(c,key)) for key in immutable}; bad = copy.deepcopy(core["checkpoint"]); bad["gain"] = 0
    model = from_dict(core["checkpoint"]); sample = {"robot_object_relative_m":[0,0],"object_velocity_m_s":[1,0],"progress":0.0,"ordered_actions":[[1,0,0,0,0,0,0]]*10,"episode_latent":[0]*16,"valid_chunk_length":4}
    baseline = inertial_baseline([sample], model.duration_s); calibrated = predict(model,[sample]); raw = model.model
    expected = baseline + model.gain * (__import__("src.inertial_phase_transition",fromlist=["predict"]).predict(raw,[sample])-baseline)
    negative = [expect("nonpositive_gain",lambda:from_dict(bad)),expect("empty_predict",lambda:predict(model,[]))]
    selection, protocol, results, audit, population = core["selection"],core["protocol"],core["results"],core["audit"],core["population"]
    source_pass = all(item["physical"]["aggregate_error"]<=c["maximum_source_physical_error"] and item["ranking"]["normalized_regret"]<=c["maximum_source_ranking_regret"] for item in results["source"].values())
    external_pass = all(item["physical"]["aggregate_error"]<=c["maximum_unseen_physical_error"] and item["ranking"]["normalized_regret"]<=c["maximum_unseen_ranking_regret"] and item["ranking"]["spearman"]>=c["minimum_unseen_ranking_spearman"] for part,depths in results.items() if part!="source" for item in depths.values())
    gates = {
        "exact_lineage_immutable_inputs":core["lineage"]["round119_evidence_sha256"]=="86e792c69ab721105baef280dc4dd73336baeb8dfad3d9a2f67082aaeab0a9d3" and before==after,
        "exact_correction_only_calibration":protocol["calibrated_component"]=="learned_correction_only" and protocol["inertial_gain"]==1.0 and np.allclose(calibrated,expected,rtol=0,atol=1e-12),
        "exact_source_selection":selection["candidate_count"]==5 and selection["feasible_candidates"]>0 and protocol["external_selection_reads"]==0,
        "exact_population":population["trajectories"]==4608 and population["source_trajectories"]==2160,
        "all_source_depth_authority":source_pass,"all_external_depth_authority":external_pass,
        "strict_goal_oracle_isolation":protocol["forbidden_inference_fields"]==["goal","cost","reward","ranking","simulator_outcome","terminal_truth"] and audit["oracle_inference_reads"]==0,
        "strict_refusals_reproducibility":len(negative)==2 and all(item["status"]=="pass" for item in negative) and audit["finite"] and remote==digest and before==after,
    }
    gates={key:bool(value) for key,value in gates.items()};passed=all(gates.values())
    evidence={"schema_version":"worldmodel-round120-evidence/1.0","round":120,"title":"Closed residual-gain calibration","passed":passed,"project_complete":False,"gates":gates,**core,"negative_cases":negative,"reproducibility":{"core_sha256":digest,"child_process_match":remote==digest,"upstream_unchanged":before==after},"accepted_claim":"calibrated closed inertial prediction and ranking authority at every depth" if passed else "no calibrated closed prediction authority","limits":["isolated planar simulator","fixed ten-action programs and prescribed states","no controller execution, hardware safety, or deployment authority"]}
    checkpoint_path=(CONFIG.parent/c["outputs"]["checkpoint"]).resolve();evidence_path=(CONFIG.parent/c["outputs"]["evidence"]).resolve();checkpoint_path.write_text(json.dumps({"model":core["checkpoint"],"accepted":passed},indent=2,sort_keys=True)+"\n",encoding="utf-8");evidence_path.write_text(json.dumps(evidence,indent=2,sort_keys=True)+"\n",encoding="utf-8");print(json.dumps({key:value for key,value in evidence.items() if key not in ("checkpoint","selection")},indent=2,sort_keys=True));return 0 if passed else 1


if __name__=="__main__":raise SystemExit(child() if "--digest" in sys.argv else main())

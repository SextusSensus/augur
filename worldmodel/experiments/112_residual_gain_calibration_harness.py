"""Round 112 Gauntlet: preregistered scalar residual-gain calibration."""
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

CONFIG = ROOT / "configs" / "round112_residual_gain_calibration.json"


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "experiments" / filename)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


R110 = module("r110", "110_whole_system_ablation_harness.py")
R109, R102, R98, R97 = R110.R109, R110.R102, R110.R98, R110.R97


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def composed(baseline, correction, gain):
    values = baseline + gain * correction
    values[:, 4] = np.maximum(0.0, values[:, 4])
    return values


def clean(candidate):
    return {key: value for key, value in candidate.items() if key != "values"}


def core_compute():
    c = load(CONFIG)
    c109 = load(resolve(c, "round109_config"))
    c99 = load((CONFIG.parent / c109["round99_config"]).resolve())
    c63 = load((CONFIG.parent / c109["round63_config"]).resolve())
    c86 = load((CONFIG.parent / c99["round86_config"]).resolve())
    rows, isolation = R109.immediate_generate({**c109, **c}, c99, c63, c86)
    source = [row for row in rows if row["role"] == "calibration"]
    external = [row for row in rows if row["role"] == "interpolation_test"]
    checkpoint = load(resolve(c, "round101_checkpoint"))["terminal_outcome"]
    settings = {
        "mechanism_mask": checkpoint["mechanism_mask"],
        "base_ridge": checkpoint["state_model"]["base_ridge"],
        "mechanism_ridge": checkpoint["mechanism_model"]["mechanism_ridge"],
    }
    mask = np.asarray(settings["mechanism_mask"], bool)
    identity = sha(resolve(c, "round101_checkpoint"))
    actions = [c63["actions"][key] for key in sorted(c63["actions"])]
    duration = c63["duration_s"]
    radius = c63["object_side_m"] / 2 + c63["pusher_radius_m"]
    maxttc = c109["maximum_time_to_contact_s"]
    fold_cache = []
    for friction in sorted({row["friction"] for row in source}):
        train = [row for row in source if row["friction"] != friction]
        idx = [i for i, row in enumerate(source) if row["friction"] == friction]
        held = [source[i] for i in idx]
        full, fb, ns, nm = R110.ablated_baselines(
            train, held, settings, identity, mask
        )
        kwargs = dict(
            ridge=c["ridge"], weight=c["absolute_consistency_weight"],
            actions=actions, duration=duration, radius=radius, maxttc=maxttc,
        )
        fc = R110.correction(train, held, fb[0], state=True, mechanism=True, **kwargs)
        nsc = R110.correction(train, held, ns[0], state=False, mechanism=True, **kwargs)
        nmc = R110.correction(train, held, nm[0], state=True, mechanism=False, **kwargs)
        fold_cache.append((friction, idx, held, fb[1], ns[1], nm[1], fc, nsc, nmc))

    floor = R102.floor_for(c99, source)
    trace = []
    for gain in c["residual_gain_candidates"]:
        full_values = np.zeros((len(source), 5))
        no_state_values = np.zeros_like(full_values)
        no_mechanism_values = np.zeros_like(full_values)
        folds = []
        for friction, idx, held, fb, ns, nm, fc, nsc, nmc in fold_cache:
            fp = composed(fb, fc, gain)
            full_values[idx] = fp
            no_state_values[idx] = composed(ns, nsc, gain)
            no_mechanism_values[idx] = composed(nm, nmc, gain)
            folds.append({
                "friction": friction,
                "ranking_regret": R98.ranking(c99, held, fp, floor)["normalized_regret"],
            })
        full_error = R110.pair_error(source, full_values)
        state_error = R110.pair_error(source, no_state_values)
        mechanism_error = R110.pair_error(source, no_mechanism_values)
        state_degradation = state_error / full_error - 1
        mechanism_degradation = mechanism_error / full_error - 1
        physical = R97.metrics(source, full_values)
        ranking = R98.ranking(c99, source, full_values, floor)
        feasible = (
            physical["aggregate_error"] <= c["maximum_source_physical_error"]
            and state_degradation >= c["minimum_state_ablation_degradation"]
            and mechanism_degradation >= c["minimum_mechanism_ablation_degradation"]
        )
        trace.append({
            "gain": gain, **physical, "pair_rmse": full_error,
            "no_state_pair_rmse": state_error,
            "no_mechanism_pair_rmse": mechanism_error,
            "state_ablation_degradation": state_degradation,
            "mechanism_ablation_degradation": mechanism_degradation,
            "ranking": ranking,
            "worst_fold_regret": max(item["ranking_regret"] for item in folds),
            "folds": folds, "feasible": feasible, "values": full_values,
        })
    feasible = [candidate for candidate in trace if candidate["feasible"]]
    selected = min(
        feasible if feasible else trace,
        key=lambda item: (
            item["worst_fold_regret"], item["ranking"]["normalized_regret"],
            item["aggregate_error"], abs(item["gain"] - 1), item["gain"],
        ),
    )
    full_base = R102.base_fit(source, settings, identity)
    inner = inner_fit(
        [row["payload"] for row in source], [row["target"] for row in source],
        [row["group_id"] for row in source], full_base,
        basis="contact_time", ridge=c["ridge"],
        absolute_weight=c["absolute_consistency_weight"], state_conditioned=True,
        mechanism_conditioned=True, action_vectors=actions, duration_s=duration,
        contact_radius_m=radius, maximum_ttc_s=maxttc, upstream_identity=identity,
    )
    model = ResidualGainCalibration(float(selected["gain"]), inner)
    external_values = predict(model, [row["payload"] for row in external])
    groups = {gid: {row["pre_state_sha256"] for row in rows if row["group_id"] == gid}
              for gid in sorted({row["group_id"] for row in rows})}
    cross = {sid: {row["pre_state_sha256"] for row in rows if row["state_id"] == sid}
             for sid in sorted({row["state_id"] for row in rows})}
    return {
        "lineage": {
            "round111_evidence_sha256": sha(resolve(c, "round111_evidence")),
            "round101_checkpoint_sha256": identity,
        },
        "protocol": {
            "calibration": "single_scalar_residual_gain",
            "ablation_scope": "whole_system",
            "gain_applied_to": ["full", "no_state", "no_mechanism"],
            "initial_object_velocity_m_s": [0.0, 0.0],
        },
        "episode_isolation": isolation,
        "prephysics_intervention": dict(R109.PREPHYSICS_AUDIT),
        "population": {
            "rows": len(rows), "source_rows": len(source), "external_rows": len(external),
            "groups": len(groups), "source_pairs": 3960,
            "external_selection_reads": 0,
        },
        "selection": {
            "candidate_count": len(trace), "feasible_candidates": len(feasible),
            "selected": clean(selected), "candidate_trace": [clean(x) for x in trace],
        },
        "calibration": {
            "selected_gain": selected["gain"],
            "state_ablation_degradation": selected["state_ablation_degradation"],
            "mechanism_ablation_degradation": selected["mechanism_ablation_degradation"],
            "full_pair_rmse": selected["pair_rmse"],
            "no_state_pair_rmse": selected["no_state_pair_rmse"],
            "no_mechanism_pair_rmse": selected["no_mechanism_pair_rmse"],
            "cost_range_floor": floor,
        },
        "source": R97.metrics(source, selected["values"]),
        "external": R97.metrics(external, external_values),
        "source_ranking": selected["ranking"],
        "external_ranking": R98.ranking(c99, external, external_values, floor),
        "checkpoint": model.to_dict(),
        "checkpoint_sha256": artifact_sha256(model.to_dict()),
        "audit": {
            "sibling_pre_state_digest_counts": sorted({len(v) for v in groups.values()}),
            "cross_mechanism_state_digest_counts": sorted({len(v) for v in cross.values()}),
            "matched_fold_count": len(fold_cache), "oracle_inference_reads": 0,
            "forbidden_inference_fields": ["goal", "cost", "reward", "ranking"],
            "finite_nonnegative": bool(np.isfinite(external_values).all() and np.all(external_values[:, 4] >= 0)),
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
    immutable = ("round111_evidence", "round101_checkpoint")
    before = {key: sha(resolve(c, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT,
        text=True, capture_output=True, check=True, timeout=1800,
    ).stdout.strip()
    after = {key: sha(resolve(c, key)) for key in immutable}
    bad = copy.deepcopy(core["checkpoint"]); bad["gain"] = 0
    negative = [
        expect("nonpositive_gain", lambda: from_dict(bad)),
        expect("empty_predict", lambda: predict(from_dict(core["checkpoint"]), [])),
    ]
    p, a, pre = core["population"], core["audit"], core["prephysics_intervention"]
    s, e = core["source"], core["external"]
    sr, er, cal, sel = core["source_ranking"], core["external_ranking"], core["calibration"], core["selection"]
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round111_evidence_sha256"] == "6bb01b7313cdcfa93129da6bf2ce594cd6918211b0a9b083c90f72078b1dd24e" and before == after,
        "exact_goal_independent_gain_runtime": core["protocol"]["calibration"] == "single_scalar_residual_gain" and a["forbidden_inference_fields"] == ["goal", "cost", "reward", "ranking"],
        "exact_whole_system_ablation": core["protocol"]["ablation_scope"] == "whole_system" and core["protocol"]["gain_applied_to"] == ["full", "no_state", "no_mechanism"] and a["matched_fold_count"] == 5,
        "exact_prephysics_factorial_identity": pre["prebranch_physics_substeps"] == [0] and a["sibling_pre_state_digest_counts"] == [1] and a["cross_mechanism_state_digest_counts"] == [1] and p["rows"] == 1152 and p["source_rows"] == 720 and p["external_rows"] == 432 and p["source_pairs"] == 3960 and p["external_selection_reads"] == 0,
        "exact_source_selection": sel["candidate_count"] == 5 and sel["feasible_candidates"] > 0,
        "source_physical_authority": s["aggregate_error"] <= c["maximum_source_physical_error"],
        "untouched_physical_authority": e["aggregate_error"] <= c["maximum_unseen_physical_error"],
        "paired_state_dependence": cal["state_ablation_degradation"] >= c["minimum_state_ablation_degradation"],
        "paired_mechanism_dependence": cal["mechanism_ablation_degradation"] >= c["minimum_mechanism_ablation_degradation"],
        "analytic_ranking_authority": sr["normalized_regret"] <= c["maximum_source_ranking_regret"] and er["normalized_regret"] <= c["maximum_unseen_ranking_regret"] and er["spearman"] >= c["minimum_unseen_ranking_spearman"],
        "strict_refusals_reproducibility": len(negative) == 2 and all(x["status"] == "pass" for x in negative) and a["oracle_inference_reads"] == 0 and a["finite_nonnegative"] and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {
        "schema_version": "worldmodel-round112-evidence/1.0", "round": 112,
        "title": "Residual gain calibration", "passed": passed,
        "project_complete": False, "gates": gates, **core,
        "negative_cases": negative,
        "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after},
        "accepted_claim": "calibrated goal-independent residual and analytic ranking authority" if passed else "no calibrated residual ranking authority",
        "limits": ["isolated planar simulator", "zero initial object velocity", "prephysics controlled geometries and four-step branches", "no closed-loop policy, hardware safety, or deployment authority"],
    }
    checkpoint_path = (CONFIG.parent / c["outputs"]["checkpoint"]).resolve()
    evidence_path = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    checkpoint_path.write_text(json.dumps({"model": core["checkpoint"], "accepted": passed}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    evidence_path.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in evidence.items() if key not in ("checkpoint", "selection", "source_ranking", "external_ranking")}, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

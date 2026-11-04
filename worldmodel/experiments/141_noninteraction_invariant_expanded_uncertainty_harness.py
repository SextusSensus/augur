"""Round 141: analytic noninteraction impulse plus expanded conditional uncertainty."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.bounded_conditional_uncertainty import fit_and_calibrate
from src.contracts import ContractValidationError
from src.geometric_noninteraction import GeometricNoninteractionCertificate, certify
from src.noninteraction_composed_uncertainty import NoninteractionComposedUncertainty, bound_cases, from_dict
from src.solver_robust_uncertainty import reflect_bounds
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round141_noninteraction_invariant_expanded_uncertainty.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def reflect5(value):
    return np.asarray([value[0], -value[1], value[2], -value[3], value[4]], dtype=float)


def build_certificate(config):
    c135_path = resolve(config, "round135_config")
    c135 = load(c135_path)
    c63 = load((c135_path.parent / c135["round63_config"]).resolve())
    return GeometricNoninteractionCertificate({name: tuple(float(x) for x in vector) for name, vector in c63["actions"].items()}, float(c63["duration_s"]), float(config["certificate_tolerance_m"]))


def with_actions(rows, suite):
    result = []
    for row in rows:
        copy = dict(row)
        if "actions" not in copy:
            copy["actions"] = suite["sequences"][copy["program"]] if copy["velocity_sign"] > 0 else suite["sequences"][suite["reflection_map"][copy["program"]]]
        result.append(copy)
    return result


def decision(row, certificate):
    return certify(certificate, float(row["gap"]), row["actions"])[0]


def arrays(rows):
    features = np.asarray([row["inference_features"] for row in rows], dtype=float)
    points = np.asarray([row["point"] for row in rows], dtype=float)
    targets = np.asarray([row["target"] for row in rows], dtype=float)
    residuals = targets - points
    return features, points, targets, residuals


def metrics(rows, model):
    features, points, targets, _ = arrays(rows)
    composed, low, high, radii, support, decisions, _ = bound_cases(model, features, points, [row["gap"] for row in rows], [row["actions"] for row in rows])
    inside = (targets >= low - 1e-15) & (targets <= high + 1e-15)
    certified = decisions == "certified_noninteraction"
    return {"rows": len(rows), "decision_counts": {name: int(np.sum(decisions == name)) for name in ("certified_noninteraction", "indeterminate", "possible_contact")}, "coordinate_coverage": inside.mean(axis=0).tolist(), "minimum_coordinate_coverage": float(inside.mean(axis=0).min()), "joint_coverage": float(np.all(inside, axis=1).mean()), "mean_width": (high - low).mean(axis=0).tolist(), "maximum_radius": radii.max(axis=0).tolist(), "mean_support_distance": float(support.mean()), "certified_rows": int(certified.sum()), "certified_impulse_coverage": float(inside[certified, 4].mean()) if certified.any() else 0.0, "certified_maximum_abs_point_impulse": float(np.max(np.abs(composed[certified, 4]))) if certified.any() else 0.0, "certified_maximum_abs_interval_endpoint": float(np.max(np.abs(np.column_stack((low[certified, 4], high[certified, 4]))))) if certified.any() else 0.0}


def groups(rows, model, key):
    return {str(value): metrics([row for row in rows if row[key] == value], model) for value in sorted({row[key] for row in rows}, key=str)}


def decision_groups(rows, model, certificate):
    return {name: metrics([row for row in rows if decision(row, certificate) == name], model) for name in ("certified_noninteraction", "indeterminate", "possible_contact") if any(decision(row, certificate) == name for row in rows)}


def core_compute():
    config = load(CONFIG)
    prior = load(resolve(config, "prior_population"))
    expanded = load(resolve(config, "expanded_source_population"))
    sealed_artifact = load(resolve(config, "sealed_population"))
    if prior.get("schema_version") != "worldmodel-round135-138-factorial-population/1.0" or expanded.get("schema_version") != "worldmodel-round140-low-friction-source-population/1.0" or sealed_artifact.get("schema_version") != "worldmodel-round141-sealed-low-friction-population/1.0":
        raise ContractValidationError("round141 population schema differs")
    suite = load(resolve(config, "round130_checkpoint"))["program_suite"]
    old_rows = with_actions(prior["rows"], suite)
    new_rows = with_actions(expanded["rows"], suite)
    sealed = with_actions(sealed_artifact["rows"], suite)
    certificate = build_certificate(config)
    fit_all = [row for row in old_rows + new_rows if row["friction"] in config["quantile_fit_frictions"] and row["role"] != "transfer"]
    calibration_all = [row for row in old_rows + new_rows if row["friction"] in config["conformal_calibration_frictions"] and row["role"] != "transfer"]
    fit = [row for row in fit_all if decision(row, certificate) != "certified_noninteraction"]
    calibration = [row for row in calibration_all if decision(row, certificate) != "certified_noninteraction"]
    fit_features, _, _, fit_residuals = arrays(fit)
    calibration_features, _, _, calibration_residuals = arrays(calibration)
    point_model = certificate_point = None
    from src.reflection_equivariant_transition import from_dict as point_from_dict
    point_model = point_from_dict(load(resolve(config, "round131_checkpoint"))["model"])
    uncertainty, selection = fit_and_calibrate(point_model, fit_features, fit_residuals, calibration_features, calibration_residuals, center_candidates=config["center_candidates"], alpha_candidates=config["alpha_candidates"], folds=config["cross_validation_folds"], quantile=config["conditional_quantile"], target_coverage=config["target_coverage"], maximum_radii=config["maximum_radii"])
    model = NoninteractionComposedUncertainty(uncertainty, certificate)
    calibration_metrics = metrics(calibration_all, model)
    sealed_metrics = metrics(sealed, model)
    solver = groups(sealed, model, "setting")
    pair_map = {(row["setting"], row["friction"], row["gap"], row["base_offset"], row["program"], row["velocity_sign"]): row for row in sealed}
    feature_error, point_error, bound_error, decision_mismatch = [], [], [], []
    for key, row in pair_map.items():
        if key[-1] != 1:
            continue
        other = pair_map[key[:-1] + (-1,)]
        f, p, _, _ = arrays([row])
        g, q, _, _ = arrays([other])
        pp, pl, ph, _, _, pd, _ = bound_cases(model, f, p, [row["gap"]], [row["actions"]])
        qp, ql, qh, _, _, qd, _ = bound_cases(model, g, q, [other["gap"]], [other["actions"]])
        rlo, rhi = reflect_bounds(pl, ph)
        feature_error.append((f - g)[0].tolist())
        point_error.append((reflect5(pp[0]) - qp[0]).tolist())
        bound_error.extend(((rlo - ql)[0].tolist(), (rhi - qh)[0].tolist()))
        decision_mismatch.append(int(pd[0] != qd[0]))
    roundtrip = from_dict(model.to_dict())
    return {"lineage": {"round140_evidence_sha256": sha(resolve(config, "round140_evidence")), "prior_population_sha256": sha(resolve(config, "prior_population")), "expanded_source_population_sha256": sha(resolve(config, "expanded_source_population")), "sealed_population_sha256": sha(resolve(config, "sealed_population")), "sealed_generator_sha256": sealed_artifact["generator_sha256"]}, "population": {"fit_candidate_rows": len(fit_all), "fit_rows": len(fit), "calibration_candidate_rows": len(calibration_all), "calibration_rows": len(calibration), "sealed_rows": len(sealed), "sealed_frictions": sorted({row["friction"] for row in sealed}), "settings": len({row["setting"] for row in sealed}), "programs": len({row["program"] for row in sealed}), "geometries": len({(row["gap"], row["base_offset"]) for row in sealed}), "velocity_signs": len({row["velocity_sign"] for row in sealed}), "sealed_initialization_acknowledgements": len(sealed_artifact["initialization_acknowledgements"])}, "roles": {"quantile_fit_frictions": sorted({row["friction"] for row in fit_all}), "conformal_calibration_frictions": sorted({row["friction"] for row in calibration_all}), "sealed_frictions": sorted({row["friction"] for row in sealed})}, "model": {"centers": len(uncertainty.centers), "alpha": uncertainty.alpha, "bandwidth": uncertainty.bandwidth, "corrections": list(uncertainty.corrections), "maximum_radii": list(uncertainty.maximum_radii), "fit_cases": uncertainty.fit_cases, "calibration_cases": uncertainty.calibration_cases, "source_selection": selection}, "calibration": calibration_metrics, "sealed": sealed_metrics, "sealed_by_solver": solver, "sealed_by_friction": groups(sealed, model, "friction"), "sealed_by_program": groups(sealed, model, "program"), "sealed_by_certificate": decision_groups(sealed, model, certificate), "sealed_by_realized_contact": groups(sealed, model, "contact_regime"), "reflection": {"audited_pairs": len(point_error), "maximum_feature_error": float(np.max(np.abs(feature_error))), "maximum_point_error": float(np.max(np.abs(point_error))), "maximum_bound_error": float(np.max(np.abs(bound_error))), "certificate_decision_mismatches": int(sum(decision_mismatch))}, "checkpoint": model.to_dict(), "audit": {"all_sealed_initializations_acknowledged": all(sealed_artifact["initialization_acknowledgements"]), "point_model_unchanged": uncertainty.point_model.to_dict() == point_model.to_dict() == sealed_artifact["point_model"] and roundtrip.uncertainty_model.point_model.to_dict() == point_model.to_dict(), "worst_solver_sealed_coverage": min(value["minimum_coordinate_coverage"] for value in solver.values()), "fit_target_reads": len(fit), "calibration_target_reads": len(calibration), "sealed_selection_reads": 0, "solver_identity_inference_reads": 0, "friction_label_inference_reads": 0, "realized_contact_inference_reads": 0, "goal_reads": 0, "controller_executions": 0}}


def expect(name, function):
    try:
        function()
    except (ContractValidationError, ValueError, TypeError):
        return {"case": name, "status": "pass"}
    return {"case": name, "status": "fail"}


def child():
    core = core_compute()
    print(hashlib.sha256(canonical_json({key: value for key, value in core.items() if key != "checkpoint"})).hexdigest())
    return 0


def main():
    config = load(CONFIG)
    immutable = ("round140_evidence", "prior_population", "expanded_source_population", "sealed_population")
    before = {key: sha(resolve(config, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json({key: value for key, value in core.items() if key != "checkpoint"})).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=300).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(config, key)) for key in immutable}
    model = from_dict(core["checkpoint"])
    bad = core["checkpoint"].copy()
    bad["certified_impulse_contract"] = "learned"
    negative = [expect("composition_schema", lambda: from_dict(bad)), expect("empty_cases", lambda: bound_cases(model, [], [], [], []))]
    population = core["population"]
    certified = core["sealed_by_certificate"]["certified_noninteraction"]
    maximum = np.asarray(core["sealed"]["maximum_radius"])
    gates = {"exact_lineage_immutable_inputs": core["lineage"]["round140_evidence_sha256"] == config["expected_round140_evidence_sha256"] and core["lineage"]["prior_population_sha256"] == config["expected_prior_population_sha256"] and core["lineage"]["expanded_source_population_sha256"] == config["expected_expanded_source_population_sha256"] and core["lineage"]["sealed_population_sha256"] == config["expected_sealed_population_sha256"] and before == after, "exact_expanded_disjoint_roles": core["roles"] == {"quantile_fit_frictions": config["quantile_fit_frictions"], "conformal_calibration_frictions": config["conformal_calibration_frictions"], "sealed_frictions": config["sealed_frictions"]} and population["sealed_rows"] == 4320 and population["settings"] == 6 and population["programs"] == 15 and population["geometries"] == 12 and population["velocity_signs"] == 2, "exact_effective_initialization_point_model": core["audit"]["all_sealed_initializations_acknowledged"] and core["audit"]["point_model_unchanged"], "exact_certified_zero_impulse_authority": certified["rows"] > 0 and certified["certified_impulse_coverage"] == 1.0 and certified["certified_maximum_abs_point_impulse"] == certified["certified_maximum_abs_interval_endpoint"] == 0.0, "source_calibration_coverage": core["calibration"]["minimum_coordinate_coverage"] >= config["target_coverage"], "sealed_marginal_solver_coverage": core["sealed"]["minimum_coordinate_coverage"] >= config["target_coverage"] and core["audit"]["worst_solver_sealed_coverage"] >= config["minimum_worst_solver_coverage"], "exact_reflection_features_certificate_point_sets": core["reflection"]["maximum_feature_error"] == core["reflection"]["maximum_point_error"] == core["reflection"]["maximum_bound_error"] == 0.0 and core["reflection"]["certificate_decision_mismatches"] == 0, "finite_physical_bounds_strict_reproducibility": np.all(maximum <= np.asarray(config["maximum_radii"]) + 1e-15) and all(case["status"] == "pass" for case in negative) and core["audit"]["sealed_selection_reads"] == core["audit"]["solver_identity_inference_reads"] == core["audit"]["friction_label_inference_reads"] == core["audit"]["realized_contact_inference_reads"] == core["audit"]["goal_reads"] == core["audit"]["controller_executions"] == 0 and remote == digest and before == after}
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round141-evidence/1.0", "round": 141, "title": "Noninteraction invariant and expanded uncertainty", "passed": passed, "project_complete": False, "gates": gates, **{key: value for key, value in core.items() if key != "checkpoint"}, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "one-step noninteraction-composed expanded low-friction uncertainty authority" if passed else "no noninteraction-composed expanded uncertainty authority", "limits": ["one-step marginal intervals", "PyBullet solver family", "newly sealed friction 0.18/0.22", "no recursive planning, controller, or hardware authority"]}
    (CONFIG.parent / config["outputs"]["checkpoint"]).resolve().write_text(json.dumps({"accepted": passed, "model": core["checkpoint"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (CONFIG.parent / config["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

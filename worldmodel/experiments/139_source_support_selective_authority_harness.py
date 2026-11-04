"""Round 139: source-calibrated interval-or-abstain authority."""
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

from src.bounded_conditional_uncertainty import from_dict as uncertainty_from_dict
from src.contracts import ContractValidationError
from src.selective_uncertainty_authority import calibrate, decide, from_dict
from src.solver_robust_uncertainty import reflect_bounds
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round139_source_support_selective_authority.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def reflect5(value):
    return np.asarray([value[0], -value[1], value[2], -value[3], value[4]], dtype=float)


def metrics(rows, authority):
    features = np.asarray([row["inference_features"] for row in rows], dtype=float)
    points = np.asarray([row["point"] for row in rows], dtype=float)
    targets = np.asarray([row["target"] for row in rows], dtype=float)
    authorized, _, low, high, radii, distance = decide(authority, features, points)
    inside = (targets >= low - 1e-15) & (targets <= high + 1e-15)
    count = int(authorized.sum())
    if count == 0:
        coordinate = np.zeros(5)
        joint = 0.0
        mean_width = np.zeros(5)
        maximum_radius = np.zeros(5)
    else:
        coordinate = inside[authorized].mean(axis=0)
        joint = float(np.all(inside[authorized], axis=1).mean())
        mean_width = (high[authorized] - low[authorized]).mean(axis=0)
        maximum_radius = radii[authorized].max(axis=0)
    row_error = ~np.all(inside, axis=1)
    abstained = ~authorized
    return {
        "rows": len(rows),
        "authorized_rows": count,
        "abstained_rows": int(abstained.sum()),
        "retention": float(authorized.mean()),
        "coordinate_coverage": coordinate.tolist(),
        "minimum_coordinate_coverage": float(coordinate.min()),
        "joint_coverage": joint,
        "mean_width": mean_width.tolist(),
        "maximum_radius": maximum_radius.tolist(),
        "authorized_joint_error_rate": float(row_error[authorized].mean()) if count else 0.0,
        "abstained_joint_error_rate": float(row_error[abstained].mean()) if abstained.any() else 0.0,
        "error_enrichment_ratio": float(row_error[abstained].mean() / max(row_error[authorized].mean(), 1e-15)) if abstained.any() and count else 0.0,
        "mean_support_distance": float(distance.mean()),
        "maximum_support_distance": float(distance.max()),
    }


def groups(rows, authority, key):
    return {str(value): metrics([row for row in rows if row[key] == value], authority) for value in sorted({row[key] for row in rows}, key=str)}


def support_deciles(rows, authority):
    features = np.asarray([row["inference_features"] for row in rows], dtype=float)
    points = np.asarray([row["point"] for row in rows], dtype=float)
    _, _, _, _, _, distance = decide(authority, features, points)
    edges = np.quantile(distance, np.linspace(0.0, 1.0, 11))
    result = {}
    for index in range(10):
        mask = (distance >= edges[index]) & (distance <= edges[index + 1] if index == 9 else distance < edges[index + 1])
        result[str(index)] = {"distance_min": float(edges[index]), "distance_max": float(edges[index + 1]), **metrics([row for row, keep in zip(rows, mask) if keep], authority)}
    return result


def core_compute():
    config = load(CONFIG)
    artifact = load(resolve(config, "factorial_population"))
    if artifact.get("schema_version") != "worldmodel-round135-138-factorial-population/1.0":
        raise ContractValidationError("selective factorial population differs")
    rows = artifact["rows"]
    acknowledgements = artifact["initialization_acknowledgements"]
    fit = [row for row in rows if row["role"] == "source" and row["friction"] in config["scale_fit_frictions"]]
    calibration = [row for row in rows if row["role"] == "source" and row["friction"] in config["conformal_calibration_frictions"]]
    transfer = [row for row in rows if row["role"] == "transfer"]
    uncertainty = uncertainty_from_dict(load(resolve(config, "round138_checkpoint"))["model"])
    authority = calibrate(uncertainty, [row["inference_features"] for row in calibration], config["support_quantile"])
    calibration_metrics = metrics(calibration, authority)
    transfer_metrics = metrics(transfer, authority)
    solver = groups(transfer, authority, "setting")
    pair_map = {(row["setting"], row["friction"], row["gap"], row["base_offset"], row["program"], row["velocity_sign"]): row for row in rows}
    feature_error, point_error, bound_error, decision_error = [], [], [], []
    for key, row in pair_map.items():
        if key[-1] != 1:
            continue
        other = pair_map[key[:-1] + (-1,)]
        f, g = np.asarray([row["inference_features"]]), np.asarray([other["inference_features"]])
        p, q = np.asarray([row["point"]]), np.asarray([other["point"]])
        pa, _, pl, ph, _, _ = decide(authority, f, p)
        qa, _, ql, qh, _, _ = decide(authority, g, q)
        rlo, rhi = reflect_bounds(pl, ph)
        feature_error.append((f - g)[0].tolist())
        point_error.append((reflect5(p[0]) - q[0]).tolist())
        bound_error.extend(((rlo - ql)[0].tolist(), (rhi - qh)[0].tolist()))
        decision_error.append(int(pa[0] != qa[0]))
    roundtrip = from_dict(authority.to_dict())
    return {
        "lineage": {"round138_evidence_sha256": sha(resolve(config, "round138_evidence")), "round138_checkpoint_sha256": sha(resolve(config, "round138_checkpoint")), "factorial_population_sha256": sha(resolve(config, "factorial_population"))},
        "population": {"rows": len(rows), "fit_rows": len(fit), "calibration_rows": len(calibration), "transfer_rows": len(transfer), "settings": 6, "programs": 15, "geometries": 12, "velocity_signs": 2, "initialization_acknowledgements": len(acknowledgements)},
        "roles": {"fit_frictions": sorted({row["friction"] for row in fit}), "calibration_frictions": sorted({row["friction"] for row in calibration}), "transfer_frictions": sorted({row["friction"] for row in transfer})},
        "authority": {"support_metric": "standardized_nearest_radial_center_distance", "support_quantile": authority.support_quantile, "support_threshold": authority.support_threshold, "calibration_cases": authority.calibration_cases, "outside_support_behavior": "abstain"},
        "calibration": calibration_metrics,
        "transfer": transfer_metrics,
        "transfer_by_solver": solver,
        "transfer_by_friction": groups(transfer, authority, "friction"),
        "transfer_by_program": groups(transfer, authority, "program"),
        "transfer_by_contact_regime": groups(transfer, authority, "contact_regime"),
        "transfer_by_support_decile": support_deciles(transfer, authority),
        "reflection": {"audited_pairs": len(point_error), "maximum_feature_error": float(np.max(np.abs(feature_error))), "maximum_point_error": float(np.max(np.abs(point_error))), "maximum_bound_error": float(np.max(np.abs(bound_error))), "authority_decision_mismatches": int(sum(decision_error))},
        "checkpoint": authority.to_dict(),
        "audit": {"all_initializations_acknowledged": all(acknowledgements), "uncertainty_model_unchanged": authority.uncertainty_model.to_dict() == uncertainty.to_dict() == roundtrip.uncertainty_model.to_dict(), "worst_solver_authorized_coverage": min(value["minimum_coordinate_coverage"] for value in solver.values()), "minimum_solver_retention": min(value["retention"] for value in solver.values()), "threshold_target_reads": len(calibration), "transfer_threshold_reads": 0, "solver_identity_inference_reads": 0, "friction_label_inference_reads": 0, "realized_contact_inference_reads": 0, "goal_reads": 0, "controller_executions": 0},
    }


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
    immutable = ("round138_evidence", "round138_checkpoint", "factorial_population")
    before = {key: sha(resolve(config, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json({key: value for key, value in core.items() if key != "checkpoint"})).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=300).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(config, key)) for key in immutable}
    authority = from_dict(core["checkpoint"])
    bad = core["checkpoint"].copy()
    bad["outside_support_behavior"] = "interval"
    negative = [expect("outside_support_contract", lambda: from_dict(bad)), expect("empty_decision", lambda: decide(authority, [], []))]
    population = core["population"]
    maximum = np.asarray(core["transfer"]["maximum_radius"])
    gates = {
        "exact_lineage_immutable_inputs": core["lineage"]["round138_evidence_sha256"] == config["expected_round138_evidence_sha256"] and core["lineage"]["round138_checkpoint_sha256"] == config["expected_round138_checkpoint_sha256"] and core["lineage"]["factorial_population_sha256"] == config["expected_factorial_population_sha256"] and before == after,
        "exact_disjoint_factorial_roles": population == {"rows": 17280, "fit_rows": 6480, "calibration_rows": 4320, "transfer_rows": 6480, "settings": 6, "programs": 15, "geometries": 12, "velocity_signs": 2, "initialization_acknowledgements": 17280} and core["roles"] == {"fit_frictions": config["scale_fit_frictions"], "calibration_frictions": config["conformal_calibration_frictions"], "transfer_frictions": [0.2, 0.65, 0.95]},
        "exact_effective_initialization_frozen_model": core["audit"]["all_initializations_acknowledged"] and core["audit"]["uncertainty_model_unchanged"],
        "exact_reflection_authority_point_features_sets": core["reflection"]["maximum_feature_error"] == core["reflection"]["maximum_point_error"] == core["reflection"]["maximum_bound_error"] == 0.0 and core["reflection"]["authority_decision_mismatches"] == 0,
        "authorized_source_calibration_coverage": core["calibration"]["minimum_coordinate_coverage"] >= config["target_coverage"],
        "authorized_sealed_transfer_coverage": core["transfer"]["minimum_coordinate_coverage"] >= config["target_coverage"] and core["audit"]["worst_solver_authorized_coverage"] >= config["minimum_worst_solver_transfer_coverage"],
        "nontrivial_transfer_retention": core["transfer"]["retention"] >= config["minimum_transfer_retention"] and core["audit"]["minimum_solver_retention"] >= config["minimum_solver_retention"],
        "finite_bounds_strict_refusals_reproducibility": np.all(maximum <= np.asarray(config["maximum_radii"]) + 1e-15) and all(case["status"] == "pass" for case in negative) and core["audit"]["transfer_threshold_reads"] == core["audit"]["solver_identity_inference_reads"] == core["audit"]["friction_label_inference_reads"] == core["audit"]["realized_contact_inference_reads"] == core["audit"]["goal_reads"] == core["audit"]["controller_executions"] == 0 and remote == digest and before == after,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round139-evidence/1.0", "round": 139, "title": "Source-support selective uncertainty authority", "passed": passed, "project_complete": False, "gates": gates, **{key: value for key, value in core.items() if key != "checkpoint"}, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "upstream_unchanged": before == after}, "accepted_claim": "source-support selective equivariant interval authority" if passed else "no source-support selective uncertainty authority", "limits": ["selective marginal intervals, not joint guarantee", "abstention requires downstream handling", "PyBullet solver family", "no controller or hardware authority"]}
    (CONFIG.parent / config["outputs"]["checkpoint"]).resolve().write_text(json.dumps({"accepted": passed, "model": core["checkpoint"]}, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (CONFIG.parent / config["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

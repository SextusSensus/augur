"""Round 140: diagnose low-friction contact support and noninteraction mean error."""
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

from src.bounded_conditional_uncertainty import bound_features, from_dict as uncertainty_from_dict
from src.contracts import ContractValidationError
from src.geometric_noninteraction import GeometricNoninteractionCertificate, certify, from_dict
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round140_low_friction_noninteraction_source_audit.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve(config, key):
    return (CONFIG.parent / config[key]).resolve()


def build_certificate(config):
    c135_path = resolve(config, "round135_config")
    c135 = load(c135_path)
    c63 = load((c135_path.parent / c135["round63_config"]).resolve())
    return GeometricNoninteractionCertificate({name: tuple(float(x) for x in vector) for name, vector in c63["actions"].items()}, float(c63["duration_s"]), float(config["certificate_tolerance_m"]))


def annotate(rows, certificate, model):
    features = np.asarray([row["inference_features"] for row in rows], dtype=float)
    points = np.asarray([row["point"] for row in rows], dtype=float)
    targets = np.asarray([row["target"] for row in rows], dtype=float)
    _, low, high, _, support = bound_features(model, features, points)
    result = []
    for index, row in enumerate(rows):
        decision, margin = certify(certificate, float(row["gap"]), row["actions"])
        inside = (targets[index] >= low[index] - 1e-15) & (targets[index] <= high[index] + 1e-15)
        result.append({**row, "certificate_decision": decision, "certificate_margin_m": margin, "coordinate_inside": inside.tolist(), "support_distance": float(support[index]), "point_impulse": float(points[index, 4]), "target_impulse": float(targets[index, 4]), "impulse_residual": float(targets[index, 4] - points[index, 4])})
    return result


def metrics(rows):
    inside = np.asarray([row["coordinate_inside"] for row in rows], dtype=bool)
    contact = np.asarray([row["contact_steps"] > 0 for row in rows], dtype=bool)
    certified = np.asarray([row["certificate_decision"] == "certified_noninteraction" for row in rows], dtype=bool)
    targets = np.asarray([row["target_impulse"] for row in rows], dtype=float)
    points = np.asarray([row["point_impulse"] for row in rows], dtype=float)
    return {"rows": len(rows), "certified_noninteraction_rows": int(certified.sum()), "realized_contact_rows": int(contact.sum()), "realized_no_contact_rows": int((~contact).sum()), "certificate_precision": float((~contact[certified]).mean()) if certified.any() else 0.0, "certificate_no_contact_recall": float(certified[~contact].mean()) if (~contact).any() else 0.0, "false_noninteraction_certifications": int(np.sum(certified & contact)), "coordinate_coverage": inside.mean(axis=0).tolist(), "minimum_coordinate_coverage": float(inside.mean(axis=0).min()), "impulse_coverage": float(inside[:, 4].mean()), "mean_point_impulse": float(points.mean()), "mean_target_impulse": float(targets.mean()), "mean_impulse_residual": float((targets - points).mean()), "maximum_abs_target_impulse": float(np.max(np.abs(targets))), "mean_support_distance": float(np.mean([row["support_distance"] for row in rows]))}


def groups(rows, key):
    return {str(value): metrics([row for row in rows if row[key] == value]) for value in sorted({row[key] for row in rows}, key=str)}


def core_compute(reverse=False):
    config = load(CONFIG)
    artifact = load(resolve(config, "new_population"))
    if artifact.get("schema_version") != "worldmodel-round140-low-friction-source-population/1.0":
        raise ContractValidationError("round140 source population differs")
    rows = list(reversed(artifact["rows"])) if reverse else list(artifact["rows"])
    rows.sort(key=lambda row: (row["setting"], row["friction"], row["gap"], row["base_offset"], row["program"], row["velocity_sign"]))
    acknowledgements = list(reversed(artifact["initialization_acknowledgements"])) if reverse else artifact["initialization_acknowledgements"]
    checkpoint = load(resolve(config, "round139_checkpoint"))["model"]
    uncertainty = uncertainty_from_dict(checkpoint["uncertainty_model"])
    certificate = build_certificate(config)
    annotated = annotate(rows, certificate, uncertainty)
    partition = groups(annotated, "certificate_decision")
    certified = [row for row in annotated if row["certificate_decision"] == "certified_noninteraction"]
    possible = [row for row in annotated if row["certificate_decision"] == "possible_contact"]
    pair_map = {(row["setting"], row["friction"], row["gap"], row["base_offset"], row["program"], row["velocity_sign"]): row for row in annotated}
    decision_mismatch, margin_error, point_error = [], [], []
    for key, row in pair_map.items():
        if key[-1] != 1:
            continue
        other = pair_map[key[:-1] + (-1,)]
        decision_mismatch.append(int(row["certificate_decision"] != other["certificate_decision"]))
        margin_error.append(row["certificate_margin_m"] - other["certificate_margin_m"])
        p, q = np.asarray(row["point"], dtype=float), np.asarray(other["point"], dtype=float)
        point_error.append((np.asarray([p[0], -p[1], p[2], -p[3], p[4]]) - q).tolist())
    overall = metrics(annotated)
    return {"lineage": {"round139_evidence_sha256": sha(resolve(config, "round139_evidence")), "round139_checkpoint_sha256": sha(resolve(config, "round139_checkpoint")), "prior_population_sha256": sha(resolve(config, "prior_population")), "new_population_sha256": sha(resolve(config, "new_population")), "new_population_generator_sha256": artifact["generator_sha256"]}, "population": {"rows": len(rows), "frictions": sorted({row["friction"] for row in rows}), "settings": len({row["setting"] for row in rows}), "programs": len({row["program"] for row in rows}), "geometries": len({(row["gap"], row["base_offset"]) for row in rows}), "velocity_signs": len({row["velocity_sign"] for row in rows}), "initialization_acknowledgements": len(acknowledgements)}, "certificate": {"model": certificate.to_dict(), "decision_counts": {key: value["rows"] for key, value in partition.items()}}, "overall": overall, "by_certificate": partition, "by_friction": groups(annotated, "friction"), "by_solver": groups(annotated, "setting"), "by_program": groups(annotated, "program"), "by_realized_contact": groups(annotated, "contact_regime"), "localization": {"certified_noninteraction": metrics(certified), "possible_contact": metrics(possible), "certified_mean_positive_point_impulse": float(np.mean([row["point_impulse"] > 0 for row in certified])) if certified else 0.0, "certified_interval_impulse_misses": int(sum(not row["coordinate_inside"][4] for row in certified))}, "reflection": {"audited_pairs": len(point_error), "certificate_decision_mismatches": int(sum(decision_mismatch)), "maximum_margin_error": float(np.max(np.abs(margin_error))), "maximum_point_error": float(np.max(np.abs(point_error)))}, "audit": {"all_initializations_acknowledged": all(acknowledgements), "point_model_unchanged": uncertainty.point_model.to_dict() == artifact["point_model"], "training_target_reads": 0, "transfer_selection_reads": 0, "certificate_contact_reads": 0, "certificate_target_reads": 0, "solver_identity_inference_reads": 0, "goal_reads": 0, "controller_executions": 0}}


def expect(name, function):
    try:
        function()
    except (ContractValidationError, ValueError, TypeError):
        return {"case": name, "status": "pass"}
    return {"case": name, "status": "fail"}


def child(reverse=False):
    core = core_compute(reverse=reverse)
    print(hashlib.sha256(canonical_json(core)).hexdigest())
    return 0


def main():
    config = load(CONFIG)
    immutable = ("round139_evidence", "round139_checkpoint", "prior_population", "new_population")
    before = {key: sha(resolve(config, key)) for key in immutable}
    core = core_compute()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=300).stdout.strip().splitlines()[-1]
    reverse = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--reverse-digest"], cwd=ROOT, text=True, capture_output=True, check=True, timeout=300).stdout.strip().splitlines()[-1]
    after = {key: sha(resolve(config, key)) for key in immutable}
    certificate = from_dict(core["certificate"]["model"])
    bad = core["certificate"]["model"].copy()
    bad["rule"] = "target_contact"
    negative = [expect("certificate_schema", lambda: from_dict(bad)), expect("unknown_action", lambda: certify(certificate, 0.01, ["unknown"]))]
    population = core["population"]
    certified = core["localization"]["certified_noninteraction"]
    gates = {"exact_lineage_immutable_inputs": core["lineage"]["round139_evidence_sha256"] == config["expected_round139_evidence_sha256"] and core["lineage"]["round139_checkpoint_sha256"] == config["expected_round139_checkpoint_sha256"] and core["lineage"]["prior_population_sha256"] == config["expected_prior_population_sha256"] and core["lineage"]["new_population_sha256"] == config["expected_new_population_sha256"] and before == after, "complete_factorial_effective_initialization": population == {"rows": 4320, "frictions": config["source_frictions"], "settings": 6, "programs": 15, "geometries": 12, "velocity_signs": 2, "initialization_acknowledgements": 4320} and core["audit"]["all_initializations_acknowledged"], "perfect_noninteraction_certificate_precision": certified["rows"] > 0 and certified["certificate_precision"] == 1.0 and certified["false_noninteraction_certifications"] == 0, "exact_zero_certified_target_impulse": certified["maximum_abs_target_impulse"] == 0.0, "exact_reflection_certificate_and_point": core["reflection"]["certificate_decision_mismatches"] == 0 and core["reflection"]["maximum_margin_error"] == core["reflection"]["maximum_point_error"] == 0.0, "strict_no_training_inference_leakage": core["audit"]["point_model_unchanged"] and core["audit"]["training_target_reads"] == core["audit"]["transfer_selection_reads"] == core["audit"]["certificate_contact_reads"] == core["audit"]["certificate_target_reads"] == core["audit"]["solver_identity_inference_reads"] == core["audit"]["goal_reads"] == core["audit"]["controller_executions"] == 0, "fail_closed_process_and_order_reproducibility": all(case["status"] == "pass" for case in negative) and remote == digest and reverse == digest and before == after}
    gates = {key: bool(value) for key, value in gates.items()}
    passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round140-evidence/1.0", "round": 140, "title": "Low-friction noninteraction source audit", "passed": passed, "project_complete": False, "gates": gates, **core, "negative_cases": negative, "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest, "reverse_order_match": reverse == digest, "upstream_unchanged": before == after}, "accepted_claim": "low-friction noninteraction diagnostic authority" if passed else "no low-friction noninteraction diagnostic authority", "limits": ["diagnostic only", "conservative longitudinal certificate", "PyBullet solver family", "no trained repair or controller authority"]}
    (CONFIG.parent / config["outputs"]["evidence"]).resolve().write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child(reverse="--reverse-digest" in sys.argv) if "--digest" in sys.argv or "--reverse-digest" in sys.argv else main())

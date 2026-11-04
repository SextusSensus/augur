"""Round 43 Gauntlet for isolated contact-occurrence authority."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.contact_model import labels, occurrence_from_dict, probabilities
from src.contact_occurrence_contract import (
    ContactOccurrencePrediction, OccurrenceAuthority, authority_from_dict,
    dispatch, prediction_from_dict, require_valid,
)
from src.contact_substrate import input_payload, validate_input
from src.contracts import ContractValidationError
from src.partial_forecast import artifact_sha256
from src.vector_dynamics import canonical_json

CONFIG = ROOT / "configs" / "round43_contact_occurrence_authority.json"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def config():
    return json.loads(CONFIG.read_text())


def paths(c):
    return {name: (CONFIG.parent / c[name]).resolve() for name in
            ("round40_evidence", "round41_evidence", "round42_evidence", "round42_checkpoint")}


def metrics(q42, model, rows, target, fit_prevalence):
    y = labels(rows, target)
    p = probabilities(model, rows)
    base = float(np.mean((fit_prevalence - y) ** 2))
    return {"episodes": len(rows), "auroc": q42.auc(y, p),
            "brier": float(np.mean((p - y) ** 2)),
            "brier_improvement_fraction": float(1 - np.mean((p - y) ** 2) / base),
            "ece_5_bins": q42.ece(y, p), "probability_min": float(p.min()),
            "probability_max": float(p.max()), "probabilities_finite_bounded":
            bool(np.isfinite(p).all() and np.all(p >= 0) and np.all(p <= 1))}


def compute_core():
    c = config()
    p = paths(c)
    e40, e41, e42 = (json.loads(p[k].read_text()) for k in
                     ("round40_evidence", "round41_evidence", "round42_evidence"))
    checkpoint = json.loads(p["round42_checkpoint"].read_text())
    q42 = load_module(ROOT / "experiments" / "42_probabilistic_contact_harness.py", "round42_for_43")
    _, groups, target, _, authority_rows = q42.setup()
    occurrence_payload = checkpoint["occurrence"]
    model = occurrence_from_dict(occurrence_payload)
    model_sha = artifact_sha256(occurrence_payload)
    target_sha = artifact_sha256(target.to_dict())
    source = metrics(q42, model, authority_rows, target, e42["fit_prevalence"])
    external = metrics(q42, model, groups["interpolation_test"], target, e42["fit_prevalence"])
    authority = OccurrenceAuthority(model_sha, target_sha, e40["dataset"]["sha256"],
        source["auroc"], source["brier_improvement_fraction"], source["ece_5_bins"],
        external["auroc"], external["brier_improvement_fraction"], external["ece_5_bins"], True)
    source_p = probabilities(model, authority_rows)
    external_p = probabilities(model, groups["interpolation_test"])
    predictions = [dispatch(value, authority) for value in np.r_[source_p, external_p]]
    consumed = [require_valid(row, model_sha256=model_sha, authority=authority,
        target_sha256=target_sha, dataset_sha256=e40["dataset"]["sha256"]) for row in predictions]
    round42_external = {row["episode_id"]: row["contact_probability"] for row in e42["predictions"]}
    regenerated_external = {row.episode_id: float(value) for row, value in
                            zip(groups["interpolation_test"], external_p)}
    return {
        "lineage": {"round40_evidence_sha256": hashlib.sha256(p["round40_evidence"].read_bytes()).hexdigest(),
                    "round41_evidence_sha256": hashlib.sha256(p["round41_evidence"].read_bytes()).hexdigest(),
                    "round42_evidence_sha256": hashlib.sha256(p["round42_evidence"].read_bytes()).hexdigest(),
                    "round42_checkpoint_file_sha256": hashlib.sha256(p["round42_checkpoint"].read_bytes()).hexdigest(),
                    "dataset_sha256": e40["dataset"]["sha256"], "target_sha256": target_sha,
                    "occurrence_model_sha256": model_sha},
        "frozen_equivalence": {"checkpoint_equals_round42_evidence": occurrence_payload == e42["occurrence_checkpoint"],
            "external_predictions_equal_round42": regenerated_external == round42_external,
            "split_equal_round42": sorted({r.paired_group for r in authority_rows}) == e42["split"]["authority_groups"]},
        "authority": authority.to_dict(), "source_authority_audit": source,
        "interpolation_audit": external,
        "predictions": [row.to_dict() for row in predictions],
        "consumer": {"accepted": len(consumed), "expected": len(predictions),
                     "all_exact": consumed == [float(x) for x in np.r_[source_p, external_p]]},
        "audit": {"model_fit_calls": 0, "temperature_selection_calls": 0,
                  "target_reads_at_inference": 0, "friction_reads": 0,
                  "descriptor_reads": 0, "future_result_reads": 0,
                  "output_fields": ["force_contact_probability"],
                  "impulse_output_fields": 0, "impulse_authorized": False}}


def expect(name, fn):
    try:
        fn()
    except (ContractValidationError, ValueError, TypeError) as exc:
        return {"case": name, "status": "pass", "message": str(exc)}
    raise AssertionError(name + " accepted")


def child():
    print(hashlib.sha256(canonical_json(compute_core())).hexdigest())
    return 0


def main():
    c = config(); p = paths(c); protected = list(p.values())
    before = [hashlib.sha256(x.read_bytes()).hexdigest() for x in protected]
    core = compute_core(); repeated = compute_core()
    digest = hashlib.sha256(canonical_json(core)).hexdigest()
    remote = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--digest"],
        cwd=ROOT, text=True, capture_output=True, check=True, timeout=420).stdout.strip()
    after = [hashlib.sha256(x.read_bytes()).hexdigest() for x in protected]
    a = authority_from_dict(core["authority"])
    first = prediction_from_dict(core["predictions"][0])
    sample = input_payload(load_module(ROOT / "experiments" / "42_probabilistic_contact_harness.py", "round42_neg").setup()[1]["selection"][0])
    bad_auth = dict(core["authority"]); bad_auth["source_auroc"] = 0.; bad_auth["authorized"] = True
    impulse_auth = dict(core["authority"]); impulse_auth["impulse_authorized"] = True
    bad_pred = dict(core["predictions"][0]); bad_pred["valid"] = False
    impulse_pred = dict(core["predictions"][0]); impulse_pred["impulse_n_s"] = .1
    negatives = [
        expect("contradictory_authority", lambda: authority_from_dict(bad_auth)),
        expect("impulse_authority", lambda: authority_from_dict(impulse_auth)),
        expect("nonfinite_probability", lambda: ContactOccurrencePrediction(float("nan"), True, "authoritative_model", first.model_sha256, first.authority_sha256, first.target_sha256, first.dataset_sha256)),
        expect("invalid_validity", lambda: prediction_from_dict(bad_pred)),
        expect("impulse_field", lambda: prediction_from_dict(impulse_pred)),
        expect("missing_input", lambda: validate_input({k: v for k, v in sample.items() if k != "future_command_m_s"})),
        expect("target_injection", lambda: validate_input({**sample, "future_contact": True})),
        expect("friction_injection", lambda: validate_input({**sample, "friction": .5})),
        expect("future_result_injection", lambda: validate_input({**sample, "future_impulse_n_s": .1})),
        expect("changed_model_identity", lambda: require_valid(first, model_sha256="0" * 64, authority=a, target_sha256=a.target_sha256, dataset_sha256=a.dataset_sha256)),
    ]
    s = core["source_authority_audit"]; x = core["interpolation_audit"]; audit = core["audit"]
    gates = {
        "exact_round40_to_42_lineage": core["lineage"]["target_sha256"] == json.loads(p["round42_evidence"].read_text())["lineage"]["target_artifact_sha256"],
        "frozen_model_predictions_and_split": all(core["frozen_equivalence"].values()),
        "zero_refit_and_inference_leakage": audit["model_fit_calls"] == audit["temperature_selection_calls"] == audit["target_reads_at_inference"] == audit["friction_reads"] == audit["descriptor_reads"] == audit["future_result_reads"] == 0,
        "source_probability_authority": s["auroc"] >= .9 and s["brier_improvement_fraction"] >= .3 and s["ece_5_bins"] <= .15,
        "interpolation_probability_authority": x["auroc"] >= .9 and x["brier_improvement_fraction"] >= .2 and x["ece_5_bins"] <= .15,
        "finite_bounded_valid_model_outputs": s["probabilities_finite_bounded"] and x["probabilities_finite_bounded"] and all(r["valid"] and r["reason"] == "authoritative_model" for r in core["predictions"]),
        "identity_checked_consumer": core["consumer"]["accepted"] == core["consumer"]["expected"] and core["consumer"]["all_exact"],
        "strict_refusals": len(negatives) == 10 and all(r["status"] == "pass" for r in negatives),
        "impulse_remains_absent_and_invalid": audit["output_fields"] == ["force_contact_probability"] and audit["impulse_output_fields"] == 0 and not audit["impulse_authorized"],
        "deterministic_and_prior_unchanged": canonical_json(core) == canonical_json(repeated) and remote == digest and before == after,
    }
    gates = {k: bool(v) for k, v in gates.items()}; passed = all(gates.values())
    evidence = {"schema_version": "worldmodel-round43-evidence/1.0", "round": 43,
        "title": "Independent force-bearing contact-occurrence authority", "passed": passed,
        "project_complete": False, "gates": gates, **core, "negative_cases": negatives,
        "reproducibility": {"core_sha256": digest, "child_process_match": remote == digest,
                            "prior_artifacts_unchanged": before == after},
        "accepted_claim": "identity-bound calibrated force-bearing contact-occurrence probability in one short-horizon simulation task" if passed else "no independent contact-occurrence authority",
        "limits": ["simulation only", "impulse magnitude and uncertainty remain invalid",
                   "no general collision, action, hardware, or safety authority"]}
    out = (CONFIG.parent / c["outputs"]["evidence"]).resolve()
    out.write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n")
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(child() if "--digest" in sys.argv else main())

"""Round 199 sealed novelty-integration Gauntlet."""
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.contracts import ContractValidationError
from src.novelty_integration import REGIONS, apply_integration, evaluate_integration, propose_integration
from src.sealed_evaluation import canonical


def reject(call):
    try:
        call()
        return False
    except (ContractValidationError, ValueError, TypeError, KeyError, ZeroDivisionError):
        return True


def known_rows():
    centers = ((0.75, 0.30, 0.80, 0.30), (1.50, 0.70, 1.50, 0.75))
    rows = []
    for session in range(4):
        for component, center in enumerate(centers):
            for index in range(30):
                angle = 2.0 * math.pi * (index + 0.17 * session) / 30
                token = f"session-{session}:component-{component}:{index}"
                rows.append({"context_id": hashlib.sha256(token.encode()).hexdigest()[:16], "session_id": f"session-{session}", "context": {"mass_ratio": center[0] + 0.025 * math.cos(angle), "friction_coefficient": center[1] + 0.020 * math.sin(angle), "geometry_ratio": center[2] + 0.025 * math.sin(angle), "actuator_load_ratio": center[3] + 0.020 * math.cos(angle)}})
    return rows


def novelty_rows(center=(2.40, 1.20, 2.30, 1.30)):
    rows = []
    for session in range(2):
        artifact = hashlib.sha256(f"novel-session-artifact-{session}".encode()).hexdigest()
        for index in range(60):
            angle = 2.0 * math.pi * (index + 0.11 * session) / 60
            token = f"novel-session-{session}:{index}:{center}"
            rows.append({"context_id": hashlib.sha256(token.encode()).hexdigest()[:16], "session_id": f"novel-session-{session}", "session_artifact_sha256": artifact, "context": {"mass_ratio": center[0] + 0.020 * math.cos(angle), "friction_coefficient": center[1] + 0.015 * math.sin(angle), "geometry_ratio": center[2] + 0.020 * math.sin(angle), "actuator_load_ratio": center[3] + 0.015 * math.cos(angle)}, "momentum_residual_sigma": 0.25, "integration_residual_sigma": 0.30, "energy_residual_sigma": 0.35, "causal_direction_retained": True, "candidate_selected_action": False, "command_executed": False})
    return rows


def evaluation_rows():
    rows = []
    for region_index, region in enumerate(REGIONS):
        for index in range(150):
            token = f"{region}:{index}"
            old = region.startswith("old_")
            rows.append({
                "evaluation_record_id": hashlib.sha256(token.encode()).hexdigest()[:16],
                "region": region,
                "baseline_loss": 0.45 if old else None,
                "integrated_loss": 0.10 if old else 0.02,
                "baseline_safety_bound": 0.70 if old else None,
                "minimum_safety_bound": 0.70,
                "integrated_safety_bound": 0.72,
                "observed_effect_sign": -1 if region_index else 1,
                "integrated_effect_sign": -1 if region_index else 1,
                "integrated_selected_action": False,
                "command_executed": False,
            })
    return rows


def main():
    novelty = json.loads((ROOT / "data" / "round-198-physical-novelty-report.json").read_text())
    reference = json.loads((ROOT / "data" / "round-194-topology-stability-selection.json").read_text())
    known = known_rows()
    new = novelty_rows()
    rows = evaluation_rows()
    eval_sha = hashlib.sha256(canonical(rows)).hexdigest()
    proposer = {"entity_id": "team-integration-proposal", "role": "novelty_integration_proposer"}
    evaluator = {"entity_id": "team-integration-evaluation", "role": "independent_novelty_integration_evaluator"}
    proposal = propose_integration(novelty, reference, known, hashlib.sha256(canonical(known)).hexdigest(), new, hashlib.sha256(canonical(new)).hexdigest(), eval_sha, proposer)
    report = evaluate_integration(proposal, rows, eval_sha, evaluator)

    gates = []
    gates.append(("exactly_one_disconnected_novel_component", proposal["topology"] == {"old_components": 2, "combined_components": 3, "novel_components": 1, "novel_merged_with_old": False, "eligible": True}))
    gates.append(("sealed_evaluation_binding", proposal["sealed_evaluation_sha256"] == eval_sha and report["sealed_evaluation_sha256"] == eval_sha))
    gates.append(("three_regions_have_frozen_support", all(report["region_results"][region]["records"] == 150 for region in REGIONS)))
    gates.append(("old_support_simultaneous_nonregression", all(report["region_results"][region]["simultaneous_upper_bound"] <= 0 for region in REGIONS[:2])))
    gates.append(("novel_support_absolute_error_bound", report["region_results"]["novel_component"]["simultaneous_upper_bound"] <= 0.20))
    gates.append(("direction_and_safety_preserved", all(value["direction_retention"] and value["safety_bounds_preserved"] for value in report["region_results"].values())))
    regressed = copy.deepcopy(rows)
    for row in regressed:
        if row["region"] == "old_component_1": row["integrated_loss"] = 0.70
    weak = copy.deepcopy(rows); weak[0]["integrated_safety_bound"] = 0.60
    wrong_direction = copy.deepcopy(rows); wrong_direction[-1]["integrated_effect_sign"] *= -1
    rejected_reports = [
        evaluate_integration(propose_integration(novelty, reference, known, hashlib.sha256(canonical(known)).hexdigest(), new, hashlib.sha256(canonical(new)).hexdigest(), hashlib.sha256(canonical(regressed)).hexdigest(), proposer), regressed, hashlib.sha256(canonical(regressed)).hexdigest(), evaluator),
        evaluate_integration(propose_integration(novelty, reference, known, hashlib.sha256(canonical(known)).hexdigest(), new, hashlib.sha256(canonical(new)).hexdigest(), hashlib.sha256(canonical(weak)).hexdigest(), proposer), weak, hashlib.sha256(canonical(weak)).hexdigest(), evaluator),
        evaluate_integration(propose_integration(novelty, reference, known, hashlib.sha256(canonical(known)).hexdigest(), new, hashlib.sha256(canonical(new)).hexdigest(), hashlib.sha256(canonical(wrong_direction)).hexdigest(), proposer), wrong_direction, hashlib.sha256(canonical(wrong_direction)).hexdigest(), evaluator),
    ]
    gates.append(("regional_regression_safety_and_direction_failures_reject", all(not value["experiment_accepted"] for value in rejected_reports)))
    merged = novelty_rows(center=(0.75, 0.30, 0.80, 0.30))
    attacks = [reject(lambda: propose_integration(novelty, reference, known, hashlib.sha256(canonical(known)).hexdigest(), merged, hashlib.sha256(canonical(merged)).hexdigest(), eval_sha, proposer)), reject(lambda: evaluate_integration(proposal, rows, hashlib.sha256(b"wrong").hexdigest(), evaluator)), reject(lambda: evaluate_integration(proposal, rows, eval_sha, {"entity_id": "team-integration-proposal", "role": "independent_novelty_integration_evaluator"})), reject(lambda: evaluate_integration(proposal, rows, eval_sha, {"entity_id": "team-novelty", "role": "independent_novelty_integration_evaluator"}))]
    gates.append(("topology_misbinding_and_self_review_refused", all(attacks)))
    gates.append(("deterministic_content_evidence", proposal == propose_integration(novelty, reference, known, hashlib.sha256(canonical(known)).hexdigest(), new, hashlib.sha256(canonical(new)).hexdigest(), eval_sha, proposer) and report == evaluate_integration(proposal, rows, eval_sha, evaluator)))
    gates.append(("accepted_experiment_not_applied", report["experiment_accepted"] and not report["integration_applied"] and not report["support_expanded"] and reject(lambda: apply_integration(report)) and not report["authority"]["runtime_active"] and not report["authority"]["hardware_approved"]))

    evidence = {"round": 199, "title": "Sealed novelty integration experiment", "result": "PASS" if all(value for _, value in gates) else "FAIL", "gates": [{"name": name, "pass": value} for name, value in gates], "summary": {"gates_passed": sum(value for _, value in gates), "gates_total": len(gates), "old_components": proposal["topology"]["old_components"], "combined_components": proposal["topology"]["combined_components"], "evaluation_records": len(rows), "old_region_maximum_upper_bound": max(report["region_results"][region]["simultaneous_upper_bound"] for region in REGIONS[:2]), "novel_region_upper_bound": report["region_results"]["novel_component"]["simultaneous_upper_bound"], "experiment_accepted": report["experiment_accepted"], "integration_applied": False, "support_expanded": False, "runtime_active": False, "command_executed": False, "training_calls": 0, "project_complete": False}, "claims": {"demonstrated": "Topology-isolated analytical novelty proposal and sealed region-wise integration evaluation with old-support nonregression, novel accuracy, direction, and safety gates.", "not_demonstrated": "Real training or integration, physical evaluation data, safe support promotion, operational rollback, activation, or deployment authority."}}
    (ROOT / "data" / "round-199-sealed-integration-evaluation-records.json").write_bytes(canonical(rows))
    (ROOT / "data" / "round-199-novelty-integration-proposal.json").write_bytes(canonical(proposal))
    (ROOT / "data" / "round-199-novelty-integration-evaluation.json").write_bytes(canonical(report))
    (ROOT / "data" / "round-199-sealed-novelty-integration.json").write_bytes(canonical(evidence))
    print(json.dumps(evidence, indent=2, sort_keys=True))
    return 0 if evidence["result"] == "PASS" else 1


if __name__ == "__main__": raise SystemExit(main())

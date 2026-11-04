from __future__ import annotations

import json
from pathlib import Path

from run_round735_belief_alignment_diagnostic import diagnose
from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; source = root / "data/round734-latent-rollout-tensors"; build = root / "build-round735-belief-alignment-diagnostic"
    report = json.loads((build / "diagnostic-result.json").read_text()); stored_id = report.pop("result_id")
    freeze = json.loads((root / "build-round734-bayesian-filter/selection-freeze.json").read_text()); calibration = json.loads((root / "build-round734-bayesian-filter/calibration-verification.json").read_text())
    recomputed = {role: diagnose(load(source / f"{role}.npz"), freeze["chosen_temperature"], freeze["chosen_persistence"]) for role in ("selection", "calibration")}
    predictive = all(value["posterior_error_improvement_fraction"] > 0 for value in recomputed.values()); agreement = sum(value["transition_winner_best_action_hypothesis_agreement_rate"] for value in recomputed.values()) / 2
    interpretation = "predictive_but_not_decisional" if predictive and agreement < .5 else "hypotheses_not_identifiable" if not predictive else "belief_is_decision_relevant"
    checks = {
        "schema_status": report.get("schema") == "worldmodel.round735.belief-alignment-diagnostic.v1" and report.get("status") == "complete_pending_independent_verification",
        "result_identity": stored_id == canonical_id(report), "round734_bound": report.get("round734_calibration_evidence_id") == calibration.get("evidence_id") and report.get("round734_selection_freeze_id") == freeze.get("freeze_id"),
        "preregistration_bound": report.get("preregistration_sha256") == sha256(root / "specs/round735_belief_alignment_diagnostic_preregistration.json"),
        "artifacts_bound": all(report["role_artifact_sha256"][role] == sha256(source / f"{role}.npz") for role in recomputed),
        "diagnostics_recomputed": report.get("roles") == recomputed, "interpretation_recomputed": report.get("interpretation") == interpretation,
        "diagnostic_only": report.get("model_selection_performed") is False and report.get("percentage_credit") == 0,
        "authority_firewall": report.get("new_outer_collection_permission") == "denied" and report.get("fresh_closed_loop_permission") == "denied",
        "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round735.belief-alignment-diagnostic-verification.v1", "round": 735, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "diagnostic_result_id": stored_id, "interpretation": interpretation, "new_outer_collection_permission": "denied", "fresh_closed_loop_permission": "denied", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (build / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()

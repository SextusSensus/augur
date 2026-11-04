from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from run_round737_factorized_failure_diagnostic import diagnose
from src.round680_decision_head import canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round737-factorized-failure-diagnostic"; model_build = root / "build-round736-factorized-belief-value"; report = json.loads((build / "diagnostic-result.json").read_text()); stored_id = report.pop("result_id"); training = json.loads((model_build / "training-result.json").read_text()); calibration = json.loads((model_build / "calibration-verification.json").read_text())
    with np.load(root / "data/round736-fresh-development-corpus/counterfactuals.npz", allow_pickle=False) as archive: source = {key: archive[key].copy() for key in archive.files}
    paths = {"selection": root / "data/round736-factorized-selection-tensors/selection.npz", "calibration": root / "data/round736-factorized-calibration-tensors/calibration.npz"}; roles = {role: diagnose(root, role, path, source, training["runs"]) for role, path in paths.items()}; c = roles["calibration"]; statistical = c["failure"]["mean_member_action_agreement"] < c["pass"]["mean_member_action_agreement"] or c["failure"]["mean_score_margin"] < c["pass"]["mean_score_margin"]; physical = len({step for step, value in c["failure_by_episode_step"].items() if value["failures"]}) < 8 or c["failure"]["mean_peg_hole_center_distance"] != c["pass"]["mean_peg_hole_center_distance"]; interpretation = "mixed_failure" if statistical and physical else "ranking_margin_failure" if statistical else "physical_regime_failure"
    checks = {"schema_status": report.get("schema") == "worldmodel.round737.factorized-failure-diagnostic.v1" and report.get("status") == "complete_pending_independent_verification", "result_identity": stored_id == canonical_id(report), "round736_bound": report.get("round736_calibration_evidence_id") == calibration.get("evidence_id") and report.get("training_result_id") == training.get("result_id"), "preregistration_bound": report.get("preregistration_sha256") == sha256(root / "specs/round737_factorized_failure_diagnostic_preregistration.json"), "artifacts_bound": all(report["role_artifact_sha256"][role] == sha256(path) for role, path in paths.items()), "diagnostics_recomputed": report.get("roles") == roles, "interpretation_recomputed": report.get("interpretation") == interpretation, "diagnostic_only": report.get("model_selection_performed") is False and report.get("percentage_credit") == 0, "authority_firewall": report.get("outer_collection_permission") == "denied" and report.get("fresh_closed_loop_permission") == "denied", "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round737.factorized-failure-diagnostic-verification.v1", "round": 737, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "diagnostic_result_id": stored_id, "interpretation": interpretation, "calibration_failure_count": roles["calibration"]["failure_count"], "outer_collection_permission": "denied", "fresh_closed_loop_permission": "denied", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (build / "verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()

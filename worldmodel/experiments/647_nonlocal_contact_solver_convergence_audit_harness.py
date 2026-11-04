from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.nonlocal_contact_solver_convergence_audit import (
    SolverConvergenceAuditError,
    compile_solver_convergence_audit,
)
from src.nonlocal_tetrahedral_chain_contract import canonical


def main() -> int:
    checks: list[dict[str, object]] = []

    def check(name: str, value: object) -> None:
        checks.append({"name": name, "passed": bool(value)})

    data = ROOT / "data"
    base = ROOT / "examples/round647_nonlocal_self_contact"
    paths = {
        "gate2": data / "round-647-nonlocal-vertex-triangle-closest-point-evidence.json",
        "gate3": data / "round-647-swept-nonlocal-vertex-face-ccd-evidence.json",
        "gate4": data / "round-647-nonlocal-contact-frame-jacobian-evidence.json",
        "gate5": data / "round-647-monolithic-nonlocal-coulomb-impulse-evidence.json",
        "gate6": data / "round-647-coupled-implicit-nonlocal-contact-transition-evidence.json",
        "mesh": base / "nonlocal-tetrahedral-chain.json",
        "sweep": base / "swept-nonlocal-ccd-query.json",
        "jacobian": base / "contact-jacobian-query.json",
        "coulomb": base / "monolithic-coulomb-impulse-query.json",
        "transition": base / "coupled-implicit-transition-query.json",
        "audit": base / "solver-convergence-audit-query.json",
    }

    def compile_paths(gate6: Path = paths["gate6"], audit: Path = paths["audit"]):
        return compile_solver_convergence_audit(
            paths["gate2"], paths["gate3"], paths["gate4"], paths["gate5"], gate6,
            paths["mesh"], paths["sweep"], paths["jacobian"], paths["coulomb"],
            paths["transition"], audit,
        )

    receipt = compile_paths()
    runs = receipt["refinement_runs"]
    errors = receipt["velocity_limit_errors_m_s"]
    impulse_errors = receipt["contact_impulse_limit_errors_n_s"]
    check("gate6_lineage_and_nominal_replay_verified", receipt["gate6_evidence_identity"] == "4725360a880918bc74e39b11ab4916414769d2363c09ab54a73919086491488d" and runs[0]["transition_receipt_id"] == receipt["gate6_receipt_id"])
    check("solver_convergence_audit_contract_verified", receipt["schema"] == "worldmodel.nonlocal-contact-solver-convergence-audit.v1" and receipt["status"] == "solver_convergence_and_conservation_verified")
    check("four_step_refinement_schedule_verified", receipt["refinement_run_count"] == 4 and [run["time_step_s"] for run in runs] == [1e-4, 5e-5, 2.5e-5, 1.25e-5])
    check("velocity_limit_errors_strictly_decrease", all(errors[index + 1] < errors[index] for index in range(3)))
    check("first_order_velocity_convergence_verified", receipt["minimum_observed_velocity_convergence_order"] >= .999)
    check("contact_impulse_limit_errors_strictly_decrease", all(impulse_errors[index + 1] < impulse_errors[index] for index in range(3)))
    check("sliding_regime_stable_across_refinement", receipt["all_regimes_stable"] and all(run["contact_regime"] == "sliding" for run in runs))
    check("complementarity_and_coulomb_cone_verified", receipt["all_complementarity_verified"] and all(run["normal_complementarity_residual_n_m"] <= 5e-13 and run["coulomb_cone_residual_n_s"] <= 1e-13 for run in runs))
    check("maximum_dissipation_and_search_oracle_verified", receipt["all_maximum_dissipation_verified"] and all(run["frictional_work_j"] < 0 and run["sliding_search_objective_gap"] <= 3e-8 for run in runs))
    check("equality_and_stationarity_kkt_residuals_verified", all(run["equality_residual_m_s"] <= 2e-14 and run["stationarity_residual_n_s"] <= 5e-13 for run in runs))
    check("mechanical_energy_dissipation_verified", receipt["all_energy_dissipation_verified"] and all(run["mechanical_energy_change_j"] < 0 for run in runs))
    check("linear_momentum_conservation_verified", receipt["all_momentum_conservation_verified"] and all(run["linear_momentum_change_norm_inf_kg_m_s"] <= 5e-13 for run in runs))
    check("positive_orientation_and_closed_contact_verified", receipt["all_element_orientations_positive"] and all(run["minimum_element_volume_m3"] >= .02 and run["contact_gap_abs_m"] <= 1e-14 for run in runs))
    check("authority_remains_non_executing", receipt["repository_fixture_only"] and receipt["simulation_steps_computed"] == 4 and not receipt["physical_dynamics_executed"] and not receipt["training_executed"] and not receipt["hardware_dispatch_performed"] and not receipt["deployment_approved"] and not receipt["physical_execution_authorized"])

    with tempfile.TemporaryDirectory(prefix="wm647-g7-") as temporary:
        temporary_root = Path(temporary)
        output = temporary_root / "deep/output.json"
        args = [
            sys.executable, str(ROOT / "build_nonlocal_contact_solver_convergence_audit.py"),
            "--gate2", str(paths["gate2"]), "--gate3", str(paths["gate3"]),
            "--gate4", str(paths["gate4"]), "--gate5", str(paths["gate5"]),
            "--gate6", str(paths["gate6"]), "--mesh", str(paths["mesh"]),
            "--sweep", str(paths["sweep"]), "--jacobian-query", str(paths["jacobian"]),
            "--coulomb-query", str(paths["coulomb"]), "--transition-query", str(paths["transition"]),
            "--audit-query", str(paths["audit"]), "--output", str(output),
        ]
        cli = subprocess.run(args, cwd=temporary_root, capture_output=True, text=True)
        check("deterministic_receipt_and_cli_relocation_verified", cli.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["solver_convergence_audit_receipt_id"] == receipt["solver_convergence_audit_receipt_id"])

        query = json.loads(paths["audit"].read_text(encoding="utf-8"))
        attacks = []
        for mutation in (
            ("time_step_refinement_s", [1e-4, 4e-5, 2e-5, 1e-5]),
            ("minimum_observed_order", .5),
            ("required_regime", "sticking"),
        ):
            attacked = copy.deepcopy(query)
            attacked[mutation[0]] = mutation[1]
            attacks.append(attacked)
        relaxed = copy.deepcopy(query)
        relaxed["thresholds"]["stationarity_residual_n_s"] = 1e-6
        attacks.append(relaxed)
        authority = copy.deepcopy(query)
        authority["authority"]["physical_execution_authorized"] = True
        attacks.append(authority)
        rejected = []
        for index, attacked in enumerate(attacks):
            attacked_path = temporary_root / f"attack-{index}.json"
            attacked_path.write_bytes(canonical(attacked))
            try:
                compile_paths(audit=attacked_path)
            except (SolverConvergenceAuditError, OSError, ValueError):
                rejected.append(True)
            else:
                rejected.append(False)
        gate6_value = json.loads(paths["gate6"].read_text(encoding="utf-8"))
        gate6_value["evidence_identity"] = "0" * 64
        attacked_gate6 = temporary_root / "gate6.json"
        attacked_gate6.write_bytes(canonical(gate6_value))
        try:
            compile_paths(gate6=attacked_gate6)
        except (SolverConvergenceAuditError, OSError, ValueError):
            rejected.append(True)
        else:
            rejected.append(False)
        check("schedule_order_threshold_regime_authority_and_lineage_attacks_rejected", all(rejected))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round647.nonlocal-contact-solver-convergence-audit-evidence.v1",
        "round": 647,
        "gate": 7,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "solver_convergence_audit_receipt_id": receipt["solver_convergence_audit_receipt_id"],
        "gate6_evidence_identity": receipt["gate6_evidence_identity"],
        "refinement_run_count": receipt["refinement_run_count"],
        "minimum_observed_velocity_convergence_order": receipt["minimum_observed_velocity_convergence_order"],
        "velocity_limit_errors_m_s": errors,
        "contact_impulse_limit_errors_n_s": impulse_errors,
        "maximum_equality_residual_m_s": max(run["equality_residual_m_s"] for run in runs),
        "maximum_stationarity_residual_n_s": max(run["stationarity_residual_n_s"] for run in runs),
        "maximum_momentum_change_norm_inf_kg_m_s": max(run["linear_momentum_change_norm_inf_kg_m_s"] for run in runs),
        "maximum_sliding_search_objective_gap": max(run["sliding_search_objective_gap"] for run in runs),
        "minimum_element_volume_m3": min(run["minimum_element_volume_m3"] for run in runs),
        "repository_fixture_only": True,
        "simulation_steps_computed": 4,
        "physical_dynamics_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (data / "round-647-nonlocal-contact-solver-convergence-audit-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

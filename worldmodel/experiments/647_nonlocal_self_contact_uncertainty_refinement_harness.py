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

from src.nonlocal_self_contact_uncertainty_refinement import (
    NonlocalUncertaintyRefinementError,
    compile_nonlocal_uncertainty_refinement,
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
        "gate7": data / "round-647-nonlocal-contact-solver-convergence-audit-evidence.json",
        "mesh": base / "nonlocal-tetrahedral-chain.json",
        "sweep": base / "swept-nonlocal-ccd-query.json",
        "jacobian": base / "contact-jacobian-query.json",
        "coulomb": base / "monolithic-coulomb-impulse-query.json",
        "transition": base / "coupled-implicit-transition-query.json",
        "uncertainty": base / "uncertainty-refinement-query.json",
    }

    def compile_paths(gate7: Path = paths["gate7"], uncertainty: Path = paths["uncertainty"]):
        return compile_nonlocal_uncertainty_refinement(
            paths["gate2"], paths["gate3"], paths["gate4"], paths["gate5"], gate7,
            paths["mesh"], paths["sweep"], paths["jacobian"], paths["coulomb"],
            paths["transition"], uncertainty,
        )

    receipt = compile_paths()
    geometry = receipt["geometry_runs"]
    friction = receipt["friction_runs"]
    time_steps = receipt["time_step_runs"]
    check("gate7_lineage_verified", receipt["gate7_evidence_identity"] == "2291554c14cb0ffde5efd9eb3dd2a5a5e9bcb7fd9b7b5a3a2735306da1a86139")
    check("uncertainty_refinement_contract_verified", receipt["schema"] == "worldmodel.nonlocal-self-contact-uncertainty-refinement.v1" and receipt["status"] == "geometry_friction_timestep_uncertainty_verified")
    check("geometry_extrema_recomputed", [run["signed_offset_m"] for run in geometry] == [-.001, .001])
    check("event_time_interval_orders_baseline", geometry[1]["time_of_impact_s"] < receipt["baseline_time_of_impact_s"] < geometry[0]["time_of_impact_s"])
    check("event_time_affine_prediction_verified", max(run["affine_prediction_error_s"] for run in geometry) < 1e-14)
    check("earliest_event_brackets_verified", receipt["all_no_earlier_contact_certificates_verified"] and max(run["time_of_impact_bracket_width_s"] for run in geometry) < 3e-14)
    check("swept_geometry_orientation_preserved", min(run["minimum_swept_element_volume_m3"] for run in geometry) > .02)
    check("friction_extrema_recomputed", [run["friction_coefficient"] for run in friction] == [.18, .22])
    check("friction_regime_and_dissipation_stable", all(run["contact_regime"] == "sliding" and run["frictional_work_j"] < 0 for run in friction))
    check("friction_kkt_conservation_bounds_verified", all(run["equality_residual_m_s"] <= 2e-14 and run["stationarity_residual_n_s"] <= 5e-13 and run["normal_complementarity_residual_n_m"] <= 5e-13 and run["coulomb_cone_residual_n_s"] <= 1e-13 and run["linear_momentum_change_norm_inf_kg_m_s"] <= 5e-13 for run in friction))
    check("friction_response_monotonicity_verified", receipt["friction_response_monotonicity_verified"] and friction[1]["tangential_impulse_norm_n_s"] > friction[0]["tangential_impulse_norm_n_s"])
    errors = [run["velocity_limit_error_m_s"] for run in time_steps]
    check("four_step_refinement_recomputed", [run["time_step_s"] for run in time_steps] == [1e-4, 5e-5, 2.5e-5, 1.25e-5])
    check("time_step_errors_and_order_verified", all(errors[index + 1] < errors[index] for index in range(3)) and receipt["minimum_observed_velocity_convergence_order"] >= .999)
    check("time_step_physics_invariants_verified", all(run["contact_regime"] == "sliding" and run["frictional_work_j"] < 0 and run["mechanical_energy_change_j"] < 0 and run["minimum_element_volume_m3"] >= .02 and run["contact_gap_abs_m"] <= 1e-14 for run in time_steps))

    with tempfile.TemporaryDirectory(prefix="wm647-g8-harness-") as temporary:
        root = Path(temporary)
        output = root / "deep/output.json"
        args = [sys.executable, str(ROOT / "build_nonlocal_self_contact_uncertainty_refinement.py")]
        for option, key in (("gate2", "gate2"), ("gate3", "gate3"), ("gate4", "gate4"), ("gate5", "gate5"), ("gate7", "gate7"), ("mesh", "mesh"), ("sweep", "sweep"), ("jacobian-query", "jacobian"), ("coulomb-query", "coulomb"), ("transition-query", "transition"), ("uncertainty-query", "uncertainty")):
            args.extend(("--" + option, str(paths[key])))
        args.extend(("--output", str(output)))
        cli = subprocess.run(args, cwd=root, capture_output=True, text=True)
        check("deterministic_receipt_and_cli_relocation_verified", cli.returncode == 0 and json.loads(output.read_text(encoding="utf-8"))["uncertainty_refinement_receipt_id"] == receipt["uncertainty_refinement_receipt_id"])

        query = json.loads(paths["uncertainty"].read_text(encoding="utf-8"))
        attacks = []
        for key, value in (
            ("geometry_signed_offset_interval_m", [-.002, .002]),
            ("friction_coefficient_interval", [.1, .3]),
            ("time_step_refinement_s", [1e-4, 4e-5, 2e-5, 1e-5]),
            ("minimum_observed_order", .5),
            ("required_regime", "sticking"),
        ):
            attacked = copy.deepcopy(query)
            attacked[key] = value
            attacks.append(attacked)
        relaxed = copy.deepcopy(query)
        relaxed["thresholds"]["event_time_bracket_width_s"] = 1e-6
        attacks.append(relaxed)
        authority = copy.deepcopy(query)
        authority["authority"]["physical_execution_authorized"] = True
        attacks.append(authority)
        rejected = []
        for index, attacked in enumerate(attacks):
            path = root / f"attack-{index}.json"
            path.write_bytes(canonical(attacked))
            try:
                compile_paths(uncertainty=path)
            except (NonlocalUncertaintyRefinementError, OSError, ValueError):
                rejected.append(True)
            else:
                rejected.append(False)
        gate7 = json.loads(paths["gate7"].read_text(encoding="utf-8"))
        gate7["evidence_identity"] = "0" * 64
        gate7_path = root / "gate7.json"
        gate7_path.write_bytes(canonical(gate7))
        try:
            compile_paths(gate7=gate7_path)
        except (NonlocalUncertaintyRefinementError, OSError, ValueError):
            rejected.append(True)
        else:
            rejected.append(False)
        check("geometry_friction_schedule_order_threshold_regime_authority_and_lineage_attacks_rejected", all(rejected))

    passed = sum(bool(item["passed"]) for item in checks)
    evidence = {
        "schema": "worldmodel.round647.nonlocal-self-contact-uncertainty-refinement-evidence.v1",
        "round": 647,
        "gate": 8,
        "status": "pass" if passed == 16 else "fail",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": 16,
        "uncertainty_refinement_receipt_id": receipt["uncertainty_refinement_receipt_id"],
        "gate7_evidence_identity": receipt["gate7_evidence_identity"],
        "event_time_interval_s": receipt["event_time_interval_s"],
        "event_time_interval_width_s": receipt["event_time_interval_width_s"],
        "maximum_event_time_affine_prediction_error_s": max(run["affine_prediction_error_s"] for run in geometry),
        "maximum_event_time_bracket_width_s": max(run["time_of_impact_bracket_width_s"] for run in geometry),
        "friction_coefficient_interval": [run["friction_coefficient"] for run in friction],
        "tangential_impulse_norm_interval_n_s": [run["tangential_impulse_norm_n_s"] for run in friction],
        "minimum_observed_velocity_convergence_order": receipt["minimum_observed_velocity_convergence_order"],
        "repository_fixture_only": True,
        "simulation_steps_computed": 4,
        "physical_dynamics_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    evidence["evidence_identity"] = hashlib.sha256(canonical(evidence)).hexdigest()
    (data / "round-647-nonlocal-self-contact-uncertainty-refinement-evidence.json").write_bytes(canonical(evidence))
    if passed != 16:
        raise AssertionError(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

import copy
import hashlib
import json
import math
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from src.coupled_implicit_nonlocal_contact_transition import compile_coupled_implicit_transition
from src.monolithic_nonlocal_coulomb_impulse import compile_monolithic_nonlocal_coulomb
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.swept_nonlocal_vertex_face_ccd import compile_swept_nonlocal_ccd

GATE7 = (
    "worldmodel.round647.nonlocal-contact-solver-convergence-audit-evidence.v1",
    "2291554c14cb0ffde5efd9eb3dd2a5a5e9bcb7fd9b7b5a3a2735306da1a86139",
    "8e56c845c073012532c5cc053500685b637ce6324b65bc823bb19c77a98541b8",
)


class NonlocalUncertaintyRefinementError(ValueError):
    pass


def _write(root: Path, name: str, value: Any) -> Path:
    path = root / name
    path.write_bytes(canonical(value))
    return path


def compile_nonlocal_uncertainty_refinement(
    gate2_path: Path,
    gate3_path: Path,
    gate4_path: Path,
    gate5_path: Path,
    gate7_path: Path,
    mesh_path: Path,
    sweep_path: Path,
    jacobian_query_path: Path,
    coulomb_query_path: Path,
    transition_query_path: Path,
    uncertainty_query_path: Path,
) -> dict[str, Any]:
    evidence = json.loads(gate7_path.read_text(encoding="utf-8"))
    unsigned = dict(evidence)
    stored = unsigned.pop("evidence_identity", None)
    if (
        evidence.get("schema") != GATE7[0]
        or evidence.get("status") != "pass"
        or stored != GATE7[1]
        or evidence.get("solver_convergence_audit_receipt_id") != GATE7[2]
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or evidence.get("physical_execution_authorized") is not False
    ):
        raise NonlocalUncertaintyRefinementError("Gate 7 evidence differs")

    query = json.loads(uncertainty_query_path.read_text(encoding="utf-8"))
    fields = {
        "schema", "query_id", "gate7_evidence_identity", "gate7_receipt_id",
        "geometry_signed_offset_interval_m", "friction_coefficient_interval",
        "time_step_refinement_s", "minimum_observed_order", "thresholds",
        "required_regime", "authority",
    }
    thresholds = {
        "event_time_bracket_width_s": 3e-14,
        "event_time_affine_prediction_error_s": 1e-14,
        "equality_residual_m_s": 2e-14,
        "stationarity_residual_n_s": 5e-13,
        "normal_complementarity_residual_n_m": 5e-13,
        "coulomb_cone_residual_n_s": 1e-13,
        "linear_momentum_change_kg_m_s": 5e-13,
        "contact_gap_m": 1e-14,
        "sliding_search_objective_gap": 3e-8,
        "minimum_element_volume_m3": .02,
    }
    if (
        not isinstance(query, dict)
        or set(query) != fields
        or query["schema"] != "worldmodel.nonlocal-self-contact-uncertainty-refinement-query.v1"
        or query["query_id"] != "round647-nonlocal-self-contact-uncertainty-refinement"
        or query["gate7_evidence_identity"] != GATE7[1]
        or query["gate7_receipt_id"] != GATE7[2]
        or query["geometry_signed_offset_interval_m"] != [-.001, .001]
        or query["friction_coefficient_interval"] != [.18, .22]
        or query["time_step_refinement_s"] != [.0001, .00005, .000025, .0000125]
        or query["minimum_observed_order"] != .999
        or query["thresholds"] != thresholds
        or query["required_regime"] != "sliding"
        or query["authority"] != AUTHORITY
    ):
        raise NonlocalUncertaintyRefinementError("uncertainty query differs")

    sweep = json.loads(sweep_path.read_text(encoding="utf-8"))
    coulomb = json.loads(coulomb_query_path.read_text(encoding="utf-8"))
    transition = json.loads(transition_query_path.read_text(encoding="utf-8"))
    face = sweep["pair"]["face_node_ids"]
    translation = np.asarray(sweep["end_position_m"][face[0]]) - np.asarray(sweep["start_position_m"][face[0]])
    travel = float(np.linalg.norm(translation))
    if travel <= 0:
        raise NonlocalUncertaintyRefinementError("sweep travel differs")
    direction = translation / travel

    geometry_runs: list[dict[str, Any]] = []
    friction_runs: list[dict[str, Any]] = []
    time_step_runs: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="wm647-g8-") as temporary:
        root = Path(temporary)
        baseline_ccd = compile_swept_nonlocal_ccd(gate2_path, mesh_path, sweep_path)
        baseline_time = float(baseline_ccd["time_of_impact"]["time_s"])
        closing_speed = float(baseline_ccd["relative_normal_closing_speed_m_s"])
        for index, offset in enumerate(query["geometry_signed_offset_interval_m"]):
            request = copy.deepcopy(sweep)
            for endpoint in ("start_position_m", "end_position_m"):
                for node in face:
                    request[endpoint][node] = (np.asarray(request[endpoint][node]) + offset * direction).tolist()
            value = compile_swept_nonlocal_ccd(gate2_path, mesh_path, _write(root, f"geometry-{index}.json", request))
            event_time = float(value["time_of_impact"]["time_s"])
            predicted = baseline_time - offset / closing_speed
            geometry_runs.append({
                "signed_offset_m": offset,
                "swept_ccd_receipt_id": value["swept_ccd_receipt_id"],
                "time_of_impact_s": event_time,
                "affine_predicted_time_of_impact_s": predicted,
                "affine_prediction_error_s": abs(event_time - predicted),
                "time_of_impact_bracket_width_s": value["time_of_impact"]["bracket_width_s"],
                "relative_normal_closing_speed_m_s": value["relative_normal_closing_speed_m_s"],
                "minimum_swept_element_volume_m3": value["minimum_swept_element_volume_m3"],
                "no_earlier_contact_certificate": value["no_earlier_contact_certificate"],
            })

        for index, coefficient in enumerate(query["friction_coefficient_interval"]):
            request = copy.deepcopy(coulomb)
            request["friction_law"]["coefficient"] = coefficient
            value = compile_monolithic_nonlocal_coulomb(
                gate2_path, gate3_path, gate4_path, mesh_path, sweep_path,
                jacobian_query_path, _write(root, f"friction-{index}.json", request),
            )
            friction_runs.append({
                "friction_coefficient": coefficient,
                "monolithic_coulomb_receipt_id": value["monolithic_coulomb_receipt_id"],
                "contact_regime": value["regime"],
                "normal_impulse_n_s": value["normal_impulse_n_s"],
                "tangential_impulse_norm_n_s": value["tangential_impulse_norm_n_s"],
                "frictional_work_j": value["frictional_work_j"],
                "equality_residual_m_s": value["equality_residual_m_s"],
                "stationarity_residual_n_s": value["stationarity_residual_n_s"],
                "normal_complementarity_residual_n_m": value["normal_complementarity_residual_n_m"],
                "coulomb_cone_residual_n_s": value["coulomb_cone_residual_n_s"],
                "linear_momentum_change_norm_inf_kg_m_s": max(abs(x) for x in value["linear_momentum_change_kg_m_s"]),
                "sliding_search_objective_gap": value["sliding_search_objective_gap"],
            })

        for index, time_step in enumerate(query["time_step_refinement_s"]):
            request = copy.deepcopy(transition)
            request["time_step_s"] = time_step
            value = compile_coupled_implicit_transition(
                gate2_path, gate3_path, gate4_path, gate5_path, mesh_path, sweep_path,
                jacobian_query_path, coulomb_query_path, _write(root, f"time-step-{index}.json", request),
            )
            time_step_runs.append({
                "time_step_s": time_step,
                "coupled_implicit_transition_receipt_id": value["coupled_implicit_transition_receipt_id"],
                "contact_regime": value["contact_regime"],
                "velocity_limit_error_m_s": value["velocity_difference_from_impulse_only_m_s"],
                "equality_residual_m_s": value["equality_residual_m_s"],
                "stationarity_residual_n_s": value["stationarity_residual_n_s"],
                "normal_complementarity_residual_n_m": value["normal_complementarity_residual_n_m"],
                "coulomb_cone_residual_n_s": value["coulomb_cone_residual_n_s"],
                "linear_momentum_change_norm_inf_kg_m_s": max(abs(x) for x in value["linear_momentum_change_kg_m_s"]),
                "contact_gap_abs_m": abs(value["next_contact_gap_m"]),
                "sliding_search_objective_gap": value["sliding_search_objective_gap"],
                "minimum_element_volume_m3": value["minimum_next_element_volume_m3"],
                "frictional_work_j": value["frictional_work_j"],
                "mechanical_energy_change_j": value["mechanical_energy_change_j"],
            })

    event_times = [run["time_of_impact_s"] for run in geometry_runs]
    if not event_times[1] < baseline_time < event_times[0]:
        raise NonlocalUncertaintyRefinementError("event-time interval ordering differs")
    if any(
        not run["no_earlier_contact_certificate"]
        or run["affine_prediction_error_s"] > thresholds["event_time_affine_prediction_error_s"]
        or run["time_of_impact_bracket_width_s"] > thresholds["event_time_bracket_width_s"]
        or run["minimum_swept_element_volume_m3"] < thresholds["minimum_element_volume_m3"]
        for run in geometry_runs
    ):
        raise NonlocalUncertaintyRefinementError("geometry event certificate differs")
    if any(
        run["contact_regime"] != query["required_regime"]
        or run["frictional_work_j"] >= 0
        or run["equality_residual_m_s"] > thresholds["equality_residual_m_s"]
        or run["stationarity_residual_n_s"] > thresholds["stationarity_residual_n_s"]
        or run["normal_complementarity_residual_n_m"] > thresholds["normal_complementarity_residual_n_m"]
        or run["coulomb_cone_residual_n_s"] > thresholds["coulomb_cone_residual_n_s"]
        or run["linear_momentum_change_norm_inf_kg_m_s"] > thresholds["linear_momentum_change_kg_m_s"]
        or run["sliding_search_objective_gap"] > thresholds["sliding_search_objective_gap"]
        for run in friction_runs
    ):
        raise NonlocalUncertaintyRefinementError("friction uncertainty certificate differs")
    if not friction_runs[1]["tangential_impulse_norm_n_s"] > friction_runs[0]["tangential_impulse_norm_n_s"]:
        raise NonlocalUncertaintyRefinementError("friction response monotonicity differs")

    errors = [run["velocity_limit_error_m_s"] for run in time_step_runs]
    orders = [math.log(errors[index] / errors[index + 1], 2) for index in range(len(errors) - 1)]
    if any(not errors[index + 1] < errors[index] for index in range(len(errors) - 1)) or min(orders) < query["minimum_observed_order"]:
        raise NonlocalUncertaintyRefinementError("time-step convergence differs")
    if any(
        run["contact_regime"] != query["required_regime"]
        or run["frictional_work_j"] >= 0
        or run["mechanical_energy_change_j"] >= 0
        or run["equality_residual_m_s"] > thresholds["equality_residual_m_s"]
        or run["stationarity_residual_n_s"] > thresholds["stationarity_residual_n_s"]
        or run["normal_complementarity_residual_n_m"] > thresholds["normal_complementarity_residual_n_m"]
        or run["coulomb_cone_residual_n_s"] > thresholds["coulomb_cone_residual_n_s"]
        or run["linear_momentum_change_norm_inf_kg_m_s"] > thresholds["linear_momentum_change_kg_m_s"]
        or run["contact_gap_abs_m"] > thresholds["contact_gap_m"]
        or run["sliding_search_objective_gap"] > thresholds["sliding_search_objective_gap"]
        or run["minimum_element_volume_m3"] < thresholds["minimum_element_volume_m3"]
        for run in time_step_runs
    ):
        raise NonlocalUncertaintyRefinementError("time-step invariant certificate differs")

    receipt = {
        "schema": "worldmodel.nonlocal-self-contact-uncertainty-refinement.v1",
        "status": "geometry_friction_timestep_uncertainty_verified",
        "gate7_evidence_identity": stored,
        "gate7_receipt_id": GATE7[2],
        "query_id": query["query_id"],
        "baseline_time_of_impact_s": baseline_time,
        "geometry_runs": geometry_runs,
        "event_time_interval_s": [min(event_times), max(event_times)],
        "event_time_interval_width_s": max(event_times) - min(event_times),
        "all_no_earlier_contact_certificates_verified": True,
        "friction_runs": friction_runs,
        "friction_response_monotonicity_verified": True,
        "time_step_runs": time_step_runs,
        "observed_velocity_convergence_orders": orders,
        "minimum_observed_velocity_convergence_order": min(orders),
        "all_uncertainty_extrema_verified": True,
        "repository_fixture_only": True,
        "simulation_steps_computed": len(time_step_runs),
        "physical_dynamics_executed": False,
        "training_executed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "authority": AUTHORITY,
    }
    receipt["uncertainty_refinement_receipt_id"] = hashlib.sha256(canonical(receipt)).hexdigest()
    return receipt

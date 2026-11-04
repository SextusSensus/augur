from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

from src.coupled_implicit_nonlocal_contact_transition import compile_coupled_implicit_transition
from src.monolithic_nonlocal_coulomb_impulse import compile_monolithic_nonlocal_coulomb
from src.nonlocal_contact_frame_jacobian import compile_nonlocal_contact_jacobian
from src.nonlocal_contact_solver_convergence_audit import compile_solver_convergence_audit
from src.nonlocal_self_contact_uncertainty_refinement import compile_nonlocal_uncertainty_refinement
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical
from src.nonlocal_vertex_triangle_closest_point import compile_nonlocal_closest_points
from src.swept_nonlocal_vertex_face_ccd import compile_swept_nonlocal_ccd

PROVIDER = {"provider_id":"builtin.round647.nonlocal_self_contact","interface":"worldmodel.nonvisual-physical-transition-provider.v1","mode":"analytical_repository_fixture"}
INPUTS = {"mesh":"nonlocal-tetrahedral-chain.json","folded_geometry":"folded-nonlocal-query.json","sweep":"swept-nonlocal-ccd-query.json","contact_kinematics":"contact-jacobian-query.json","coulomb":"monolithic-coulomb-impulse-query.json","transition":"coupled-implicit-transition-query.json","solver_audit":"solver-convergence-audit-query.json","uncertainty":"uncertainty-refinement-query.json"}
ACTION = {"kind":"structured_nodal_state_and_contact_impulse","state_source":"coupled_transition.next_position_m_and_next_velocity_m_s","action_source":"coupled_transition.contact_impulse_frame_n_s"}
OUTPUT = {"contract":"worldmodel.unified-nonvisual-self-contact-transition.v1","include_collision_certificate":True,"include_contact_certificate":True,"include_convergence_certificate":True,"include_uncertainty_certificate":True}
MODALITIES = {"structured_state_input":True,"structured_state_output":True,"image_input":False,"image_output":False,"video_input":False,"video_output":False}


class UnifiedNonlocalSelfContactError(ValueError):
    pass


def _request(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    fields = {"schema","request_id","provider","operation","inputs","action_interface","output","modalities","required_evidence","user_code_files","callbacks","network_access","authority"}
    if not isinstance(value, dict) or set(value) != fields or value["schema"] != "worldmodel.unified-self-contact-transition-request.v1" or value["request_id"] != "round647-unified-nonlocal-self-contact-transition" or value["provider"] != PROVIDER or value["operation"] != "predict_nonlocal_self_contact_transition" or value["inputs"] != INPUTS or value["action_interface"] != ACTION or value["output"] != OUTPUT or value["modalities"] != MODALITIES or value["user_code_files"] != [] or value["callbacks"] != [] or value["network_access"] != "disabled" or value["authority"] != AUTHORITY:
        raise UnifiedNonlocalSelfContactError("unified self-contact request differs")
    evidence = value["required_evidence"]
    if not isinstance(evidence, list) or len(evidence) != 8 or [item.get("gate") for item in evidence if isinstance(item, dict)] != list(range(1, 9)) or any(set(item) != {"gate","file","schema","evidence_identity"} for item in evidence):
        raise UnifiedNonlocalSelfContactError("evidence manifest differs")
    return value


def compile_unified_nonlocal_self_contact(request_path: Path, evidence_root: Path) -> dict[str, Any]:
    request = _request(request_path)
    base = request_path.resolve().parent
    inputs: dict[str, tuple[Path, Any]] = {}
    input_hashes: dict[str, str] = {}
    for key, filename in request["inputs"].items():
        if Path(filename).name != filename:
            raise UnifiedNonlocalSelfContactError("input path traversal differs")
        path = (base / filename).resolve()
        if path.parent != base or not path.is_file():
            raise UnifiedNonlocalSelfContactError(key + " input differs")
        value = json.loads(path.read_text(encoding="utf-8"))
        inputs[key] = (path, value)
        input_hashes[key] = hashlib.sha256(canonical(value)).hexdigest()

    evidence_root = evidence_root.resolve()
    gate_paths: list[Path] = []
    identities: list[str] = []
    evidence_values: list[dict[str, Any]] = []
    for expected in request["required_evidence"]:
        filename = expected["file"]
        if Path(filename).name != filename:
            raise UnifiedNonlocalSelfContactError("evidence path traversal differs")
        path = (evidence_root / filename).resolve()
        if path.parent != evidence_root or not path.is_file():
            raise UnifiedNonlocalSelfContactError("evidence file differs")
        value = json.loads(path.read_text(encoding="utf-8"))
        stored = value.get("evidence_identity")
        unsigned = dict(value)
        unsigned.pop("evidence_identity", None)
        if value.get("gate") != expected["gate"] or value.get("schema") != expected["schema"] or value.get("status") != "pass" or stored != expected["evidence_identity"] or stored != hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("physical_execution_authorized") is not False:
            raise UnifiedNonlocalSelfContactError("evidence identity differs")
        gate_paths.append(path)
        identities.append(stored)
        evidence_values.append(value)

    with tempfile.TemporaryDirectory(prefix="wm647-provider-") as temporary:
        root = Path(temporary)
        canonical_inputs: dict[str, Path] = {}
        for key, (_, value) in inputs.items():
            canonical_inputs[key] = root / request["inputs"][key]
            canonical_inputs[key].write_bytes(canonical(value))
        try:
            closest = compile_nonlocal_closest_points(gate_paths[0], canonical_inputs["mesh"], canonical_inputs["folded_geometry"])
            swept = compile_swept_nonlocal_ccd(gate_paths[1], canonical_inputs["mesh"], canonical_inputs["sweep"])
            jacobian = compile_nonlocal_contact_jacobian(gate_paths[1], gate_paths[2], canonical_inputs["mesh"], canonical_inputs["sweep"], canonical_inputs["contact_kinematics"])
            coulomb = compile_monolithic_nonlocal_coulomb(gate_paths[1], gate_paths[2], gate_paths[3], canonical_inputs["mesh"], canonical_inputs["sweep"], canonical_inputs["contact_kinematics"], canonical_inputs["coulomb"])
            transition = compile_coupled_implicit_transition(gate_paths[1], gate_paths[2], gate_paths[3], gate_paths[4], canonical_inputs["mesh"], canonical_inputs["sweep"], canonical_inputs["contact_kinematics"], canonical_inputs["coulomb"], canonical_inputs["transition"])
            audit = compile_solver_convergence_audit(gate_paths[1], gate_paths[2], gate_paths[3], gate_paths[4], gate_paths[5], canonical_inputs["mesh"], canonical_inputs["sweep"], canonical_inputs["contact_kinematics"], canonical_inputs["coulomb"], canonical_inputs["transition"], canonical_inputs["solver_audit"])
            uncertainty = compile_nonlocal_uncertainty_refinement(gate_paths[1], gate_paths[2], gate_paths[3], gate_paths[4], gate_paths[6], canonical_inputs["mesh"], canonical_inputs["sweep"], canonical_inputs["contact_kinematics"], canonical_inputs["coulomb"], canonical_inputs["transition"], canonical_inputs["uncertainty"])
        except (OSError, ValueError) as exc:
            raise UnifiedNonlocalSelfContactError(str(exc)) from exc

    expected_receipts = (
        closest["closest_point_receipt_id"] == evidence_values[1]["closest_point_receipt_id"],
        swept["swept_ccd_receipt_id"] == evidence_values[2]["swept_ccd_receipt_id"],
        jacobian["contact_jacobian_receipt_id"] == evidence_values[3]["contact_jacobian_receipt_id"],
        coulomb["monolithic_coulomb_receipt_id"] == evidence_values[4]["monolithic_coulomb_receipt_id"],
        transition["coupled_implicit_transition_receipt_id"] == evidence_values[5]["coupled_implicit_transition_receipt_id"],
        audit["solver_convergence_audit_receipt_id"] == evidence_values[6]["solver_convergence_audit_receipt_id"],
        uncertainty["uncertainty_refinement_receipt_id"] == evidence_values[7]["uncertainty_refinement_receipt_id"],
    )
    if not all(expected_receipts):
        raise UnifiedNonlocalSelfContactError("composed gate receipt differs")

    provider_receipt = {"provider_id":PROVIDER["provider_id"],"provider_interface":PROVIDER["interface"],"operation":request["operation"],"request_id":request["request_id"],"gate8_evidence_identity":identities[-1],"coupled_implicit_transition_receipt_id":transition["coupled_implicit_transition_receipt_id"],"solver_convergence_audit_receipt_id":audit["solver_convergence_audit_receipt_id"],"uncertainty_refinement_receipt_id":uncertainty["uncertainty_refinement_receipt_id"]}
    provider_receipt["provider_receipt_id"] = hashlib.sha256(canonical(provider_receipt)).hexdigest()
    output = {
        "schema":"worldmodel.unified-nonvisual-self-contact-transition.v1",
        "status":"unified_nonlocal_self_contact_transition_verified",
        "request_id":request["request_id"],
        "provider":PROVIDER,
        "provider_receipt":provider_receipt,
        "operation":request["operation"],
        "time_step_s":transition["time_step_s"],
        "input_canonical_sha256":input_hashes,
        "evidence_identities":identities,
        "node_ids":transition["node_order"],
        "next_state":{"time":{"tick":1,"seconds":transition["time_step_s"]},"position_m":transition["next_position_m"],"velocity_m_s":transition["next_velocity_m_s"]},
        "collision_certificate":{"pair":swept["pair"],"time_of_impact_s":swept["time_of_impact"]["time_s"],"time_of_impact_bracket_width_s":swept["time_of_impact"]["bracket_width_s"],"no_earlier_contact_certificate":swept["no_earlier_contact_certificate"]},
        "contact_certificate":{"regime":transition["contact_regime"],"contact_impulse_frame_n_s":transition["contact_impulse_frame_n_s"],"equality_residual_m_s":transition["equality_residual_m_s"],"stationarity_residual_n_s":transition["stationarity_residual_n_s"],"normal_complementarity_residual_n_m":transition["normal_complementarity_residual_n_m"],"coulomb_cone_residual_n_s":transition["coulomb_cone_residual_n_s"],"frictional_work_j":transition["frictional_work_j"],"mechanical_energy_change_j":transition["mechanical_energy_change_j"],"minimum_next_element_volume_m3":transition["minimum_next_element_volume_m3"],"next_contact_gap_m":transition["next_contact_gap_m"]},
        "convergence_certificate":{"refinement_run_count":audit["refinement_run_count"],"minimum_observed_velocity_convergence_order":audit["minimum_observed_velocity_convergence_order"],"all_complementarity_verified":audit["all_complementarity_verified"],"all_energy_dissipation_verified":audit["all_energy_dissipation_verified"],"all_momentum_conservation_verified":audit["all_momentum_conservation_verified"]},
        "uncertainty_certificate":{"event_time_interval_s":uncertainty["event_time_interval_s"],"friction_coefficients":[run["friction_coefficient"] for run in uncertainty["friction_runs"]],"minimum_observed_velocity_convergence_order":uncertainty["minimum_observed_velocity_convergence_order"],"all_uncertainty_extrema_verified":uncertainty["all_uncertainty_extrema_verified"]},
        "user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,
        "image_inputs_processed":0,"image_outputs_generated":0,"video_inputs_processed":0,"video_outputs_generated":0,
        "repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY,
    }
    output["unified_self_contact_transition_receipt_id"] = hashlib.sha256(canonical(output)).hexdigest()
    return output

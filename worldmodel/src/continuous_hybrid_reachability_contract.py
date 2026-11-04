from __future__ import annotations

import hashlib
import itertools
import json
import math
from pathlib import Path
from typing import Any

from src.nonlocal_tetrahedral_chain_contract import AUTHORITY, canonical

SEAL_IDENTITY = "ba89646f39c349592edf378ddd53729ac3f528448928a0471522a66602c56fd1"
SEAL_SCHEMA = "worldmodel.round652.packaging-regression-seal-evidence.v1"
AXES = (
    ("rigid_center_x_offset_m", "m", -2e-7, 2e-7),
    ("rigid_center_y_offset_m", "m", -2e-7, 2e-7),
    ("rigid_center_z_offset_m", "m", -5e-9, 5e-9),
    ("rigid_normal_velocity_offset_m_s", "m/s", -2e-4, 2e-4),
    ("actuator_gain", "1", .98, 1.02),
)
MODES = (
    "separated", "environment_contact", "interbody_contact",
    "coupled_environment_and_interbody_contact",
)
TRIGGERS = (
    "environment_gap_sign_indeterminate", "interbody_gap_sign_indeterminate",
    "normal_velocity_sign_indeterminate", "stick_slide_regime_indeterminate",
    "taylor_remainder_exceeds_budget",
)
CERTIFICATES = (
    "initial_box_coverage", "mode_guard_coverage_without_gaps",
    "per_mode_flow_inclusion", "reset_map_inclusion",
    "child_union_covers_parent", "terminal_constraint_interval_bounds",
    "unresolved_cells_force_abstention",
)


class ContinuousHybridReachabilityContractError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ContinuousHybridReachabilityContractError("JSON root differs")
    return value


def _verify_seal(path: Path) -> dict[str, Any]:
    value = _load(path); unsigned = dict(value); stored = unsigned.pop("evidence_identity", None)
    if (
        value.get("schema") != SEAL_SCHEMA or value.get("round") != 652
        or value.get("gate") != 10 or value.get("status") != "pass"
        or value.get("seal_gate_closed") is not True or stored != SEAL_IDENTITY
        or stored != hashlib.sha256(canonical(unsigned)).hexdigest()
        or value.get("physical_execution_authorized") is not False
    ):
        raise ContinuousHybridReachabilityContractError("Round 652 seal differs")
    return value


def compile_continuous_hybrid_reachability_contract(seal_path: Path, contract_path: Path) -> dict[str, Any]:
    _verify_seal(seal_path); q = _load(contract_path)
    if set(q) != {"schema", "contract_id", "round_652_seal_evidence_identity", "uncertainty_domain", "validated_numerics", "hybrid_modes", "subdivision_triggers", "required_certificates", "claim_policy", "modalities", "authority"}:
        raise ContinuousHybridReachabilityContractError("contract fields differ")
    if q["schema"] != "worldmodel.continuous-hybrid-reachability-contract.v1" or q["contract_id"] != "round653-five-axis-continuous-contact-mode-inclusion" or q["round_652_seal_evidence_identity"] != SEAL_IDENTITY:
        raise ContinuousHybridReachabilityContractError("contract identity differs")
    if q["authority"] != AUTHORITY or q["modalities"] != {"image_input": False, "image_output": False, "video_input": False, "video_output": False}:
        raise ContinuousHybridReachabilityContractError("modality or authority differs")
    domain = q["uncertainty_domain"]
    expected_axes = [{"name": n, "unit": u, "lower": lo, "upper": hi} for n, u, lo, hi in AXES]
    if domain != {"representation": "closed_axis_aligned_box", "axes": expected_axes, "continuum_cardinality": "uncountable", "endpoint_vertices_are_diagnostics_only": True}:
        raise ContinuousHybridReachabilityContractError("continuous uncertainty domain differs")
    if any(not all(math.isfinite(float(a[k])) for k in ("lower", "upper")) or a["lower"] >= a["upper"] for a in expected_axes):
        raise ContinuousHybridReachabilityContractError("axis bounds differ")
    numerics = q["validated_numerics"]
    if numerics != {"enclosure": "second_order_taylor_model_with_interval_remainder", "rounding": "outward_directed", "dependency_tracking": "named_noise_symbols_preserved_across_depth", "maximum_subdivision_depth": 12, "minimum_axis_width_fraction": 2**-12}:
        raise ContinuousHybridReachabilityContractError("validated numerics differ")
    if tuple(q["hybrid_modes"]) != MODES or tuple(q["subdivision_triggers"]) != TRIGGERS or tuple(q["required_certificates"]) != CERTIFICATES:
        raise ContinuousHybridReachabilityContractError("hybrid obligations differ")
    if q["claim_policy"] != {"continuous_containment_requires_every_cell_certified": True, "corner_sampling_is_not_containment_evidence": True, "unresolved_or_budget_exhausted": "abstain", "learned_calibration_claimed": False}:
        raise ContinuousHybridReachabilityContractError("claim policy differs")
    widths = {a["name"]: a["upper"] - a["lower"] for a in expected_axes}
    vertices = [dict(zip((a[0] for a in AXES), values)) for values in itertools.product(*((a[2], a[3]) for a in AXES))]
    obligations = [{"mode": mode, "guard_coverage_required": True, "flow_inclusion_required": True, "reset_inclusion_required": mode != "separated"} for mode in MODES]
    result = {
        "schema": "worldmodel.continuous-hybrid-reachability-plan.v1",
        "status": "continuous_inclusion_obligations_materialized",
        "contract_id": q["contract_id"], "round_652_seal_evidence_identity": SEAL_IDENTITY,
        "uncertainty_dimension": len(AXES), "uncertainty_axes": expected_axes,
        "axis_widths": widths, "domain_is_continuous": True,
        "diagnostic_endpoint_vertex_count": len(vertices),
        "endpoint_vertices": vertices, "endpoint_vertices_are_containment_proof": False,
        "validated_numerics": numerics, "hybrid_modes": list(MODES),
        "mode_obligations": obligations, "subdivision_triggers": list(TRIGGERS),
        "required_certificates": list(CERTIFICATES), "claim_policy": q["claim_policy"],
        "continuous_containment_claimed": False, "reachability_executed": False,
        "unresolved_cells_require_abstention": True, "repository_fixture_only": True,
        "visual_processing_performed": False, "training_executed": False,
        "hardware_dispatch_performed": False, "safety_approval_received": False,
        "deployment_approved": False, "physical_execution_authorized": False,
        "authority": AUTHORITY,
    }
    result["continuous_hybrid_reachability_contract_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result

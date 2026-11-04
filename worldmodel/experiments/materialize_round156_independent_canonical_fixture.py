"""Materialize a small analytical canonical fixture without training."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "examples" / "round156_independent_canonical"
ROLES = ("fit_observational", "fit_on_policy", "calibration")
ACTIONS = ((0.0, 0.0), (0.6, 0.0), (-0.6, 0.0), (0.0, 0.6), (0.0, -0.6), (0.4, 0.4), (-0.4, -0.4))
MECHANISMS = (0.12, 0.28)


def canonical(value: Any) -> bytes:
    return (json.dumps(value, separators=(",", ":"), sort_keys=True) + "\n").encode()


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest(path: Path) -> str:
    return digest_bytes(path.read_bytes())


def rows_for(role: str) -> list[dict[str, Any]]:
    role_offset = {"fit_observational": -0.03, "fit_on_policy": 0.0, "calibration": 0.03}[role]
    rows = []
    for mechanism_index, damping in enumerate(MECHANISMS):
        for action_index, (ax, ay) in enumerate(ACTIONS):
            for depth in range(1, 10):
                contact = action_index in {1, 3, 5} and (depth + mechanism_index) % 3 != 0
                gain = (0.52 - 0.5 * damping) if contact else 0.04
                vx, vy = gain * ax, gain * ay
                impulse = math.hypot(ax, ay) * (1.0 - damping) * 0.18 if contact else 0.0
                object_x = -0.45 + 0.045 * depth + role_offset
                object_y = -0.12 + 0.08 * mechanism_index
                rows.append({
                    "record_id": f"{role}:{mechanism_index}:{action_index}:{depth}",
                    "role": role,
                    "branch_depth": depth,
                    "robot_position_m": [round(object_x - 0.16, 9), round(object_y, 9)],
                    "object_position_m": [round(object_x, 9), round(object_y, 9)],
                    "object_velocity_m_s": [round(vx, 9), round(vy, 9)],
                    "action_vector_m_s": [ax, ay],
                    "duration_s": 0.2,
                    "contact_occurred": contact,
                    "normal_impulse_n_s": round(impulse, 9),
                    "mechanism_fingerprint": {"linear_damping": damping, "analytical_family": "independent-planar-v1"},
                })
    return rows


def materialize(output: Path = DEFAULT_OUTPUT) -> dict[str, Path]:
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    role_rows = {role: rows_for(role) for role in ROLES}
    artifacts = []
    all_rows = []
    for role in ROLES:
        path = output / f"{role}.jsonl"
        payload = b"".join(canonical(row) for row in role_rows[role])
        path.write_bytes(payload)
        artifacts.append({"role": role, "path": f"{role}.jsonl", "sha256": digest_bytes(payload)})
        all_rows.extend(role_rows[role])

    speeds = [math.hypot(*row["object_velocity_m_s"]) for row in all_rows]
    positions = [abs(value) for row in all_rows for key in ("robot_position_m", "object_position_m") for value in row[key]]
    manifest = {
        "schema_version": "worldmodel-recursive-dataset-manifest/1.1",
        "dataset": {"id": "independent-analytical-planar-mini", "version": "1.0.0", "producer": "independent canonical fixture author", "license": "CC0-1.0", "source_kind": "analytical-simulator"},
        "contract": {"state_schema": "structured-planar-physical-state/1.0", "action_schema": "cartesian-velocity-action/1.0", "frame": "world", "length_unit": "m", "velocity_unit": "m/s", "time_unit": "s", "impulse_unit": "N*s", "control_dt_s": 0.2},
        "required_fields": ["robot_position_m", "object_position_m", "object_velocity_m_s", "action_vector_m_s", "duration_s", "contact_occurred", "normal_impulse_n_s", "mechanism_fingerprint"],
        "roles": {**{role: len(role_rows[role]) for role in ROLES}, "test": 0},
        "coverage": {"programs": 42, "distinct_actions": len(ACTIONS), "mechanism_settings": len(MECHANISMS), "branch_depths": list(range(1, 10)), "contact_records": sum(row["contact_occurred"] for row in all_rows), "noncontact_records": sum(not row["contact_occurred"] for row in all_rows), "maximum_abs_position_m": max(positions), "maximum_object_speed_m_s": max(speeds)},
        "artifacts": artifacts,
    }
    manifest_path = output / "dataset_manifest.json";manifest_path.write_bytes(canonical(manifest))

    recipe = {
        "recipe_schema_version": "worldmodel-recursive-training-recipe/1.0", "id": "recursive-physical-transition", "version": "1.0.0", "mode": "independent-canonical-readiness",
        "core_model_family": "regime-aware equivariant physical transition",
        "objectives": ["displacement_vector_m", "object_velocity_vector_m_s", "contact_occurrence", "conditional_normal_impulse_n_s"],
        "constraints": ["finite dimensioned state and action", "separate occurrence and conditional impulse heads", "independent safety ownership"],
        "selection_role": "fit roles only", "calibration": "disjoint calibration role", "unsupported": ["pixels or video", "automatic deployment authority", "hardware approval"],
    }
    plan_without_id = {
        "schema_version": "worldmodel-resolved-recursive-training-plan/1.0", "project": {"name": "independent-canonical-mini", "owner": "fixture author", "purpose": "Exercise readiness expressivity without fitting"},
        "recipe": recipe,
        "data_roles": {"fit_observational_transitions": len(role_rows["fit_observational"]), "fit_on_policy_interventions": len(role_rows["fit_on_policy"]), "calibration_transitions": len(role_rows["calibration"]), "opened_transfer_transitions": 0, "future_reserved_mechanisms": ["held-out-linear-damping-0.35"]},
        "execution": {"action": "resolve-only", "compute_profile": "cpu", "random_seeds": [101, 211]},
        "status": {"validated": True, "resolved": True, "trained": False, "evaluated": False, "simulation_eligible": False, "hardware_approved": False},
    }
    plan = {**plan_without_id, "run_id": digest_bytes(canonical(plan_without_id))[:16]}
    plan_path = output / "resolved_training_plan.json";plan_path.write_bytes(canonical(plan))

    embodiment = {
        "schema_version": "worldmodel-recursive-embodiment-manifest/1.0",
        "embodiment": {"id": "independent-three-axis-planar-carriage", "version": "1.0.0", "degrees_of_freedom": 3, "description": "Three-axis carriage exposing a canonical planar Cartesian control slice"},
        "state_interface": {"frame": "world", "position_unit": "m", "velocity_unit": "m/s", "required_fields": ["robot_position_m", "object_position_m", "object_velocity_m_s", "contact_occurred", "normal_impulse_n_s"]},
        "action_interface": {"control_mode": "cartesian_velocity", "frame": "world", "velocity_unit": "m/s", "duration_unit": "s", "control_hz": 5.0, "maximum_speed_m_s": 0.75},
        "limits": {"workspace_half_extent_m": 2.0, "maximum_object_speed_m_s": 1.0},
        "adapter": {"id": "independent-carriage-canonical-adapter", "version": "1.0.0", "contains_planning_logic": False, "contains_world_dynamics": False},
        "hardware_status": {"hardware_validated": False, "independent_safety_controller_required": True},
    }
    embodiment_path = output / "embodiment_manifest.json";embodiment_path.write_bytes(canonical(embodiment))

    maxima = {}
    for role, rows in role_rows.items():
        maxima[role] = {
            "command_speed_m_s": max(math.hypot(*row["action_vector_m_s"]) for row in rows),
            "pre_object_speed_m_s": 0.0,
            "post_object_speed_m_s": max(math.hypot(*row["object_velocity_m_s"]) for row in rows),
            "absolute_position_m": max(abs(value) for row in rows for key in ("robot_position_m", "object_position_m") for value in row[key]),
        }
    policy = {
        "schema_version": "worldmodel-envelope-policy-manifest/1.0", "records_classified": len(all_rows),
        "classes": ["deployment_supported", "extreme_outcome_training_only", "recovery_training_only", "invalid_command", "invalid_workspace"],
        "counts": {"all": {"deployment_supported": len(all_rows)}, **{role: {"deployment_supported": len(rows)} for role, rows in role_rows.items()}},
        "maxima": maxima,
        "policy": {"calibration_policy": "preserve_disjoint_role", "clipping_allowed": False, "command_speed_limit_m_s": 0.75, "deployment_object_speed_limit_m_s": 1.0, "extreme_input_disposition": "retain_recovery_training_only", "extreme_outcome_disposition": "retain_training_only", "numeric_tolerance": 1e-12, "relabeling_allowed": False, "runtime_out_of_envelope_disposition": "abstain_and_safe_controller", "workspace_half_extent_m": 2.0},
        "invariants": {"values_modified": 0, "values_clipped": 0, "labels_rewritten": 0, "original_roles_preserved": True, "runtime_authority_requires_deployment_supported_input": True, "out_of_envelope_runtime_disposition": "abstain_and_safe_controller"},
        "lineage": {"record_derived_dataset_manifest": digest(manifest_path)},
    }
    policy_path = output / "envelope_policy_manifest.json";policy_path.write_bytes(canonical(policy))
    return {"resolved_recipe_plan": plan_path, "record_derived_dataset_manifest": manifest_path, "envelope_policy_manifest": policy_path, "embodiment_manifest": embodiment_path}


if __name__ == "__main__":
    print(json.dumps({key: str(path) for key, path in materialize().items()}, indent=2, sort_keys=True))

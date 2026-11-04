"""Materialize explicit pre/action/post transitions for semantic re-derivation."""
from __future__ import annotations

import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import ACTIONS, MECHANISMS, ROLES, canonical, digest_bytes, materialize as materialize_base

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "examples" / "round158_semantic_transitions"
PHYSICAL_FIELDS = ["pre_robot_position_m", "pre_object_position_m", "pre_object_velocity_m_s", "action_vector_m_s", "duration_s", "post_robot_position_m", "post_object_position_m", "post_object_velocity_m_s", "contact_occurred", "normal_impulse_n_s", "mechanism_fingerprint"]


def rows_for(role: str) -> list[dict[str, Any]]:
    role_offset = {"fit_observational": -0.035, "fit_on_policy": 0.0, "calibration": 0.035}[role]
    rows = []
    for mechanism_index, damping in enumerate(MECHANISMS):
        for action_index, (ax, ay) in enumerate(ACTIONS):
            program_id = f"{role}:mechanism-{mechanism_index}:action-{action_index}"
            for depth in range(1, 10):
                contact = action_index in {1, 3, 5} and (depth + mechanism_index) % 3 != 0
                pre_velocity = (0.018 * ((depth % 3) - 1), 0.012 * (mechanism_index * 2 - 1))
                gain = (0.52 - 0.5 * damping) if contact else 0.04
                post_velocity = ((1.0 - damping * 0.2) * pre_velocity[0] + gain * ax, (1.0 - damping * 0.2) * pre_velocity[1] + gain * ay)
                pre_object = (-0.46 + 0.045 * depth + role_offset, -0.13 + 0.08 * mechanism_index)
                pre_robot = (pre_object[0] - 0.16, pre_object[1])
                post_robot = (pre_robot[0] + ax * 0.2, pre_robot[1] + ay * 0.2)
                post_object = (pre_object[0] + post_velocity[0] * 0.2, pre_object[1] + post_velocity[1] * 0.2)
                impulse = math.hypot(ax, ay) * (1.0 - damping) * 0.18 if contact else 0.0
                vector = lambda value: [round(float(value[0]), 12), round(float(value[1]), 12)]
                rows.append({
                    "record_id": f"{program_id}:depth-{depth}", "program_id": program_id, "role": role, "branch_depth": depth,
                    "pre_robot_position_m": vector(pre_robot), "pre_object_position_m": vector(pre_object), "pre_object_velocity_m_s": vector(pre_velocity),
                    "action_vector_m_s": [ax, ay], "duration_s": 0.2,
                    "post_robot_position_m": vector(post_robot), "post_object_position_m": vector(post_object), "post_object_velocity_m_s": vector(post_velocity),
                    "contact_occurred": contact, "normal_impulse_n_s": round(impulse, 12),
                    "mechanism_fingerprint": {"linear_damping": damping, "analytical_family": "explicit-transition-v1"},
                })
    return rows


def _speed(value: list[float]) -> float:
    return math.hypot(float(value[0]), float(value[1]))


def materialize(output: Path = DEFAULT_OUTPUT) -> dict[str, Path]:
    output = output.resolve();base = materialize_base(output);role_rows = {role: rows_for(role) for role in ROLES};artifacts=[];all_rows=[]
    for role,rows in role_rows.items():
        path=output/f"{role}.jsonl";payload=b"".join(canonical(row)for row in rows);path.write_bytes(payload);artifacts.append({"role":role,"path":path.name,"sha256":digest_bytes(payload)});all_rows.extend(rows)
    positions=[abs(value)for row in all_rows for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")for value in row[key]]
    speeds=[_speed(row[key])for row in all_rows for key in("pre_object_velocity_m_s","post_object_velocity_m_s")]
    manifest={"schema_version":"worldmodel-recursive-dataset-manifest/1.2","record_schema":"worldmodel-canonical-physical-transition/1.0","dataset":{"id":"explicit-transition-analytical-mini","version":"1.0.0","producer":"independent canonical fixture author","license":"CC0-1.0","source_kind":"analytical-simulator"},"contract":{"state_schema":"structured-planar-physical-state/1.0","action_schema":"cartesian-velocity-action/1.0","frame":"world","length_unit":"m","velocity_unit":"m/s","time_unit":"s","impulse_unit":"N*s","control_dt_s":0.2},"required_fields":PHYSICAL_FIELDS,"roles":{**{role:len(rows)for role,rows in role_rows.items()},"test":0},"coverage":{"programs":len({row["program_id"]for row in all_rows}),"distinct_actions":len({tuple(row["action_vector_m_s"])for row in all_rows}),"mechanism_settings":len({json.dumps(row["mechanism_fingerprint"],sort_keys=True)for row in all_rows}),"branch_depths":sorted({row["branch_depth"]for row in all_rows}),"contact_records":sum(row["contact_occurred"]for row in all_rows),"noncontact_records":sum(not row["contact_occurred"]for row in all_rows),"maximum_abs_position_m":max(positions),"maximum_object_speed_m_s":max(speeds)},"artifacts":artifacts}
    manifest_path=output/"dataset_manifest.json";manifest_path.write_bytes(canonical(manifest))
    plan_path=base["resolved_recipe_plan"];plan=json.loads(plan_path.read_text());plan["project"]={"name":"round158-semantic-transitions","owner":"fixture author","purpose":"Re-derive portable transition semantics without training"};plan["recipe"]["mode"]="record-derived-semantic-readiness";plan_without_id={key:value for key,value in plan.items()if key!="run_id"};plan["run_id"]=hashlib.sha256(canonical(plan_without_id)).hexdigest()[:16];plan_path.write_bytes(canonical(plan))
    policy_parameters={"calibration_policy":"preserve_disjoint_role","clipping_allowed":False,"command_speed_limit_m_s":0.75,"deployment_object_speed_limit_m_s":1.0,"extreme_input_disposition":"retain_recovery_training_only","extreme_outcome_disposition":"retain_training_only","numeric_tolerance":1e-12,"relabeling_allowed":False,"runtime_out_of_envelope_disposition":"abstain_and_safe_controller","workspace_half_extent_m":2.0}
    counts=defaultdict(Counter);maxima={}
    from src.envelope_policy import classify
    for role,rows in role_rows.items():
        maximum={"command_speed_m_s":0.0,"pre_object_speed_m_s":0.0,"post_object_speed_m_s":0.0,"absolute_position_m":0.0}
        for row in rows:
            positions4=[row[key]for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")];category=classify(row["action_vector_m_s"],row["pre_object_velocity_m_s"],row["post_object_velocity_m_s"],positions4,policy_parameters);counts["all"][category]+=1;counts[role][category]+=1
            maximum["command_speed_m_s"]=max(maximum["command_speed_m_s"],_speed(row["action_vector_m_s"]));maximum["pre_object_speed_m_s"]=max(maximum["pre_object_speed_m_s"],_speed(row["pre_object_velocity_m_s"]));maximum["post_object_speed_m_s"]=max(maximum["post_object_speed_m_s"],_speed(row["post_object_velocity_m_s"]));maximum["absolute_position_m"]=max(maximum["absolute_position_m"],*[abs(value)for vector in positions4 for value in vector])
        maxima[role]=maximum
    policy={"schema_version":"worldmodel-envelope-policy-manifest/1.0","records_classified":len(all_rows),"classes":["deployment_supported","extreme_outcome_training_only","recovery_training_only","invalid_command","invalid_workspace"],"counts":{key:{category:value for category,value in sorted(counter.items())if value}for key,counter in sorted(counts.items())},"maxima":maxima,"policy":policy_parameters,"invariants":{"values_modified":0,"values_clipped":0,"labels_rewritten":0,"original_roles_preserved":True,"runtime_authority_requires_deployment_supported_input":True,"out_of_envelope_runtime_disposition":"abstain_and_safe_controller"},"lineage":{"record_derived_dataset_manifest":hashlib.sha256(manifest_path.read_bytes()).hexdigest()}}
    policy_path=output/"envelope_policy_manifest.json";policy_path.write_bytes(canonical(policy))
    return{"resolved_recipe_plan":plan_path,"record_derived_dataset_manifest":manifest_path,"envelope_policy_manifest":policy_path,"embodiment_manifest":base["embodiment_manifest"]}


if __name__=="__main__":print(json.dumps({key:str(path)for key,path in materialize().items()},indent=2,sort_keys=True))

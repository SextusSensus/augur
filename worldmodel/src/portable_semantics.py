"""Bounded-memory semantic re-derivation for portable physical transitions."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Mapping

from .contracts import ContractValidationError
from .envelope_policy import classify
from .recursive_onboarding import TRANSITION_DATA_FIELDS

STRUCTURAL_FIELDS = {"record_id", "program_id", "role", "branch_depth"}
RECORD_FIELDS = STRUCTURAL_FIELDS | TRANSITION_DATA_FIELDS
MAX_LINE_BYTES = 1_048_576


def _reject_constant(value: str) -> None:
    raise ValueError(f"nonfinite JSON constant {value}")


def _vector2(value: Any, label: str) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) != 2:
        raise ContractValidationError(f"{label} must be a two-vector")
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(float(item)) for item in value):
        raise ContractValidationError(f"{label} must contain finite numbers")
    return float(value[0]), float(value[1])


def _finite_tree(value: Any) -> bool:
    if value is None or isinstance(value, (str, bool)):return True
    if isinstance(value, (int, float)):return not isinstance(value, bool) and math.isfinite(float(value))
    if isinstance(value, list):return all(_finite_tree(item) for item in value)
    if isinstance(value, Mapping):return all(isinstance(key, str) and _finite_tree(item) for key, item in value.items())
    return False


def _maxima() -> dict[str, float]:
    return {"command_speed_m_s": 0.0, "pre_object_speed_m_s": 0.0, "post_object_speed_m_s": 0.0, "absolute_position_m": 0.0}


def _close(left: Any, right: Any, label: str) -> None:
    if isinstance(left, (int, float)) and isinstance(right, (int, float)) and not isinstance(left, bool) and not isinstance(right, bool):
        if not math.isclose(float(left), float(right), rel_tol=0.0, abs_tol=1e-12):raise ContractValidationError(f"record-derived {label} disagrees with declaration")
    elif left != right:raise ContractValidationError(f"record-derived {label} disagrees with declaration")


def derive_portable_semantics(manifest_path: Path, dataset: Mapping[str, Any], policy: Mapping[str, Any]) -> dict[str, Any]:
    """Stream every manifest leaf and verify dataset and policy declarations."""
    if dataset.get("schema_version") not in {"worldmodel-recursive-dataset-manifest/1.2", "worldmodel-recursive-dataset-manifest/1.3", "worldmodel-recursive-dataset-manifest/1.4", "worldmodel-recursive-dataset-manifest/1.5"}:return{}
    continuous=dataset["schema_version"].endswith(("/1.3","/1.4","/1.5"));grouped=dataset["schema_version"].endswith(("/1.4","/1.5"));near_duplicate=dataset["schema_version"].endswith("/1.5");record_fields=RECORD_FIELDS|({"causal_group_id"}if grouped else set());trajectory=dataset.get("trajectory_contract",{});depth_start=trajectory.get("depth_start");depth_end=trajectory.get("depth_end");resolution=dataset.get("measurement_resolution",{})
    root = manifest_path.parent.resolve();role_counts = Counter();category_counts: dict[str, Counter] = defaultdict(Counter)
    maxima: dict[str, dict[str, float]] = defaultdict(_maxima);record_ids = set();programs = set();actions = set();mechanisms = set();depths = set()
    contacts = noncontacts = records = bytes_streamed = maximum_line_bytes = continuity_comparisons = completed_programs = 0
    current_program=current_role=current_mechanism=current_group=None;current_depth=None;last_post_state=current_program_digest=current_initial_feature=current_trajectory_feature=current_contact_pattern=None;cross_role_initial_states=cross_role_trajectory_digests=0
    group_roles={};initial_signature_roles={};trajectory_digest_roles={};trajectory_digests=set();program_descriptors=[]
    def finalize_program():
        nonlocal completed_programs,current_program_digest,cross_role_trajectory_digests
        if current_depth!=depth_end:raise ContractValidationError("trajectory program ends before terminal depth")
        if grouped:
            digest=current_program_digest.hexdigest();previous=trajectory_digest_roles.get(digest)
            if previous is not None and previous!=current_role:cross_role_trajectory_digests+=1
            else:trajectory_digest_roles[digest]=current_role
            trajectory_digests.add(digest)
        if near_duplicate:program_descriptors.append((current_role,current_mechanism,tuple(current_initial_feature),tuple(current_trajectory_feature),tuple(current_contact_pattern)))
        completed_programs+=1
    control_dt = float(dataset["contract"]["control_dt_s"]);policy_parameters = policy["policy"]
    for artifact in dataset["artifacts"]:
        role = artifact["role"];path = (root / artifact["path"]).resolve()
        with path.open("rb") as stream:
            for line_number, raw in enumerate(stream, 1):
                bytes_streamed += len(raw);maximum_line_bytes = max(maximum_line_bytes, len(raw))
                if not raw.strip() or len(raw) > MAX_LINE_BYTES:raise ContractValidationError(f"invalid portable record line size: {role}:{line_number}")
                try:row = json.loads(raw, parse_constant=_reject_constant)
                except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:raise ContractValidationError(f"invalid portable JSON record: {role}:{line_number}") from exc
                if not isinstance(row, Mapping) or set(row) != record_fields:raise ContractValidationError(f"canonical transition fields differ: {role}:{line_number}")
                if row["role"] != role:raise ContractValidationError("record role disagrees with artifact role")
                record_id=row["record_id"];program_id=row["program_id"]
                if not isinstance(record_id,str)or not record_id or record_id in record_ids or not isinstance(program_id,str)or not program_id:raise ContractValidationError("record/program identity is invalid or duplicated")
                depth=row["branch_depth"]
                if not isinstance(depth,int)or isinstance(depth,bool)or depth<1:raise ContractValidationError("branch depth must be a positive integer")
                pre_robot=_vector2(row["pre_robot_position_m"],"pre robot position");pre_object=_vector2(row["pre_object_position_m"],"pre object position");pre_velocity=_vector2(row["pre_object_velocity_m_s"],"pre object velocity")
                action=_vector2(row["action_vector_m_s"],"action");post_robot=_vector2(row["post_robot_position_m"],"post robot position");post_object=_vector2(row["post_object_position_m"],"post object position");post_velocity=_vector2(row["post_object_velocity_m_s"],"post object velocity")
                duration=row["duration_s"];impulse=row["normal_impulse_n_s"];contact=row["contact_occurred"]
                if isinstance(duration,bool)or not isinstance(duration,(int,float))or not math.isclose(float(duration),control_dt,rel_tol=0,abs_tol=1e-12):raise ContractValidationError("record duration disagrees with control timing")
                if not isinstance(contact,bool)or isinstance(impulse,bool)or not isinstance(impulse,(int,float))or not math.isfinite(float(impulse))or float(impulse)<0:raise ContractValidationError("contact or impulse semantics are invalid")
                if not contact and float(impulse)!=0.0:raise ContractValidationError("noncontact record has nonzero normal impulse")
                mechanism=row["mechanism_fingerprint"]
                if not isinstance(mechanism,Mapping)or not mechanism or not _finite_tree(mechanism):raise ContractValidationError("mechanism fingerprint is invalid")
                mechanism_identity=json.dumps(mechanism,separators=(",",":"),sort_keys=True)
                if grouped:
                    causal_group=row["causal_group_id"]
                    if not isinstance(causal_group,str)or not causal_group:raise ContractValidationError("causal group identity is invalid")
                    previous_group_role=group_roles.get(causal_group)
                    if previous_group_role is not None and previous_group_role!=role:raise ContractValidationError("causal group crosses dataset roles")
                    group_roles[causal_group]=role
                if continuous:
                    pre_state=(pre_robot,pre_object,pre_velocity);post_state=(post_robot,post_object,post_velocity)
                    if program_id!=current_program:
                        if current_program is not None:finalize_program()
                        if program_id in programs:raise ContractValidationError("trajectory program is reopened or reordered")
                        if depth!=depth_start:raise ContractValidationError("trajectory program does not begin at start depth")
                        current_program=program_id;current_role=role;current_mechanism=mechanism_identity;current_group=causal_group if grouped else None;current_depth=depth;last_post_state=post_state
                        if grouped:
                            signature=hashlib.sha256((json.dumps({"pre_robot_position_m":row["pre_robot_position_m"],"pre_object_position_m":row["pre_object_position_m"],"pre_object_velocity_m_s":row["pre_object_velocity_m_s"],"mechanism_fingerprint":mechanism},separators=(",",":"),sort_keys=True)+"\n").encode()).hexdigest();previous_signature_role=initial_signature_roles.get(signature)
                            if previous_signature_role is not None and previous_signature_role!=role:cross_role_initial_states+=1
                            else:initial_signature_roles[signature]=role
                            current_program_digest=hashlib.sha256()
                        if near_duplicate:
                            current_initial_feature=[*(value/resolution["position_m"]for vector in(pre_robot,pre_object)for value in vector),*(value/resolution["velocity_m_s"]for value in pre_velocity)];current_trajectory_feature=[];current_contact_pattern=[]
                    else:
                        if role!=current_role or mechanism_identity!=current_mechanism or(grouped and causal_group!=current_group):raise ContractValidationError("trajectory invariant role, mechanism, or causal group changed")
                        if depth!=current_depth+1:raise ContractValidationError("trajectory depth is not strictly contiguous")
                        if pre_state!=last_post_state:raise ContractValidationError("trajectory post-state does not equal next pre-state")
                        current_depth=depth;last_post_state=post_state;continuity_comparisons+=1
                    if grouped:
                        normalized={key:value for key,value in row.items()if key not in{"record_id","program_id","role","causal_group_id"}};current_program_digest.update((json.dumps(normalized,separators=(",",":"),sort_keys=True)+"\n").encode())
                    if near_duplicate:
                        current_trajectory_feature.extend([*(value/resolution["position_m"]for vector in(pre_robot,pre_object,post_robot,post_object)for value in vector),*(value/resolution["velocity_m_s"]for vector in(pre_velocity,post_velocity)for value in vector),*(value/resolution["action_m_s"]for value in action),float(duration)/resolution["time_s"],float(impulse)/resolution["impulse_n_s"]]);current_contact_pattern.append(contact)
                category=classify(action,pre_velocity,post_velocity,(pre_robot,pre_object,post_robot,post_object),policy_parameters)
                record_ids.add(record_id);programs.add(program_id);actions.add(action);mechanisms.add(mechanism_identity);depths.add(depth);role_counts[role]+=1;category_counts["all"][category]+=1;category_counts[role][category]+=1;records+=1
                if contact:contacts+=1
                else:noncontacts+=1
                current=maxima[role];current["command_speed_m_s"]=max(current["command_speed_m_s"],math.hypot(*action));current["pre_object_speed_m_s"]=max(current["pre_object_speed_m_s"],math.hypot(*pre_velocity));current["post_object_speed_m_s"]=max(current["post_object_speed_m_s"],math.hypot(*post_velocity));current["absolute_position_m"]=max(current["absolute_position_m"],*[abs(value)for vector in(pre_robot,pre_object,post_robot,post_object)for value in vector])
    if continuous:
        if current_program is None:raise ContractValidationError("final trajectory program is incomplete")
        finalize_program()
        if completed_programs!=len(programs):raise ContractValidationError("trajectory program accounting is incomplete")
        if grouped and(cross_role_initial_states or cross_role_trajectory_digests):raise ContractValidationError(f"cross-role split leakage: initial_state_signature={cross_role_initial_states}, trajectory_digest={cross_role_trajectory_digests}")
    near_pairs=near_initial=near_trajectory=0;minimum_initial_distance=minimum_trajectory_distance=math.inf
    if near_duplicate:
        threshold=float(dataset["near_duplicate_contract"]["exclusion_threshold_resolution_units"])
        for index,left in enumerate(program_descriptors):
            for right in program_descriptors[index+1:]:
                if left[0]==right[0]or left[1]!=right[1]:continue
                near_pairs+=1;initial_distance=max(abs(a-b)for a,b in zip(left[2],right[2]));trajectory_distance=math.inf if left[4]!=right[4]or len(left[3])!=len(right[3])else max(abs(a-b)for a,b in zip(left[3],right[3]));minimum_initial_distance=min(minimum_initial_distance,initial_distance);minimum_trajectory_distance=min(minimum_trajectory_distance,trajectory_distance)
                if initial_distance<=threshold:near_initial+=1
                if trajectory_distance<=threshold:near_trajectory+=1
        if near_initial or near_trajectory:raise ContractValidationError(f"resolution-grounded cross-role near-duplicate leakage: initial={near_initial}, trajectory={near_trajectory}")
    derived_roles={key:role_counts.get(key,0)for key in("fit_observational","fit_on_policy","calibration","test")}
    if derived_roles!=dict(dataset["roles"]):raise ContractValidationError("record-derived role counts disagree with manifest")
    derived_coverage={"programs":len(programs),"distinct_actions":len(actions),"mechanism_settings":len(mechanisms),"branch_depths":sorted(depths),"contact_records":contacts,"noncontact_records":noncontacts,"maximum_abs_position_m":max(value["absolute_position_m"]for value in maxima.values()),"maximum_object_speed_m_s":max(max(value["pre_object_speed_m_s"],value["post_object_speed_m_s"])for value in maxima.values())}
    for key,value in derived_coverage.items():_close(value,dataset["coverage"][key],f"coverage.{key}")
    derived_counts={key:{category:count for category,count in sorted(counter.items())if count}for key,counter in sorted(category_counts.items())}
    if derived_counts!=policy.get("counts"):raise ContractValidationError("record-derived envelope counts disagree with policy")
    declared_maxima=policy.get("maxima",{})
    if set(declared_maxima)!=set(maxima):raise ContractValidationError("record-derived envelope maxima roles disagree with policy")
    for role,values in maxima.items():
        if set(declared_maxima[role])!=set(values):raise ContractValidationError("record-derived envelope maxima fields disagree with policy")
        for key,value in values.items():_close(value,declared_maxima[role][key],f"policy.maxima.{role}.{key}")
    if policy.get("records_classified")!=records:raise ContractValidationError("record-derived classified total disagrees with policy")
    result={"records_verified":records,"role_artifacts_verified":len(dataset["artifacts"]),"bytes_streamed":bytes_streamed,"maximum_line_bytes":maximum_line_bytes,"programs":len(programs),"distinct_actions":len(actions),"mechanism_settings":len(mechanisms),"branch_depths":sorted(depths),"contact_records":contacts,"noncontact_records":noncontacts,"envelope_counts":derived_counts["all"]}
    if continuous:result["trajectory_continuity"]={"programs_completed":completed_programs,"depth_start":depth_start,"depth_end":depth_end,"adjacent_state_equalities_verified":continuity_comparisons,"ordering":"strict-contiguous","continuity":"exact-post-to-next-pre"}
    if grouped:result["split_isolation"]={"causal_groups":len(group_roles),"initial_state_signatures":len(initial_signature_roles),"identity_free_trajectory_digests":len(trajectory_digests),"cross_role_causal_groups":0,"cross_role_initial_states":0,"cross_role_trajectory_digests":0}
    if near_duplicate:result["near_duplicate_isolation"]={"cross_role_same_mechanism_pairs_evaluated":near_pairs,"minimum_initial_state_distance_resolution_units":minimum_initial_distance,"minimum_trajectory_distance_resolution_units":minimum_trajectory_distance,"exclusion_threshold_resolution_units":threshold,"near_initial_state_pairs":0,"near_trajectory_pairs":0,"measurement_resolution":dict(resolution)}
    return result


__all__=["MAX_LINE_BYTES","RECORD_FIELDS","derive_portable_semantics"]

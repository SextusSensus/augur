"""Materialize exact nine-step recurrent canonical trajectory programs."""
from __future__ import annotations

import hashlib,json,math,sys
from collections import Counter,defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import ACTIONS,MECHANISMS,ROLES,canonical,digest_bytes
from materialize_round158_semantic_transition_fixture import PHYSICAL_FIELDS,materialize as materialize_base
from src.envelope_policy import classify

ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round159_continuous_trajectories"
TRAJECTORY_CONTRACT={"depth_start":1,"depth_end":9,"ordering":"strict-contiguous","continuity":"exact-post-to-next-pre","invariant_fields":["role","mechanism_fingerprint"]}
def vector(value):return[round(float(value[0]),12),round(float(value[1]),12)]
def speed(value):return math.hypot(float(value[0]),float(value[1]))
def rows_for(role:str)->list[dict[str,Any]]:
 offset={"fit_observational":-0.035,"fit_on_policy":0.0,"calibration":0.035}[role];rows=[]
 for mechanism_index,damping in enumerate(MECHANISMS):
  mechanism={"linear_damping":damping,"analytical_family":"continuous-transition-v1"}
  for action_index,(ax,ay)in enumerate(ACTIONS):
   program=f"{role}:mechanism-{mechanism_index}:action-{action_index}";pre_object=vector((-0.46+offset+0.012*action_index,-0.13+0.08*mechanism_index));pre_robot=vector((pre_object[0]-0.16,pre_object[1]));pre_velocity=vector((0.0,0.0))
   for depth in range(1,10):
    contact=action_index in{1,3,5}and(depth+mechanism_index)%3!=0;gain=(0.52-0.5*damping)if contact else 0.04
    post_velocity=vector((0.35*pre_velocity[0]+gain*ax,0.35*pre_velocity[1]+gain*ay));post_robot=vector((pre_robot[0]+ax*0.2,pre_robot[1]+ay*0.2));post_object=vector((pre_object[0]+post_velocity[0]*0.2,pre_object[1]+post_velocity[1]*0.2));impulse=math.hypot(ax,ay)*(1.0-damping)*0.18 if contact else 0.0
    rows.append({"record_id":f"{program}:depth-{depth}","program_id":program,"role":role,"branch_depth":depth,"pre_robot_position_m":pre_robot,"pre_object_position_m":pre_object,"pre_object_velocity_m_s":pre_velocity,"action_vector_m_s":[ax,ay],"duration_s":0.2,"post_robot_position_m":post_robot,"post_object_position_m":post_object,"post_object_velocity_m_s":post_velocity,"contact_occurred":contact,"normal_impulse_n_s":round(impulse,12),"mechanism_fingerprint":mechanism})
    pre_robot=list(post_robot);pre_object=list(post_object);pre_velocity=list(post_velocity)
 return rows
def materialize(output:Path=DEFAULT_OUTPUT)->dict[str,Path]:
 output=output.resolve();base=materialize_base(output);role_rows={role:rows_for(role)for role in ROLES};all_rows=[];artifacts=[]
 for role,rows in role_rows.items():path=output/f"{role}.jsonl";payload=b"".join(canonical(row)for row in rows);path.write_bytes(payload);artifacts.append({"role":role,"path":path.name,"sha256":digest_bytes(payload)});all_rows.extend(rows)
 positions=[abs(value)for row in all_rows for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")for value in row[key]];speeds=[speed(row[key])for row in all_rows for key in("pre_object_velocity_m_s","post_object_velocity_m_s")]
 manifest={"schema_version":"worldmodel-recursive-dataset-manifest/1.3","record_schema":"worldmodel-canonical-physical-transition/1.0","trajectory_contract":TRAJECTORY_CONTRACT,"dataset":{"id":"continuous-analytical-planar-mini","version":"1.0.0","producer":"independent canonical fixture author","license":"CC0-1.0","source_kind":"analytical-simulator"},"contract":{"state_schema":"structured-planar-physical-state/1.0","action_schema":"cartesian-velocity-action/1.0","frame":"world","length_unit":"m","velocity_unit":"m/s","time_unit":"s","impulse_unit":"N*s","control_dt_s":0.2},"required_fields":PHYSICAL_FIELDS,"roles":{**{role:len(rows)for role,rows in role_rows.items()},"test":0},"coverage":{"programs":len({row["program_id"]for row in all_rows}),"distinct_actions":len({tuple(row["action_vector_m_s"])for row in all_rows}),"mechanism_settings":len({json.dumps(row["mechanism_fingerprint"],sort_keys=True)for row in all_rows}),"branch_depths":list(range(1,10)),"contact_records":sum(row["contact_occurred"]for row in all_rows),"noncontact_records":sum(not row["contact_occurred"]for row in all_rows),"maximum_abs_position_m":max(positions),"maximum_object_speed_m_s":max(speeds)},"artifacts":artifacts};manifest_path=output/"dataset_manifest.json";manifest_path.write_bytes(canonical(manifest))
 plan_path=base["resolved_recipe_plan"];plan=json.loads(plan_path.read_text());plan["project"]={"name":"round159-continuous-trajectories","owner":"fixture author","purpose":"Validate exact recursive state continuity without training"};plan["recipe"]["mode"]="continuous-record-derived-readiness";without={key:value for key,value in plan.items()if key!="run_id"};plan["run_id"]=hashlib.sha256(canonical(without)).hexdigest()[:16];plan_path.write_bytes(canonical(plan))
 old_policy=json.loads(base["envelope_policy_manifest"].read_text());parameters=old_policy["policy"];counts=defaultdict(Counter);maxima={}
 for role,rows in role_rows.items():
  maximum={"command_speed_m_s":0.0,"pre_object_speed_m_s":0.0,"post_object_speed_m_s":0.0,"absolute_position_m":0.0}
  for row in rows:
   positions4=[row[key]for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")];category=classify(row["action_vector_m_s"],row["pre_object_velocity_m_s"],row["post_object_velocity_m_s"],positions4,parameters);counts["all"][category]+=1;counts[role][category]+=1;maximum["command_speed_m_s"]=max(maximum["command_speed_m_s"],speed(row["action_vector_m_s"]));maximum["pre_object_speed_m_s"]=max(maximum["pre_object_speed_m_s"],speed(row["pre_object_velocity_m_s"]));maximum["post_object_speed_m_s"]=max(maximum["post_object_speed_m_s"],speed(row["post_object_velocity_m_s"]));maximum["absolute_position_m"]=max(maximum["absolute_position_m"],*[abs(value)for v in positions4 for value in v])
  maxima[role]=maximum
 policy={**old_policy,"records_classified":len(all_rows),"counts":{key:{category:value for category,value in sorted(counter.items())if value}for key,counter in sorted(counts.items())},"maxima":maxima,"lineage":{"record_derived_dataset_manifest":hashlib.sha256(manifest_path.read_bytes()).hexdigest()}};policy_path=output/"envelope_policy_manifest.json";policy_path.write_bytes(canonical(policy))
 return{"resolved_recipe_plan":plan_path,"record_derived_dataset_manifest":manifest_path,"envelope_policy_manifest":policy_path,"embodiment_manifest":base["embodiment_manifest"]}
if __name__=="__main__":print(json.dumps({key:str(path)for key,path in materialize().items()},indent=2,sort_keys=True))

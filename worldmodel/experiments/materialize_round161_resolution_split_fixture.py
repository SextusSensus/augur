"""Materialize role-separated trajectories with dimensioned sensor resolution."""
from __future__ import annotations
import hashlib,json,math,sys
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import ROLES,canonical,digest_bytes
from materialize_round160_causal_split_fixture import SPLIT_CONTRACT,materialize as materialize_base
from src.envelope_policy import classify
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round161_resolution_split_trajectories"
MEASUREMENT_RESOLUTION={"position_m":0.001,"velocity_m_s":0.001,"action_m_s":0.001,"time_s":0.001,"impulse_n_s":0.0001}
NEAR_DUPLICATE_CONTRACT={"comparison_scope":"cross-role-same-mechanism","initial_state_metric":"maximum-component-normalized-linf","trajectory_metric":"maximum-component-normalized-linf","exclusion_threshold_resolution_units":1.0,"categorical_mismatch":"infinite-distance"}
def speed(value):return math.hypot(float(value[0]),float(value[1]))
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();base=materialize_base(output);shifts={"fit_observational":-0.2,"fit_on_policy":0.0,"calibration":0.2};all_rows=[];role_rows={};artifacts=[]
 for role in ROLES:
  path=output/f"{role}.jsonl";rows=[json.loads(line)for line in path.read_text().splitlines()];shift=shifts[role]
  for row in rows:
   for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m"):row[key][0]=round(row[key][0]+shift,12)
  payload=b"".join(canonical(row)for row in rows);path.write_bytes(payload);role_rows[role]=rows;all_rows.extend(rows);artifacts.append({"role":role,"path":path.name,"sha256":digest_bytes(payload)})
 manifest_path=base["record_derived_dataset_manifest"];manifest=json.loads(manifest_path.read_text());positions=[abs(value)for row in all_rows for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")for value in row[key]];speeds=[speed(row[key])for row in all_rows for key in("pre_object_velocity_m_s","post_object_velocity_m_s")];manifest["schema_version"]="worldmodel-recursive-dataset-manifest/1.5";manifest["measurement_resolution"]=MEASUREMENT_RESOLUTION;manifest["near_duplicate_contract"]=NEAR_DUPLICATE_CONTRACT;manifest["dataset"]["id"]="resolution-separated-causal-split-mini";manifest["artifacts"]=artifacts;manifest["coverage"]["maximum_abs_position_m"]=max(positions);manifest["coverage"]["maximum_object_speed_m_s"]=max(speeds);manifest_path.write_bytes(canonical(manifest))
 policy_path=base["envelope_policy_manifest"];policy=json.loads(policy_path.read_text());parameters=policy["policy"];counts=defaultdict(Counter);maxima={}
 for role,rows in role_rows.items():
  maximum={"command_speed_m_s":0.0,"pre_object_speed_m_s":0.0,"post_object_speed_m_s":0.0,"absolute_position_m":0.0}
  for row in rows:
   positions4=[row[key]for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")];category=classify(row["action_vector_m_s"],row["pre_object_velocity_m_s"],row["post_object_velocity_m_s"],positions4,parameters);counts["all"][category]+=1;counts[role][category]+=1;maximum["command_speed_m_s"]=max(maximum["command_speed_m_s"],speed(row["action_vector_m_s"]));maximum["pre_object_speed_m_s"]=max(maximum["pre_object_speed_m_s"],speed(row["pre_object_velocity_m_s"]));maximum["post_object_speed_m_s"]=max(maximum["post_object_speed_m_s"],speed(row["post_object_velocity_m_s"]));maximum["absolute_position_m"]=max(maximum["absolute_position_m"],*[abs(value)for vector in positions4 for value in vector])
  maxima[role]=maximum
 policy["counts"]={key:{category:value for category,value in sorted(counter.items())if value}for key,counter in sorted(counts.items())};policy["maxima"]=maxima;policy["lineage"]={"record_derived_dataset_manifest":hashlib.sha256(manifest_path.read_bytes()).hexdigest()};policy_path.write_bytes(canonical(policy))
 plan_path=base["resolved_recipe_plan"];plan=json.loads(plan_path.read_text());plan["project"]={"name":"round161-resolution-split","owner":"fixture author","purpose":"Audit near-duplicate split distance without training"};plan["recipe"]["mode"]="resolution-grounded-split-readiness";without={key:value for key,value in plan.items()if key!="run_id"};plan["run_id"]=hashlib.sha256(canonical(without)).hexdigest()[:16];plan_path.write_bytes(canonical(plan))
 return{"resolved_recipe_plan":plan_path,"record_derived_dataset_manifest":manifest_path,"envelope_policy_manifest":policy_path,"embodiment_manifest":base["embodiment_manifest"]}
if __name__=="__main__":print(json.dumps({key:str(path)for key,path in materialize().items()},indent=2,sort_keys=True))

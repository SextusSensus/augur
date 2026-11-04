"""Materialize learning roles plus a physically separated future-test role."""
from __future__ import annotations
import hashlib,json,math,sys
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import canonical,digest_bytes
from materialize_round161_resolution_split_fixture import materialize as materialize_learning
from src.envelope_policy import classify
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round162_sealed_future_test"
def speed(value):return math.hypot(float(value[0]),float(value[1]))
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();learning=materialize_learning(output);learning_manifest_path=learning["record_derived_dataset_manifest"];learning_manifest=json.loads(learning_manifest_path.read_text());calibration=[json.loads(line)for line in(output/"calibration.jsonl").read_text().splitlines()];test=[]
 for row in calibration:
  row=json.loads(json.dumps(row));row["role"]="test";row["program_id"]=row["program_id"].replace("calibration:","test:",1);row["record_id"]=row["record_id"].replace("calibration:","test:",1);row["causal_group_id"]=row["causal_group_id"].replace("calibration:","test:",1)
  for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m"):row[key][0]=round(row[key][0]+0.3,12)
  test.append(row)
 test_path=output/"future_test.jsonl";test_path.write_bytes(b"".join(canonical(row)for row in test));combined=json.loads(json.dumps(learning_manifest));combined["dataset"]={**combined["dataset"],"id":"sealed-future-test-combined-mini"};combined["roles"]["test"]=len(test);combined["artifacts"].append({"role":"test","path":test_path.name,"sha256":digest_bytes(test_path.read_bytes())})
 all_rows=[]
 for role in("fit_observational","fit_on_policy","calibration"):all_rows.extend(json.loads(line)for line in(output/f"{role}.jsonl").read_text().splitlines())
 all_rows.extend(test);positions=[abs(value)for row in all_rows for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")for value in row[key]];speeds=[speed(row[key])for row in all_rows for key in("pre_object_velocity_m_s","post_object_velocity_m_s")];combined["coverage"]={"programs":len({row["program_id"]for row in all_rows}),"distinct_actions":len({tuple(row["action_vector_m_s"])for row in all_rows}),"mechanism_settings":len({json.dumps(row["mechanism_fingerprint"],sort_keys=True)for row in all_rows}),"branch_depths":list(range(1,10)),"contact_records":sum(row["contact_occurred"]for row in all_rows),"noncontact_records":sum(not row["contact_occurred"]for row in all_rows),"maximum_abs_position_m":max(positions),"maximum_object_speed_m_s":max(speeds)};combined_path=output/"combined_evaluation_manifest.json";combined_path.write_bytes(canonical(combined))
 learning_policy=json.loads(learning["envelope_policy_manifest"].read_text());parameters=learning_policy["policy"];role_rows={role:[json.loads(line)for line in(output/f"{role}.jsonl").read_text().splitlines()]for role in("fit_observational","fit_on_policy","calibration")};role_rows["test"]=test;counts=defaultdict(Counter);maxima={}
 for role,rows in role_rows.items():
  maximum={"command_speed_m_s":0.0,"pre_object_speed_m_s":0.0,"post_object_speed_m_s":0.0,"absolute_position_m":0.0}
  for row in rows:
   positions4=[row[key]for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")];category=classify(row["action_vector_m_s"],row["pre_object_velocity_m_s"],row["post_object_velocity_m_s"],positions4,parameters);counts["all"][category]+=1;counts[role][category]+=1;maximum["command_speed_m_s"]=max(maximum["command_speed_m_s"],speed(row["action_vector_m_s"]));maximum["pre_object_speed_m_s"]=max(maximum["pre_object_speed_m_s"],speed(row["pre_object_velocity_m_s"]));maximum["post_object_speed_m_s"]=max(maximum["post_object_speed_m_s"],speed(row["post_object_velocity_m_s"]));maximum["absolute_position_m"]=max(maximum["absolute_position_m"],*[abs(value)for vector in positions4 for value in vector])
  maxima[role]=maximum
 combined_policy={**learning_policy,"records_classified":len(all_rows),"counts":{key:{category:value for category,value in sorted(counter.items())if value}for key,counter in sorted(counts.items())},"maxima":maxima,"lineage":{"record_derived_dataset_manifest":hashlib.sha256(combined_path.read_bytes()).hexdigest()}};combined_policy_path=output/"combined_evaluation_policy.json";combined_policy_path.write_bytes(canonical(combined_policy))
 return{**learning,"combined_evaluation_manifest":combined_path,"combined_evaluation_policy":combined_policy_path,"future_test_artifact":test_path}
if __name__=="__main__":print(json.dumps({key:str(path)for key,path in materialize().items()},indent=2,sort_keys=True))

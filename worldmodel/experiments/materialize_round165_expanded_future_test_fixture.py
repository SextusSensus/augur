"""Expand the sealed analytical future test with four new causal programs."""
from __future__ import annotations
import hashlib,json,math,sys
from collections import Counter,defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from materialize_round156_independent_canonical_fixture import canonical,digest_bytes
from materialize_round162_sealed_test_fixture import materialize as materialize_base
from src.envelope_policy import classify
ROOT=Path(__file__).resolve().parents[1];DEFAULT_OUTPUT=ROOT/"examples"/"round165_expanded_future_test"
def vec(x,y):return[round(float(x),12),round(float(y),12)]
def speed(v):return math.hypot(*map(float,v))
def added_programs():
 rows=[];actions=[(0.18,0.06),(-0.12,0.16)]
 for mi,damping in enumerate((.12,.28)):
  mechanism={"linear_damping":damping,"analytical_family":"continuous-transition-v1"}
  for ai,(ax,ay)in enumerate(actions):
   program=f"test:expanded-mechanism-{mi}:action-{ai}";group=f"origin:test:expanded-mechanism-{mi}:action-{ai}";pre_object=vec(.55+.07*ai,.25+.11*mi);pre_robot=vec(pre_object[0]-.16,pre_object[1]);pre_velocity=vec(0,0)
   for depth in range(1,10):
    contact=(depth+ai+mi)%3!=0;gain=(.52-.5*damping)if contact else .04;post_velocity=vec(.35*pre_velocity[0]+gain*ax,.35*pre_velocity[1]+gain*ay);post_robot=vec(pre_robot[0]+ax*.2,pre_robot[1]+ay*.2);post_object=vec(pre_object[0]+post_velocity[0]*.2,pre_object[1]+post_velocity[1]*.2);impulse=math.hypot(ax,ay)*(1-damping)*.18 if contact else 0
    rows.append({"record_id":f"{program}:depth-{depth}","program_id":program,"causal_group_id":group,"role":"test","branch_depth":depth,"pre_robot_position_m":pre_robot,"pre_object_position_m":pre_object,"pre_object_velocity_m_s":pre_velocity,"action_vector_m_s":[ax,ay],"duration_s":.2,"post_robot_position_m":post_robot,"post_object_position_m":post_object,"post_object_velocity_m_s":post_velocity,"contact_occurred":contact,"normal_impulse_n_s":round(impulse,12),"mechanism_fingerprint":mechanism});pre_robot=list(post_robot);pre_object=list(post_object);pre_velocity=list(post_velocity)
 return rows
def materialize(output:Path=DEFAULT_OUTPUT):
 output=output.resolve();base=materialize_base(output);test_path=base["future_test_artifact"];test=[json.loads(x)for x in test_path.read_text().splitlines()]+added_programs();test_path.write_bytes(b"".join(canonical(r)for r in test));manifest_path=base["combined_evaluation_manifest"];manifest=json.loads(manifest_path.read_text());manifest["dataset"]["id"]="expanded-sealed-future-test-combined-mini";manifest["roles"]["test"]=len(test)
 for item in manifest["artifacts"]:
  if item["role"]=="test":item["sha256"]=digest_bytes(test_path.read_bytes())
 all_rows=[]
 for item in manifest["artifacts"]:all_rows.extend(json.loads(x)for x in(output/item["path"]).read_text().splitlines())
 positions=[abs(x)for r in all_rows for k in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")for x in r[k]];speeds=[speed(r[k])for r in all_rows for k in("pre_object_velocity_m_s","post_object_velocity_m_s")];manifest["coverage"]={"programs":len({r["program_id"]for r in all_rows}),"distinct_actions":len({tuple(r["action_vector_m_s"])for r in all_rows}),"mechanism_settings":len({json.dumps(r["mechanism_fingerprint"],sort_keys=True)for r in all_rows}),"branch_depths":list(range(1,10)),"contact_records":sum(r["contact_occurred"]for r in all_rows),"noncontact_records":sum(not r["contact_occurred"]for r in all_rows),"maximum_abs_position_m":max(positions),"maximum_object_speed_m_s":max(speeds)};manifest_path.write_bytes(canonical(manifest))
 old=json.loads(base["combined_evaluation_policy"].read_text());parameters=old["policy"];role_rows={role:[r for r in all_rows if r["role"]==role]for role in("fit_observational","fit_on_policy","calibration","test")};counts=defaultdict(Counter);maxima={}
 for role,rows in role_rows.items():
  maximum={"command_speed_m_s":0.,"pre_object_speed_m_s":0.,"post_object_speed_m_s":0.,"absolute_position_m":0.}
  for r in rows:
   p=[r[k]for k in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m")];category=classify(r["action_vector_m_s"],r["pre_object_velocity_m_s"],r["post_object_velocity_m_s"],p,parameters);counts["all"][category]+=1;counts[role][category]+=1;maximum["command_speed_m_s"]=max(maximum["command_speed_m_s"],speed(r["action_vector_m_s"]));maximum["pre_object_speed_m_s"]=max(maximum["pre_object_speed_m_s"],speed(r["pre_object_velocity_m_s"]));maximum["post_object_speed_m_s"]=max(maximum["post_object_speed_m_s"],speed(r["post_object_velocity_m_s"]));maximum["absolute_position_m"]=max(maximum["absolute_position_m"],*[abs(x)for v in p for x in v])
  maxima[role]=maximum
 policy={**old,"records_classified":len(all_rows),"counts":{k:{c:v for c,v in sorted(x.items())if v}for k,x in sorted(counts.items())},"maxima":maxima,"lineage":{"record_derived_dataset_manifest":hashlib.sha256(manifest_path.read_bytes()).hexdigest()}};policy_path=output/"combined_evaluation_policy.json";policy_path.write_bytes(canonical(policy));return{**base,"combined_evaluation_manifest":manifest_path,"combined_evaluation_policy":policy_path,"future_test_artifact":test_path}
if __name__=="__main__":print(json.dumps({k:str(v)for k,v in materialize().items()},indent=2,sort_keys=True))

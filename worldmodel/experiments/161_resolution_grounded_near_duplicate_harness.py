"""Round 161: resolution-grounded cross-role near-duplicate Gauntlet."""
from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round161_resolution_split_fixture import DEFAULT_OUTPUT,MEASUREMENT_RESOLUTION,NEAR_DUPLICATE_CONTRACT,ROLES,materialize
ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"readiness.py";EVIDENCE=ROOT/"data"/"round-161-resolution-grounded-near-duplicates.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def run(*args,cwd,expected=0):
 result=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=30);assert result.returncode==expected,result.stdout+result.stderr;return json.loads(result.stdout if expected==0 else result.stderr)
def create_args(project,inputs):
 args=["create","--project-dir",project,"--name","resolution-split-portable","--owner","resolution fixture operator","--purpose","Reject sensor-resolution near-duplicate split leakage without training"]
 for key,path in inputs.items():args.extend(("--"+key.replace("_","-"),path))
 return args
def rows(source,role):return[json.loads(line)for line in(source/f"{role}.jsonl").read_text().splitlines()]
def write(source,role,values):(source/f"{role}.jsonl").write_bytes(b"".join(canonical(row)for row in values))
def rebind(inputs):
 path=inputs["record_derived_dataset_manifest"];doc=load(path)
 for item in doc["artifacts"]:item["sha256"]=sha(path.parent/item["path"])
 path.write_bytes(canonical(doc));policy_path=inputs["envelope_policy_manifest"];policy=load(policy_path);policy["lineage"]["record_derived_dataset_manifest"]=sha(path);policy_path.write_bytes(canonical(policy))
def refuse(temporary,index,mutation,contract=False):
 source=temporary/f"source-{index}";inputs=materialize(source)
 if contract:
  path=inputs["record_derived_dataset_manifest"];doc=load(path);mutation(doc);path.write_bytes(canonical(doc));policy=load(inputs["envelope_policy_manifest"]);policy["lineage"]["record_derived_dataset_manifest"]=sha(path);inputs["envelope_policy_manifest"].write_bytes(canonical(policy))
 else:mutation(source,inputs);rebind(inputs)
 project=temporary/f"project-{index}";error=run(*create_args(project,inputs),cwd=temporary,expected=2);assert not project.exists();return error["error"]
def tree_bytes(root):return{str(path.relative_to(root)).replace("\\","/"):path.read_bytes()for path in Path(root).rglob("*")if path.is_file()}
def copy_initial(source,delta):
 fit=rows(source,"fit_observational");cal=rows(source,"calibration")
 for key in("pre_robot_position_m","pre_object_position_m","pre_object_velocity_m_s","mechanism_fingerprint"):cal[0][key]=json.loads(json.dumps(fit[0][key]))
 cal[0]["pre_object_position_m"][0]+=delta;write(source,"calibration",cal)
def main():
 cases=[];materialize()
 with tempfile.TemporaryDirectory(prefix="worldmodel-round161-")as raw:
  temporary=Path(raw);source=temporary/"clean-source";inputs=materialize(source);manifest=load(inputs["record_derived_dataset_manifest"]);assert manifest["schema_version"]=="worldmodel-recursive-dataset-manifest/1.5"and manifest["measurement_resolution"]==MEASUREMENT_RESOLUTION and manifest["near_duplicate_contract"]==NEAR_DUPLICATE_CONTRACT
  cases.append(Case("dimensioned_resolution_contract",True,{"position_m":0.001,"velocity_m_s":0.001,"action_m_s":0.001,"time_s":0.001,"impulse_n_s":0.0001,"threshold_resolution_units":1.0,"threshold_source":"dataset measurement contract"}))
  project=temporary/"clean-project";created=run(*create_args(project,inputs),cwd=temporary);assert created["records_semantically_preverified"]==378;validated=run("validate","--project",project/"project.json",cwd=temporary);resolved=run("resolve","--project",project/"project.json",cwd=temporary);inspected=run("inspect","--package",project/"packages"/"readiness-v0_1",cwd=temporary);assert validated["readiness_id"]==resolved["readiness_id"]==inspected["readiness_id"]
  isolation=inspected["record_semantics"]["near_duplicate_isolation"];assert isolation["cross_role_same_mechanism_pairs_evaluated"]==294 and isolation["minimum_initial_state_distance_resolution_units"]==163.0 and isolation["minimum_trajectory_distance_resolution_units"]>234.99 and isolation["near_initial_state_pairs"]==isolation["near_trajectory_pairs"]==0
  cases.append(Case("double_streamed_near_duplicate_audit",True,{"readiness_id":inspected["readiness_id"],**isolation,"source_and_ingested_passes":2}))
  source_b=temporary/"source-b";inputs_b=materialize(source_b);project_b=temporary/"project-b";run(*create_args(project_b,inputs_b),cwd=temporary);shutil.rmtree(source_b);relocated=temporary/"relocated-b";project_b.rename(relocated);run("resolve","--project",relocated/"project.json",cwd=temporary);assert tree_bytes(project/"inputs")==tree_bytes(relocated/"inputs")and tree_bytes(project/"packages"/"readiness-v0_1")==tree_bytes(relocated/"packages"/"readiness-v0_1")
  cases.append(Case("portable_resolution_reproduction",True,{"source_deleted":True,"project_relocated":True,"byte_identical_inputs":True,"byte_identical_packages":True}))
  half_error=refuse(temporary,"half-resolution",lambda source,inputs:copy_initial(source,0.0005));assert"near-duplicate leakage"in half_error and"initial="in half_error
  edge_error=refuse(temporary,"one-resolution",lambda source,inputs:copy_initial(source,0.001));assert"near-duplicate leakage"in edge_error
  cases.append(Case("inclusive_resolution_boundary_refusals",True,{"half_resolution_rejected":True,"exactly_one_resolution_rejected":True,"threshold_inclusive":True,"projects_created":0}))
  above_source=temporary/"above-source";above_inputs=materialize(above_source);copy_initial(above_source,0.0011);rebind(above_inputs);above_project=temporary/"above-project";run(*create_args(above_project,above_inputs),cwd=temporary);above=run("validate","--project",above_project/"project.json",cwd=temporary);minimum=above["record_semantics"]["near_duplicate_isolation"]["minimum_initial_state_distance_resolution_units"];assert minimum>1.0 and minimum<1.101
  cases.append(Case("above_resolution_boundary_acceptance",True,{"perturbation_resolution_units":1.1,"observed_minimum_distance":minimum,"accepted":True}))
  physical_keys={"branch_depth","pre_robot_position_m","pre_object_position_m","pre_object_velocity_m_s","action_vector_m_s","duration_s","post_robot_position_m","post_object_position_m","post_object_velocity_m_s","contact_occurred","normal_impulse_n_s","mechanism_fingerprint"}
  def near_trajectory(source,inputs):
   fit=rows(source,"fit_observational");cal=rows(source,"calibration")
   for target,origin in zip(cal[:9],fit[:9]):
    for key in physical_keys:target[key]=json.loads(json.dumps(origin[key]))
    for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m"):target[key][0]+=0.0005
   write(source,"calibration",cal)
  trajectory_error=refuse(temporary,"near-trajectory",near_trajectory);assert"initial="in trajectory_error and"trajectory="in trajectory_error
  cases.append(Case("renamed_near_trajectory_refusal",True,{"identity_fields_distinct":True,"translation_resolution_units":0.5,"initial_and_full_trajectory_near_duplicate_rejected":True}))
  same_source=temporary/"same-role-source";same_inputs=materialize(same_source);fit=rows(same_source,"fit_observational")
  for key in("pre_robot_position_m","pre_object_position_m","pre_object_velocity_m_s","mechanism_fingerprint"):fit[9][key]=json.loads(json.dumps(fit[0][key]))
  write(same_source,"fit_observational",fit);rebind(same_inputs);same_project=temporary/"same-role-project";run(*create_args(same_project,same_inputs),cwd=temporary);run("validate","--project",same_project/"project.json",cwd=temporary)
  cases.append(Case("same_role_near_duplicates_allowed",True,{"copied_initial_states":1,"cross_role_only_scope_preserved":True}))
  contract_mutations=[("zero_resolution",lambda d:d["measurement_resolution"].__setitem__("position_m",0.0)),("nonfinite_resolution",lambda d:d["measurement_resolution"].__setitem__("velocity_m_s",float("inf"))),("tuned_threshold",lambda d:d["near_duplicate_contract"].__setitem__("exclusion_threshold_resolution_units",1.1)),("broadened_scope",lambda d:d["near_duplicate_contract"].__setitem__("comparison_scope","all-cross-role"))];rejected=[]
  for index,(name,mutation)in enumerate(contract_mutations):refuse(temporary,f"contract-{index}",mutation,contract=True);rejected.append(name)
  cases.append(Case("resolution_contract_refusals",True,{"mutations_rejected":rejected,"post_hoc_threshold_change_rejected":True}))
  status=inspected["status"];assert status["training_recipe_ready"]and not any(status[key]for key in("training_launch_enabled","trained","evaluated","simulation_eligible","hardware_approved"));reference=run("validate","--project",ROOT/"configs"/"round154_integrated_training_readiness.json",cwd=temporary);assert reference["readiness_id"]=="7469c401e22dd29e"
  cases.append(Case("authority_and_reference_boundary",True,{"training_calls":0,"trained":False,"simulation_eligible":False,"hardware_approved":False,"round154_identity_unchanged":True}))
 passed=sum(x.passed for x in cases);payload={"schema_version":"worldmodel-round161-evidence/1.0","round":161,"title":"Resolution-grounded cross-role near-duplicate isolation","passed":passed==len(cases),"gates_passed":passed,"gates_total":len(cases),"training_calls":0,"project_complete":False,"accepted_claim":"cross-role same-mechanism initial states and trajectories within one declared measurement-resolution unit are refused"if passed==len(cases)else"no resolution-grounded near-duplicate isolation authority","cases":[asdict(x)for x in cases],"limits":["measurement resolution is producer-declared, not hardware-attested","quadratic comparison over program summaries is not yet large-corpus benchmarked","different mechanism fingerprints are outside the near-duplicate comparison scope","no nonempty sealed future-test role, training, evaluation, simulation eligibility, or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1
if __name__=="__main__":raise SystemExit(main())

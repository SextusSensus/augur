"""Round 160: causal group and content-based split-isolation Gauntlet."""
from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round160_causal_split_fixture import DEFAULT_OUTPUT,ROLES,SPLIT_CONTRACT,materialize
ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"readiness.py";EVIDENCE=ROOT/"data"/"round-160-causal-split-isolation.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def run(*args,cwd,expected=0):
 result=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=30);assert result.returncode==expected,result.stdout+result.stderr;return json.loads(result.stdout if expected==0 else result.stderr)
def create_args(project,inputs):
 args=["create","--project-dir",project,"--name","causal-split-portable","--owner","split fixture operator","--purpose","Prove causal role isolation without training"]
 for key,path in inputs.items():args.extend(("--"+key.replace("_","-"),path))
 return args
def read_rows(source,role):return[json.loads(line)for line in(source/f"{role}.jsonl").read_text().splitlines()]
def write_rows(source,role,rows):(source/f"{role}.jsonl").write_bytes(b"".join(canonical(row)for row in rows))
def rebind(inputs):
 dataset_path=inputs["record_derived_dataset_manifest"];dataset=load(dataset_path)
 for item in dataset["artifacts"]:item["sha256"]=sha(dataset_path.parent/item["path"])
 dataset_path.write_bytes(canonical(dataset));policy_path=inputs["envelope_policy_manifest"];policy=load(policy_path);policy["lineage"]["record_derived_dataset_manifest"]=sha(dataset_path);policy_path.write_bytes(canonical(policy))
def refuse(temporary,index,mutation,contract=False):
 source=temporary/f"source-{index}";inputs=materialize(source)
 if contract:
  path=inputs["record_derived_dataset_manifest"];doc=load(path);mutation(doc);path.write_bytes(canonical(doc));policy=load(inputs["envelope_policy_manifest"]);policy["lineage"]["record_derived_dataset_manifest"]=sha(path);inputs["envelope_policy_manifest"].write_bytes(canonical(policy))
 else:mutation(source);rebind(inputs)
 project=temporary/f"project-{index}";error=run(*create_args(project,inputs),cwd=temporary,expected=2);assert not project.exists();return error["error"]
def tree_bytes(root):return{str(path.relative_to(root)).replace("\\","/"):path.read_bytes()for path in Path(root).rglob("*")if path.is_file()}
def main():
 cases=[];materialize()
 with tempfile.TemporaryDirectory(prefix="worldmodel-round160-")as raw:
  temporary=Path(raw);source=temporary/"clean-source";inputs=materialize(source);manifest=load(inputs["record_derived_dataset_manifest"]);assert manifest["schema_version"]=="worldmodel-recursive-dataset-manifest/1.4"and manifest["split_contract"]==SPLIT_CONTRACT
  role_groups={role:{row["causal_group_id"]for row in read_rows(source,role)}for role in ROLES};assert all(len(groups)==14 for groups in role_groups.values())and not(role_groups["fit_observational"]&role_groups["fit_on_policy"]or role_groups["fit_observational"]&role_groups["calibration"]or role_groups["fit_on_policy"]&role_groups["calibration"])
  cases.append(Case("declared_causal_group_truth",True,{"roles":3,"groups_per_role":14,"causal_groups":42,"cross_role_group_intersections":0,"record_schema":manifest["record_schema"]}))
  project=temporary/"clean-project";created=run(*create_args(project,inputs),cwd=temporary);assert created["records_semantically_preverified"]==378;validated=run("validate","--project",project/"project.json",cwd=temporary);resolved=run("resolve","--project",project/"project.json",cwd=temporary);inspected=run("inspect","--package",project/"packages"/"readiness-v0_1",cwd=temporary);assert validated["readiness_id"]==resolved["readiness_id"]==inspected["readiness_id"]
  isolation=inspected["record_semantics"]["split_isolation"];assert isolation=={"causal_groups":42,"initial_state_signatures":42,"identity_free_trajectory_digests":42,"cross_role_causal_groups":0,"cross_role_initial_states":0,"cross_role_trajectory_digests":0}
  cases.append(Case("double_streamed_split_isolation",True,{"readiness_id":inspected["readiness_id"],**isolation,"source_and_ingested_passes":2}))
  source_b=temporary/"source-b";inputs_b=materialize(source_b);project_b=temporary/"project-b";run(*create_args(project_b,inputs_b),cwd=temporary);shutil.rmtree(source_b);relocated=temporary/"relocated-b";project_b.rename(relocated);run("resolve","--project",relocated/"project.json",cwd=temporary);assert tree_bytes(project/"inputs")==tree_bytes(relocated/"inputs")and tree_bytes(project/"packages"/"readiness-v0_1")==tree_bytes(relocated/"packages"/"readiness-v0_1")
  cases.append(Case("portable_split_reproduction",True,{"source_deleted":True,"project_relocated":True,"byte_identical_inputs":True,"byte_identical_packages":True}))
  def cross_group(source):
   fit=read_rows(source,"fit_observational");cal=read_rows(source,"calibration");group=fit[0]["causal_group_id"]
   for row in cal[:9]:row["causal_group_id"]=group
   write_rows(source,"calibration",cal)
  group_error=refuse(temporary,"cross-group",cross_group);assert"causal group crosses"in group_error
  cases.append(Case("declared_group_cross_role_refusal",True,{"renamed_cross_role_group_rejected":True,"project_created":False}))
  def cross_initial(source):
   fit=read_rows(source,"fit_observational");cal=read_rows(source,"calibration")
   for key in("pre_robot_position_m","pre_object_position_m","pre_object_velocity_m_s","mechanism_fingerprint"):cal[0][key]=json.loads(json.dumps(fit[0][key]))
   write_rows(source,"calibration",cal)
  initial_error=refuse(temporary,"cross-initial",cross_initial);assert"initial_state_signature="in initial_error and"trajectory_digest=0"in initial_error
  cases.append(Case("hidden_initial_state_leakage_refusal",True,{"different_names_same_initial_signature_rejected":True,"trajectory_digest_collisions":0,"project_created":False}))
  normalized_keys={"branch_depth","pre_robot_position_m","pre_object_position_m","pre_object_velocity_m_s","action_vector_m_s","duration_s","post_robot_position_m","post_object_position_m","post_object_velocity_m_s","contact_occurred","normal_impulse_n_s","mechanism_fingerprint"}
  def cross_trajectory(source):
   fit=read_rows(source,"fit_observational");cal=read_rows(source,"calibration")
   for target,origin in zip(cal[:9],fit[:9]):
    for key in normalized_keys:target[key]=json.loads(json.dumps(origin[key]))
   write_rows(source,"calibration",cal)
  trajectory_error=refuse(temporary,"cross-trajectory",cross_trajectory);assert"initial_state_signature="in trajectory_error and"trajectory_digest="in trajectory_error and not trajectory_error.endswith("trajectory_digest=0")
  cases.append(Case("renamed_trajectory_content_refusal",True,{"identity_fields_changed":True,"physical_program_copied":True,"initial_and_trajectory_collisions_rejected":True,"project_created":False}))
  def mid_group(source):
   rows=read_rows(source,"fit_observational");rows[1]["causal_group_id"]="different-mid-program-origin";write_rows(source,"fit_observational",rows)
  mid_error=refuse(temporary,"mid-group",mid_group);assert"causal group changed"in mid_error
  def empty_group(source):
   rows=read_rows(source,"fit_observational");rows[0]["causal_group_id"]="";write_rows(source,"fit_observational",rows)
  empty_error=refuse(temporary,"empty-group",empty_group);assert"causal group identity"in empty_error
  contract_error=refuse(temporary,"contract",lambda d:d["split_contract"].__setitem__("group_isolation","advisory"),contract=True);assert"split isolation contract"in contract_error
  cases.append(Case("group_and_contract_semantic_refusals",True,{"mid_program_group_change_rejected":True,"empty_group_rejected":True,"weakened_contract_rejected":True}))
  same_source=temporary/"same-role-source";same_inputs=materialize(same_source);fit=read_rows(same_source,"fit_observational");shared=fit[0]["causal_group_id"]
  for row in fit[9:18]:row["causal_group_id"]=shared
  write_rows(same_source,"fit_observational",fit);rebind(same_inputs);same_project=temporary/"same-role-project";run(*create_args(same_project,same_inputs),cwd=temporary);same_report=run("validate","--project",same_project/"project.json",cwd=temporary);assert same_report["record_semantics"]["split_isolation"]["causal_groups"]==41
  cases.append(Case("related_programs_same_role_allowed",True,{"programs":42,"causal_groups":41,"shared_group_confined_to_one_role":True}))
  status=inspected["status"];assert status["training_recipe_ready"]and not any(status[key]for key in("training_launch_enabled","trained","evaluated","simulation_eligible","hardware_approved"));reference=run("validate","--project",ROOT/"configs"/"round154_integrated_training_readiness.json",cwd=temporary);assert reference["readiness_id"]=="7469c401e22dd29e"
  cases.append(Case("authority_and_reference_boundary",True,{"training_calls":0,"trained":False,"simulation_eligible":False,"hardware_approved":False,"round154_identity_unchanged":True}))
 passed=sum(x.passed for x in cases);payload={"schema_version":"worldmodel-round160-evidence/1.0","round":160,"title":"Causal split-group and content isolation","passed":passed==len(cases),"gates_passed":passed,"gates_total":len(cases),"training_calls":0,"project_complete":False,"accepted_claim":"causal groups, exact initial-state signatures, and identity-free program digests cannot cross learning roles"if passed==len(cases)else"no causal split-isolation authority","cases":[asdict(x)for x in cases],"limits":["exact signatures and digests do not detect approximate near-duplicate trajectories","causal group provenance is declared by the data producer, not externally attested","no nonempty future-test role in this fixture","no training, predictive evaluation, simulation eligibility, or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1
if __name__=="__main__":raise SystemExit(main())

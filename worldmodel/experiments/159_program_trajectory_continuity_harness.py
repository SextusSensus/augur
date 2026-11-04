"""Round 159: exact program trajectory continuity Gauntlet."""
from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round159_continuous_trajectory_fixture import DEFAULT_OUTPUT,ROLES,TRAJECTORY_CONTRACT,materialize
ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"readiness.py";EVIDENCE=ROOT/"data"/"round-159-program-trajectory-continuity.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def run(*args,cwd,expected=0):
 result=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=30);assert result.returncode==expected,result.stdout+result.stderr;return json.loads(result.stdout if expected==0 else result.stderr)
def create_args(project,inputs):
 args=["create","--project-dir",project,"--name","continuous-portable","--owner","trajectory fixture operator","--purpose","Verify exact recurrent physical trajectories without training"]
 for key,path in inputs.items():args.extend(("--"+key.replace("_","-"),path))
 return args
def rebind(inputs):
 dataset_path=inputs["record_derived_dataset_manifest"];dataset=load(dataset_path)
 for item in dataset["artifacts"]:item["sha256"]=sha(dataset_path.parent/item["path"])
 dataset_path.write_bytes(canonical(dataset));policy_path=inputs["envelope_policy_manifest"];policy=load(policy_path);policy["lineage"]["record_derived_dataset_manifest"]=sha(dataset_path);policy_path.write_bytes(canonical(policy))
def mutate_rows(inputs,mutation):
 path=inputs["record_derived_dataset_manifest"].parent/"fit_observational.jsonl";rows=[json.loads(line)for line in path.read_text().splitlines()];mutation(rows);path.write_bytes(b"".join(canonical(row)for row in rows));rebind(inputs)
def refuse(temporary,index,mutation,contract=False):
 source=temporary/f"source-{index}";inputs=materialize(source)
 if contract:
  path=inputs["record_derived_dataset_manifest"];doc=load(path);mutation(doc);path.write_bytes(canonical(doc));policy=load(inputs["envelope_policy_manifest"]);policy["lineage"]["record_derived_dataset_manifest"]=sha(path);inputs["envelope_policy_manifest"].write_bytes(canonical(policy))
 else:mutate_rows(inputs,mutation)
 project=temporary/f"project-{index}";error=run(*create_args(project,inputs),cwd=temporary,expected=2);assert not project.exists();return error["error"]
def tree_bytes(root):return{str(path.relative_to(root)).replace("\\","/"):path.read_bytes()for path in Path(root).rglob("*")if path.is_file()}
def main():
 cases=[];materialize()
 with tempfile.TemporaryDirectory(prefix="worldmodel-round159-")as raw:
  temporary=Path(raw);source=temporary/"source-clean";inputs=materialize(source);manifest=load(inputs["record_derived_dataset_manifest"]);assert manifest["schema_version"]=="worldmodel-recursive-dataset-manifest/1.3"and manifest["trajectory_contract"]==TRAJECTORY_CONTRACT
  rows=[json.loads(line)for role in ROLES for line in(source/f"{role}.jsonl").read_text().splitlines()];programs={row["program_id"]for row in rows};assert len(rows)==378 and len(programs)==42
  grouped={program:[row for row in rows if row["program_id"]==program]for program in programs};assert all([row["branch_depth"]for row in values]==list(range(1,10))for values in grouped.values());assert all(values[i]["post_robot_position_m"]==values[i+1]["pre_robot_position_m"]and values[i]["post_object_position_m"]==values[i+1]["pre_object_position_m"]and values[i]["post_object_velocity_m_s"]==values[i+1]["pre_object_velocity_m_s"]for values in grouped.values()for i in range(8))
  cases.append(Case("continuous_fixture_truth",True,{"records":378,"programs":42,"depths_per_program":9,"adjacent_equalities":336,"state_components_per_equality":3}))
  project=temporary/"clean-project";created=run(*create_args(project,inputs),cwd=temporary);assert created["records_semantically_preverified"]==378;validated=run("validate","--project",project/"project.json",cwd=temporary);resolved=run("resolve","--project",project/"project.json",cwd=temporary);inspected=run("inspect","--package",project/"packages"/"readiness-v0_1",cwd=temporary);assert validated["readiness_id"]==resolved["readiness_id"]==inspected["readiness_id"]
  continuity=inspected["record_semantics"]["trajectory_continuity"];assert continuity=={"programs_completed":42,"depth_start":1,"depth_end":9,"adjacent_state_equalities_verified":336,"ordering":"strict-contiguous","continuity":"exact-post-to-next-pre"}
  cases.append(Case("double_streamed_continuity",True,{"readiness_id":inspected["readiness_id"],**continuity,"source_and_ingested_passes":2}))
  source_b=temporary/"source-b";inputs_b=materialize(source_b);project_b=temporary/"project-b";run(*create_args(project_b,inputs_b),cwd=temporary);shutil.rmtree(source_b);project_c=temporary/"relocated-project-b";project_b.rename(project_c);run("resolve","--project",project_c/"project.json",cwd=temporary);assert tree_bytes(project/"inputs")==tree_bytes(project_c/"inputs")and tree_bytes(project/"packages"/"readiness-v0_1")==tree_bytes(project_c/"packages"/"readiness-v0_1")
  cases.append(Case("portable_continuity_reproduction",True,{"source_deleted":True,"project_relocated":True,"byte_identical_inputs":True,"byte_identical_packages":True}))
  exact_mutations=[("robot",lambda r:r[1]["pre_robot_position_m"].__setitem__(0,r[1]["pre_robot_position_m"][0]+1e-12)),("object",lambda r:r[1]["pre_object_position_m"].__setitem__(1,r[1]["pre_object_position_m"][1]+1e-12)),("velocity",lambda r:r[1]["pre_object_velocity_m_s"].__setitem__(0,r[1]["pre_object_velocity_m_s"][0]+1e-12))];exact=[]
  for i,(name,mutation)in enumerate(exact_mutations):error=refuse(temporary,f"exact-{i}",mutation);assert"does not equal"in error;exact.append(name)
  cases.append(Case("exact_state_continuity_refusals",True,{"mutations_rejected":3,"components":exact,"numeric_tolerance":0.0}))
  ordering_mutations=[("first_depth",lambda r:r[0].__setitem__("branch_depth",2)),("middle_swap",lambda r:r.__setitem__(slice(3,5),[r[4],r[3]])),("middle_depth",lambda r:r[4].__setitem__("branch_depth",4)),("new_program_midstream",lambda r:r[4].__setitem__("program_id","new-midstream-program"))];ordered=[]
  for i,(name,mutation)in enumerate(ordering_mutations):refuse(temporary,f"ordering-{i}",mutation);ordered.append(name)
  cases.append(Case("ordering_and_depth_refusals",True,{"mutations_rejected":4,"cases":ordered}))
  structural_mutations=[("missing_terminal",lambda r:r.pop(8)),("reopened_program",lambda r:r.append({**json.loads(json.dumps(r[0])),"record_id":"reopened-record"})),("duplicate_record",lambda r:r.insert(1,json.loads(json.dumps(r[0]))))];structural=[]
  for i,(name,mutation)in enumerate(structural_mutations):refuse(temporary,f"structural-{i}",mutation);structural.append(name)
  cases.append(Case("program_completeness_refusals",True,{"mutations_rejected":3,"cases":structural}))
  invariant_mutations=[("role",lambda r:r[1].__setitem__("role","calibration")),("mechanism",lambda r:r[1]["mechanism_fingerprint"].__setitem__("linear_damping",0.13))];invariants=[]
  for i,(name,mutation)in enumerate(invariant_mutations):refuse(temporary,f"invariant-{i}",mutation);invariants.append(name)
  contract_error=refuse(temporary,"contract",lambda d:d["trajectory_contract"].__setitem__("depth_end",8),contract=True);assert"continuity contract"in contract_error
  cases.append(Case("trajectory_invariant_and_contract_refusals",True,{"record_invariants_rejected":invariants,"unsupported_contract_rejected":True}))
  status=inspected["status"];assert status["training_recipe_ready"]and not any(status[key]for key in("training_launch_enabled","trained","evaluated","simulation_eligible","hardware_approved"));reference=run("validate","--project",ROOT/"configs"/"round154_integrated_training_readiness.json",cwd=temporary);assert reference["readiness_id"]=="7469c401e22dd29e"
  cases.append(Case("authority_and_reference_boundary",True,{"training_calls":0,"trained":False,"simulation_eligible":False,"hardware_approved":False,"round154_identity_unchanged":True}))
 passed=sum(x.passed for x in cases);payload={"schema_version":"worldmodel-round159-evidence/1.0","round":159,"title":"Exact program trajectory continuity","passed":passed==len(cases),"gates_passed":passed,"gates_total":len(cases),"training_calls":0,"project_complete":False,"accepted_claim":"portable nine-step programs have strict ordering, exact recurrent state continuity, invariant mechanism/role, and complete terminals"if passed==len(cases)else"no continuous trajectory readiness authority","cases":[asdict(x)for x in cases],"limits":["small analytical planar programs, not independently collected robot trajectories","one fixed nine-transition horizon","actions may vary by future schemas but are constant in this fixture","no training, predictive evaluation, simulation eligibility, or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1
if __name__=="__main__":raise SystemExit(main())

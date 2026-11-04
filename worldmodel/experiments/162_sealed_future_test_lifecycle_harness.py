"""Round 162: sealed future-test reservation and evaluation-only opening Gauntlet."""
from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round162_sealed_test_fixture import DEFAULT_OUTPUT,materialize
ROOT=Path(__file__).resolve().parents[1];READINESS=ROOT/"readiness.py";EVALUATION=ROOT/"evaluation.py";EVIDENCE=ROOT/"data"/"round-162-sealed-future-test-lifecycle.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def invoke(cli,*args,cwd,expected=0):
 result=subprocess.run([sys.executable,str(cli),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=60);assert result.returncode==expected,result.stdout+result.stderr;return json.loads(result.stdout if expected==0 else result.stderr)
def reserve_args(inputs,output):return["reserve","--learning-manifest",inputs["record_derived_dataset_manifest"],"--combined-manifest",inputs["combined_evaluation_manifest"],"--combined-policy",inputs["combined_evaluation_policy"],"--output",output]
def readiness_args(project,inputs,reservation):
 args=["create","--project-dir",project,"--name","sealed-future-test","--owner","evaluation custody fixture","--purpose","Prepare learning while keeping future test sealed"]
 for key in("resolved_recipe_plan","record_derived_dataset_manifest","envelope_policy_manifest","embodiment_manifest"):args.extend(("--"+key.replace("_","-"),inputs[key]))
 args.extend(("--sealed-evaluation-reservation",reservation));return args
def tree_bytes(root):return{str(path.relative_to(root)).replace("\\","/"):path.read_bytes()for path in Path(root).rglob("*")if path.is_file()}
def reidentity(reservation):
 without={key:value for key,value in reservation.items()if key!="reservation_id"};reservation["reservation_id"]=hashlib.sha256(canonical(without)).hexdigest()[:16]
def main():
 cases=[];materialize()
 with tempfile.TemporaryDirectory(prefix="worldmodel-round162-")as raw:
  temporary=Path(raw);source=temporary/"source";inputs=materialize(source);combined=load(inputs["combined_evaluation_manifest"]);assert combined["roles"]=={"fit_observational":126,"fit_on_policy":126,"calibration":126,"test":126}and len(combined["artifacts"])==4
  cases.append(Case("nonempty_future_test_source",True,{"learning_records":378,"future_test_records":126,"combined_records":504,"programs":56,"roles":4}))
  reservation_dir=temporary/"reservation";reserved=invoke(EVALUATION,*reserve_args(inputs,reservation_dir),cwd=temporary);inspected=invoke(EVALUATION,"inspect","--reservation",reservation_dir,cwd=temporary);assert reserved["reservation_id"]==inspected["reservation_id"]=="1fcf91825fceee9e"and inspected["test_artifact"]["records"]==126 and inspected["split_audit"]["programs"]==56 and inspected["split_audit"]["pairs_evaluated"]==588
  assert set(path.name for path in reservation_dir.iterdir())=={"reservation.json","artifact_manifest.json"}and not any(sha(path)==sha(inputs["future_test_artifact"])for path in reservation_dir.iterdir())
  cases.append(Case("sealed_split_audited_reservation",True,{"reservation_id":inspected["reservation_id"],"test_records":126,"combined_programs_audited":56,"cross_role_pairs_audited":588,"reservation_files":2,"test_bytes_present":False}))
  project=temporary/"readiness-project";created=invoke(READINESS,*readiness_args(project,inputs,reservation_dir/"reservation.json"),cwd=temporary);assert created["inputs_ingested"]==5 and"sealed_evaluation_reservation"in created["input_hashes"]
  test_sha=sha(inputs["future_test_artifact"]);shutil.rmtree(source);assert not any(path.is_file()and sha(path)==test_sha for path in project.rglob("*"));validated=invoke(READINESS,"validate","--project",project/"project.json",cwd=temporary);resolved=invoke(READINESS,"resolve","--project",project/"project.json",cwd=temporary);ready=invoke(READINESS,"inspect","--package",project/"packages"/"readiness-v0_1",cwd=temporary);assert validated["readiness_id"]==resolved["readiness_id"]==ready["readiness_id"]and ready["sealed_evaluation"]["test_bytes_in_readiness"]is False and ready["status"]["future_test_sealed"]and not ready["status"]["future_test_opened"]
  cases.append(Case("readiness_without_test_bytes",True,{"readiness_id":ready["readiness_id"],"top_level_inputs":5,"learning_records":378,"reserved_test_records":126,"test_bytes_in_project":False,"future_test_sealed":True,"future_test_opened":False}))
  source_open=temporary/"opening-source";opening_inputs=materialize(source_open);opening=temporary/"evaluation-opening";opened=invoke(EVALUATION,"open-evaluation-only","--reservation",reservation_dir,"--test-artifact",opening_inputs["future_test_artifact"],"--output",opening,cwd=temporary);assert opened["test_records"]==126 and sha(opening/"test_records.jsonl")==test_sha and opened["status"]=={"opened":True,"evaluation_only":True,"training_access_allowed":False,"training_started":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False}
  ready_after=invoke(READINESS,"inspect","--package",project/"packages"/"readiness-v0_1",cwd=temporary);assert ready_after==ready
  cases.append(Case("explicit_evaluation_only_opening",True,{"opening_id":opened["opening_id"],"test_records_opened":126,"separate_directory":True,"training_access_allowed":False,"training_started":False,"evaluated":False,"readiness_status_unchanged":True}))
  bad_test=temporary/"bad-test.jsonl";bad_test.write_bytes(opening_inputs["future_test_artifact"].read_bytes()+b"{}\n");wrong=invoke(EVALUATION,"open-evaluation-only","--reservation",reservation_dir,"--test-artifact",bad_test,"--output",temporary/"bad-opening",cwd=temporary,expected=2);assert"does not match"in wrong["error"]
  overwrite=invoke(EVALUATION,"open-evaluation-only","--reservation",reservation_dir,"--test-artifact",opening_inputs["future_test_artifact"],"--output",opening,cwd=temporary,expected=2);assert"output exists"in overwrite["error"]
  cases.append(Case("opening_integrity_refusals",True,{"wrong_test_artifact_rejected":True,"overwrite_rejected":True,"unauthorized_output_created":False}))
  source_b=temporary/"source-b";inputs_b=materialize(source_b);reservation_b=temporary/"reservation-b";invoke(EVALUATION,*reserve_args(inputs_b,reservation_b),cwd=temporary);assert tree_bytes(reservation_dir)==tree_bytes(reservation_b);opening_b=temporary/"opening-b";opened_b=invoke(EVALUATION,"open-evaluation-only","--reservation",reservation_b,"--test-artifact",inputs_b["future_test_artifact"],"--output",opening_b,cwd=temporary);assert opened_b["opening_id"]==opened["opening_id"]and tree_bytes(opening)==tree_bytes(opening_b)
  cases.append(Case("reservation_and_opening_reproduction",True,{"reservations_byte_identical":True,"openings_byte_identical":True,"stable_reservation_id":True,"stable_opening_id":True}))
  tampered=load(reservation_dir/"reservation.json");tampered["learning_artifact_hashes"]["calibration"]="0"*64;reidentity(tampered);tampered_path=temporary/"tampered-reservation.json";tampered_path.write_bytes(canonical(tampered));tampered_project=temporary/"tampered-project";invoke(READINESS,*readiness_args(tampered_project,opening_inputs,tampered_path),cwd=temporary);mismatch=invoke(READINESS,"validate","--project",tampered_project/"project.json",cwd=temporary,expected=2);assert"does not match isolated learning"in mismatch["error"]
  opened_reservation=load(reservation_dir/"reservation.json");opened_reservation["status"]["opened"]=True;reidentity(opened_reservation);opened_path=temporary/"opened-reservation.json";opened_path.write_bytes(canonical(opened_reservation));status_error=invoke(READINESS,*readiness_args(temporary/"opened-project",opening_inputs,opened_path),cwd=temporary,expected=2);assert"status boundary"in status_error["error"]
  cases.append(Case("reservation_binding_refusals",True,{"learning_hash_substitution_rejected":True,"preopened_reservation_rejected":True}))
  def leak_test(source):
   fit=[json.loads(line)for line in(source/"fit_observational.jsonl").read_text().splitlines()];test=[json.loads(line)for line in(source/"future_test.jsonl").read_text().splitlines()];keys={"branch_depth","pre_robot_position_m","pre_object_position_m","pre_object_velocity_m_s","action_vector_m_s","duration_s","post_robot_position_m","post_object_position_m","post_object_velocity_m_s","contact_occurred","normal_impulse_n_s","mechanism_fingerprint"}
   for target,origin in zip(test[:9],fit[:9]):
    for key in keys:target[key]=json.loads(json.dumps(origin[key]))
    for key in("pre_robot_position_m","pre_object_position_m","post_robot_position_m","post_object_position_m"):target[key][0]+=0.0005
   (source/"future_test.jsonl").write_bytes(b"".join(canonical(row)for row in test));manifest_path=source/"combined_evaluation_manifest.json";manifest=load(manifest_path)
   for item in manifest["artifacts"]:
    if item["role"]=="test":item["sha256"]=sha(source/item["path"])
   manifest_path.write_bytes(canonical(manifest));policy_path=source/"combined_evaluation_policy.json";policy=load(policy_path);policy["lineage"]["record_derived_dataset_manifest"]=sha(manifest_path);policy_path.write_bytes(canonical(policy))
  leak_source=temporary/"leak-source";leak_inputs=materialize(leak_source);leak_test(leak_source);leak_error=invoke(EVALUATION,*reserve_args(leak_inputs,temporary/"leak-reservation"),cwd=temporary,expected=2);assert"near-duplicate leakage"in leak_error["error"]and not(temporary/"leak-reservation").exists()
  cases.append(Case("future_test_split_leakage_refusal",True,{"renamed_half_resolution_test_copy_rejected":True,"reservation_created":False}))
  readiness_help=subprocess.run([sys.executable,str(READINESS),"--help"],text=True,capture_output=True).stdout;evaluation_help=subprocess.run([sys.executable,str(EVALUATION),"--help"],text=True,capture_output=True).stdout;assert"train"not in readiness_help and"train"not in evaluation_help and"open-evaluation-only"in evaluation_help
  assert not any(ready["status"][key]for key in("training_launch_enabled","trained","evaluated","simulation_eligible","hardware_approved"))
  cases.append(Case("authority_boundary",True,{"training_commands_present":0,"training_calls":0,"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False}))
 passed=sum(case.passed for case in cases);payload={"schema_version":"worldmodel-round162-evidence/1.0","round":162,"title":"Sealed future-test reservation and evaluation-only opening","passed":passed==len(cases),"gates_passed":passed,"gates_total":len(cases),"training_calls":0,"project_complete":False,"accepted_claim":"a nonempty split-audited future test is identity-bound but byte-inaccessible to readiness until separate evaluation-only opening"if passed==len(cases)else"no sealed future-test lifecycle authority","cases":[asdict(case)for case in cases],"limits":["software custody boundary, not cryptographic encryption or independent escrow","opening does not execute a model or compute evaluation metrics","future-test source is analytical, not independently collected robot data","no training, evaluation result, simulation eligibility, or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1
if __name__=="__main__":raise SystemExit(main())

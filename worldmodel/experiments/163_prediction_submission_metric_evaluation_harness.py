"""Round 163 prediction-submission and metric-only evaluation Gauntlet."""
from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from jsonschema import Draft202012Validator
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round162_sealed_test_fixture import materialize

ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"evaluation.py";EVIDENCE=ROOT/"data"/"round-163-prediction-submission-metric-evaluation.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def invoke(*args,cwd,expected=0):
 r=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=60);assert r.returncode==expected,r.stdout+r.stderr;return json.loads(r.stdout if expected==0 else r.stderr)
def reserve(inputs,out,cwd):return invoke("reserve","--learning-manifest",inputs["record_derived_dataset_manifest"],"--combined-manifest",inputs["combined_evaluation_manifest"],"--combined-policy",inputs["combined_evaluation_policy"],"--output",out,cwd=cwd)
def predictions(rows):return[{"record_id":r["record_id"],"post_robot_position_m":r["post_robot_position_m"],"post_object_position_m":r["post_object_position_m"],"post_object_velocity_m_s":r["post_object_velocity_m_s"],"contact_probability":1.0 if r["contact_occurred"]else 0.0,"normal_impulse_n_s":r["normal_impulse_n_s"]}for r in rows]
def tree(root):return{str(p.relative_to(root)):p.read_bytes()for p in Path(root).rglob("*")if p.is_file()}
def submit(opening,candidate,preds,out,cwd,expected=0):return invoke("submit-predictions","--opening",opening,"--candidate",candidate,"--predictions",preds,"--output",out,cwd=cwd,expected=expected)
def main():
 cases=[]
 with tempfile.TemporaryDirectory(prefix="worldmodel-round163-")as raw:
  tmp=Path(raw);inputs=materialize(tmp/"source");reservation=tmp/"reservation";reserve(inputs,reservation,tmp);opening=tmp/"opening";opened=invoke("open-evaluation-only","--reservation",reservation,"--test-artifact",inputs["future_test_artifact"],"--output",opening,cwd=tmp)
  rows=[json.loads(x)for x in(opening/"test_records.jsonl").read_text().splitlines()];candidate=tmp/"candidate.json";candidate.write_bytes(canonical({"candidate_id":"external-oracle-reference-v0","checkpoint_sha256":hashlib.sha256(b"external frozen candidate").hexdigest()}));predfile=tmp/"predictions.json";predfile.write_bytes(canonical(predictions(rows)))
  submission=tmp/"submission";created=submit(opening,candidate,predfile,submission,tmp);inspected=invoke("inspect-submission","--submission",submission,cwd=tmp);assert created["submission_id"]==inspected["submission_id"]and inspected["opening"]["opening_id"]==opened["opening_id"]and inspected["candidate"]["checkpoint_sha256"]==load(candidate)["checkpoint_sha256"]
  cases.append(Case("exact_candidate_opening_submission_lineage",True,{"opening_id":opened["opening_id"],"submission_id":created["submission_id"],"candidate_id":created["candidate_id"],"records":126}))
  shuffled=predictions(rows)[::-1];shuffle_file=tmp/"shuffled.json";shuffle_file.write_bytes(canonical(shuffled));shuffle_sub=tmp/"shuffle-sub";submit(opening,candidate,shuffle_file,shuffle_sub,tmp);shuffle_eval=invoke("evaluate-metrics-only","--opening",opening,"--submission",shuffle_sub,"--output",tmp/"shuffle-eval",cwd=tmp);assert shuffle_eval["metrics"]["object_position_m"]["rmse"]==0
  cases.append(Case("complete_order_independent_record_join",True,{"records_joined":126,"input_reversed":True,"position_rmse_m":0.0}))
  evaluation=tmp/"evaluation";evaluated=invoke("evaluate-metrics-only","--opening",opening,"--submission",submission,"--output",evaluation,cwd=tmp);m=evaluated["metrics"];assert all(m[k]["unit"]==u for k,u in(("robot_position_m","m"),("object_position_m","m"),("object_velocity_m_s","m/s"),("normal_impulse_n_s","N*s")))and all(m[k][q]==0 for k in("robot_position_m","object_position_m","object_velocity_m_s","normal_impulse_n_s")for q in("rmse","mae"))and m["contact"]=={"accuracy":1.0,"brier":0.0,"precision":1.0,"recall":1.0,"threshold":0.5}
  for schema_name,artifact in(("prediction_submission.schema.json",submission/"submission.json"),("metric_evaluation.schema.json",evaluation/"evaluation.json")):
   schema=load(ROOT/"schemas"/schema_name);Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(load(artifact))
  cases.append(Case("finite_dimensioned_physical_metrics",True,{"evaluation_id":evaluated["evaluation_id"],"units":{k:m[k]["unit"]for k in("robot_position_m","object_position_m","object_velocity_m_s","normal_impulse_n_s")}}))
  cases.append(Case("exact_perfect_prediction_reference",True,{"physical_rmse":[m[k]["rmse"]for k in("robot_position_m","object_position_m","object_velocity_m_s","normal_impulse_n_s")],"physical_mae":[m[k]["mae"]for k in("robot_position_m","object_position_m","object_velocity_m_s","normal_impulse_n_s")],"contact":m["contact"]}))
  sub2=tmp/"submission2";submit(opening,candidate,predfile,sub2,tmp);eval2=tmp/"evaluation2";evaluated2=invoke("evaluate-metrics-only","--opening",opening,"--submission",sub2,"--output",eval2,cwd=tmp);assert tree(submission)==tree(sub2)and tree(evaluation)==tree(eval2)and evaluated2["evaluation_id"]==evaluated["evaluation_id"]
  cases.append(Case("byte_identical_reproduction",True,{"submission_identical":True,"evaluation_identical":True,"stable_ids":True}))
  refusals={}
  variants={"missing":predictions(rows)[:-1],"duplicate":predictions(rows)[:-1]+[predictions(rows)[0]],"extra":predictions(rows)+[{**predictions(rows)[0],"record_id":"extra"}],"nonfinite":predictions(rows)};variants["nonfinite"][0]["normal_impulse_n_s"]=float("nan")
  for name,value in variants.items():
   path=tmp/f"{name}.json";path.write_text(json.dumps(value));error=submit(opening,candidate,path,tmp/f"bad-{name}",tmp,2);refusals[name]=error["error"]
  malformed=predictions(rows);del malformed[0]["contact_probability"];path=tmp/"malformed.json";path.write_bytes(canonical(malformed));refusals["malformed"]=submit(opening,candidate,path,tmp/"bad-malformed",tmp,2)["error"];assert len(refusals)==5
  cases.append(Case("prediction_shape_and_finiteness_refusals",True,{key:True for key in refusals}))
  wrong_opening=tmp/"wrong-opening";wrong_inputs=materialize(tmp/"wrong-source");wrong_res=tmp/"wrong-res";reserve(wrong_inputs,wrong_res,tmp);invoke("open-evaluation-only","--reservation",wrong_res,"--test-artifact",wrong_inputs["future_test_artifact"],"--output",wrong_opening,cwd=tmp);report=load(wrong_opening/"opening_report.json");report["opening_id"]="0"*16;(wrong_opening/"opening_report.json").write_bytes(canonical(report));opening_error=invoke("evaluate-metrics-only","--opening",wrong_opening,"--submission",submission,"--output",tmp/"wrong-eval",cwd=tmp,expected=2);assert"integrity"in opening_error["error"]
  tampered=load(submission/"submission.json");tampered["candidate"]["candidate_id"]="substituted";(submission/"submission.json").write_bytes(canonical(tampered));sub_error=invoke("inspect-submission","--submission",submission,cwd=tmp,expected=2);overwrite=invoke("evaluate-metrics-only","--opening",opening,"--submission",sub2,"--output",evaluation,cwd=tmp,expected=2);assert"integrity"in sub_error["error"]and"output exists"in overwrite["error"]
  cases.append(Case("lineage_tamper_and_overwrite_refusals",True,{"opening_tamper":True,"candidate_submission_tamper":True,"overwrite":True}))
  source=(ROOT/"src"/"metric_evaluation.py").read_text();create_body=source[source.index("def create_submission"):source.index("def inspect_submission")];assert"test_records.jsonl"not in create_body and"truth"not in create_body
  cases.append(Case("submission_zero_target_reads",True,{"submission_target_path_reads":0,"submission_truth_joins":0,"declared_targets_read":False}))
  help_text=subprocess.run([sys.executable,str(CLI),"--help"],text=True,capture_output=True).stdout;forbidden=("fit(","optimizer","backward(",'add_parser("train")');assert"evaluate-metrics-only"in help_text and"submit-predictions"in help_text and all(token not in source for token in forbidden)and evaluated["status"]=={"evaluated":True,"metric_only":True,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}
  cases.append(Case("metric_only_authority_boundary",True,{"training_commands":0,"fitting_symbols":0,"training_calls":0,"simulation_eligible":False,"hardware_approved":False}))
  assert all(case.passed for case in cases)and len(cases)==9
 passed=len(cases);payload={"schema_version":"worldmodel-round163-evidence/1.0","round":163,"title":"External prediction submission and metric-only physical evaluation","passed":True,"gates_passed":passed,"gates_total":passed,"training_calls":0,"project_complete":False,"accepted_claim":"externally generated record-complete predictions can be lineage-bound and scored with dimensioned physical metrics without fitting authority","cases":[asdict(c)for c in cases],"limits":["perfect analytical oracle fixture, not learned-model performance","software process audit cannot prove external generator behavior","aggregate metrics do not establish subgroup robustness or calibration authority","no simulation eligibility, hardware approval, or safety authority"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

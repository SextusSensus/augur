"""Round 164 candidate-blind stratified physical evaluation Gauntlet."""
from __future__ import annotations
import hashlib,json,math,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from jsonschema import Draft202012Validator
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round162_sealed_test_fixture import materialize

ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"evaluation.py";PROTOCOL=ROOT/"configs"/"round164_stratified_evaluation.json";EVIDENCE=ROOT/"data"/"round-164-candidate-blind-stratified-evaluation.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def load(p):return json.loads(Path(p).read_text())
def invoke(*args,cwd,expected=0):
 r=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=60);assert r.returncode==expected,r.stdout+r.stderr;return json.loads(r.stdout if expected==0 else r.stderr)
def pred(rows):
 out=[]
 for r in rows:
  bad=r["mechanism_fingerprint"]["linear_damping"]==.28
  out.append({"record_id":r["record_id"],"post_robot_position_m":r["post_robot_position_m"],"post_object_position_m":[x+(.1 if bad else 0)for x in r["post_object_position_m"]],"post_object_velocity_m_s":r["post_object_velocity_m_s"],"contact_probability":1.0 if r["contact_occurred"]else 0.0,"normal_impulse_n_s":r["normal_impulse_n_s"]})
 return out
def submit(opening,candidate,predictions,out,tmp):return invoke("submit-predictions","--opening",opening,"--candidate",candidate,"--predictions",predictions,"--output",out,cwd=tmp)
def evaluate(opening,submission,out,tmp,protocol=PROTOCOL,expected=0):return invoke("evaluate-stratified-blind","--opening",opening,"--submission",submission,"--protocol",protocol,"--output",out,cwd=tmp,expected=expected)
def main():
 cases=[]
 with tempfile.TemporaryDirectory(prefix="worldmodel-round164-")as raw:
  tmp=Path(raw);inputs=materialize(tmp/"source");reservation=tmp/"reservation";invoke("reserve","--learning-manifest",inputs["record_derived_dataset_manifest"],"--combined-manifest",inputs["combined_evaluation_manifest"],"--combined-policy",inputs["combined_evaluation_policy"],"--output",reservation,cwd=tmp);opening=tmp/"opening";invoke("open-evaluation-only","--reservation",reservation,"--test-artifact",inputs["future_test_artifact"],"--output",opening,cwd=tmp);rows=[json.loads(x)for x in(opening/"test_records.jsonl").read_text().splitlines()]
  protocol=load(PROTOCOL);assert protocol=={"candidate_blind":True,"contact_threshold":.5,"dimensions":["mechanism","contact_regime","rollout_depth"],"minimum_support":15,"schema_version":"worldmodel-stratification-protocol/1.0"}
  cases.append(Case("frozen_predeclared_protocol",True,{"dimensions":protocol["dimensions"],"minimum_support":15,"cross_products":False,"candidate_blind":True}))
  candidate=tmp/"candidate.json";candidate.write_bytes(canonical({"candidate_id":"localized-mechanism-failure-v0","checkpoint_sha256":hashlib.sha256(b"localized candidate").hexdigest()}));predictions=tmp/"predictions.json";predictions.write_bytes(canonical(pred(rows)));submission=tmp/"submission";created=submit(opening,candidate,predictions,submission,tmp);result_dir=tmp/"stratified";created_report=evaluate(opening,submission,result_dir,tmp);inspected=invoke("inspect-stratified-blind","--evaluation",result_dir,cwd=tmp);report=inspected["report"];strata=report["strata"]
  assert report["records"]==126 and sorted(x["support"]for x in strata["mechanism"].values())==[63,63]and sorted(x["support"]for x in strata["contact_regime"].values())==[36,90]and [x["support"]for x in strata["rollout_depth"].values()]==[14]*9
  cases.append(Case("exact_stratified_population_accounting",True,{"records":126,"mechanism_support":[63,63],"contact_support":[36,90],"depth_support":[14]*9}))
  assert all(x["sufficient_support"]and x["metrics"]is not None for d in("mechanism","contact_regime")for x in strata[d].values())and all(not x["sufficient_support"]and x["metrics"]is None for x in strata["rollout_depth"].values())
  cases.append(Case("minimum_support_enforcement",True,{"reportable_mechanism_groups":2,"reportable_contact_groups":2,"suppressed_depth_groups":9,"suppression_threshold":15}))
  for d in("mechanism","contact_regime"):
   for group in strata[d].values():
    m=group["metrics"];assert m["object_position_m"]["unit"]=="m"and m["object_velocity_m_s"]["unit"]=="m/s"and m["normal_impulse_n_s"]["unit"]=="N*s"and all(math.isfinite(v[q])for k,v in m.items()if k!="contact"for q in("rmse","mae"))
  cases.append(Case("finite_dimensioned_group_metrics",True,{"metric_groups":4,"position_unit":"m","velocity_unit":"m/s","impulse_unit":"N*s"}))
  mechanism_errors=sorted(x["metrics"]["object_position_m"]["rmse"]for x in strata["mechanism"].values());aggregate=report["aggregate"]["object_position_m"]["rmse"];assert abs(mechanism_errors[0])<1e-15 and abs(mechanism_errors[1]-.1)<1e-12 and 0<aggregate<mechanism_errors[1]and abs(aggregate-math.sqrt(.005))<1e-12
  cases.append(Case("localized_failure_exposed_beyond_aggregate",True,{"aggregate_object_position_rmse_m":aggregate,"mechanism_rmse_m":mechanism_errors,"bad_to_aggregate_ratio":mechanism_errors[1]/aggregate}))
  text=(result_dir/"candidate_blind_report.json").read_text();private=load(result_dir/"private_lineage.json");assert created["candidate_id"]not in text and created["submission_id"]not in text and load(candidate)["checkpoint_sha256"]not in text and private["candidate"]["candidate_id"]==created["candidate_id"]and private["submission_id"]==created["submission_id"]and private["report_id"]==report["report_id"]and inspected["private_lineage_verified"]
  cases.append(Case("candidate_identity_private_report_blind",True,{"private_lineage_bound":True,"report_candidate_fields":0,"report_submission_fields":0,"report_checkpoint_fields":0}))
  candidate2=tmp/"candidate2.json";candidate2.write_bytes(canonical({"candidate_id":"second-private-identity","checkpoint_sha256":hashlib.sha256(b"second candidate").hexdigest()}));submission2=tmp/"submission2";submit(opening,candidate2,predictions,submission2,tmp);result2=tmp/"stratified2";evaluate(opening,submission2,result2,tmp);assert(result_dir/"candidate_blind_report.json").read_bytes()==(result2/"candidate_blind_report.json").read_bytes()and(result_dir/"private_lineage.json").read_bytes()!=(result2/"private_lineage.json").read_bytes()
  cases.append(Case("candidate_independent_report_reproduction",True,{"blind_reports_byte_identical":True,"private_lineages_distinct":True,"stable_report_id":True}))
  bad_protocol=tmp/"bad-protocol.json";bad={**protocol,"minimum_support":14};bad_protocol.write_bytes(canonical(bad));protocol_error=evaluate(opening,submission,tmp/"bad-result",tmp,bad_protocol,2);overwrite=evaluate(opening,submission,result_dir,tmp,PROTOCOL,2);(result_dir/"candidate_blind_report.json").write_bytes((result_dir/"candidate_blind_report.json").read_bytes()+b" ");tamper=invoke("inspect-stratified-blind","--evaluation",result_dir,cwd=tmp,expected=2);assert"frozen contract"in protocol_error["error"]and"output exists"in overwrite["error"]and"integrity"in tamper["error"]
  cases.append(Case("protocol_overwrite_artifact_refusals",True,{"protocol_mutation":True,"overwrite":True,"report_tamper":True}))
  source=(ROOT/"src"/"metric_evaluation.py").read_text();help_text=subprocess.run([sys.executable,str(CLI),"--help"],text=True,capture_output=True).stdout;assert"evaluate-stratified-blind"in help_text and all(token not in source for token in("fit(","optimizer","backward(",'add_parser("train")'))and report["status"]=={"candidate_blind":True,"metric_only":True,"training_access_allowed":False,"training_started":False,"simulation_eligible":False,"hardware_approved":False}
  cases.append(Case("metric_only_authority_boundary",True,{"training_commands":0,"fitting_symbols":0,"training_calls":0,"simulation_eligible":False,"hardware_approved":False}))
  for schema_name,artifact in(("candidate_blind_stratified_evaluation.schema.json",result2/"candidate_blind_report.json"),("private_evaluation_lineage.schema.json",result2/"private_lineage.json")):
   schema=load(ROOT/"schemas"/schema_name);Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(load(artifact))
  assert len(cases)==9 and all(c.passed for c in cases);payload={"schema_version":"worldmodel-round164-evidence/1.0","round":164,"title":"Candidate-blind stratified physical evaluation","passed":True,"gates_passed":9,"gates_total":9,"training_calls":0,"project_complete":False,"accepted_claim":"predeclared mechanism/contact/depth strata expose localized physical failure while candidate identity remains outside the shareable report","cases":[asdict(c)for c in cases],"limits":["depth cells are suppressed because 14 records do not meet minimum support 15","minimum support is an infrastructure rule, not a statistical power guarantee","realized contact stratification uses test labels and is evaluation-only","analytical two-mechanism fixture, not learned-model or robot performance"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

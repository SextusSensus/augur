"""Round 167 bounded causal-cluster concentration Gauntlet."""
from __future__ import annotations
import hashlib,json,math,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from jsonschema import Draft202012Validator
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round165_expanded_future_test_fixture import materialize
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.bounded_concentration import audit,interval
CONFIG=ROOT/"configs"/"round167_bounded_concentration.json";CLI=ROOT/"evaluation.py";AUDIT_CLI=ROOT/"bounded_coverage_audit.py";EVIDENCE=ROOT/"data"/"round-167-bounded-finite-sample-concentration.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def load(p):return json.loads(Path(p).read_text())
def invoke(*args,cwd,expected=0):
 r=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=120);assert r.returncode==expected,r.stdout+r.stderr;return json.loads(r.stdout if expected==0 else r.stderr)
def preds(rows,exceed=False):
 out=[]
 for j,r in enumerate(rows):
  bias=.21 if exceed and j==0 else(int(hashlib.sha256(r["causal_group_id"].encode()).hexdigest()[:8],16)%7)*.01
  out.append({"record_id":r["record_id"],"post_robot_position_m":r["post_robot_position_m"],"post_object_position_m":[x+bias for x in r["post_object_position_m"]],"post_object_velocity_m_s":r["post_object_velocity_m_s"],"contact_probability":.9 if r["contact_occurred"]else.1,"normal_impulse_n_s":r["normal_impulse_n_s"]})
 return out
def main():
 cases=[];protocol=load(CONFIG);assert protocol["error_bound_m"]==.2 and protocol["minimum_clusters"]==18 and protocol["minimum_acceptable_coverage"]==.9 and protocol["maximum_mean_width_m"]==.14
 cases.append(Case("frozen_physical_bound_and_estimand",True,{"estimand":protocol["estimand"],"error_bound_m":.2,"clusters":18,"confidence":.9,"maximum_mean_width_m":.14}))
 zero=interval([0.]*18,protocol);expected_radius=.04*math.sqrt(math.log(20)/36);assert abs(zero["mean_loss_radius_m2"]-expected_radius)<1e-15 and zero["lower_m"]==0 and abs(zero["upper_m"]-math.sqrt(expected_radius))<1e-15
 cases.append(Case("exact_hoeffding_square_root_construction",True,{"mean_loss_radius_m2":expected_radius,"zero_loss_lower_m":0.,"zero_loss_upper_m":zero["upper_m"]}))
 coverage=audit(protocol);assert coverage["audit_passed"];rates={k:v["empirical_coverage"]for k,v in coverage["results"].items()};assert rates=={"bounded_uniform":.999,"bounded_skewed":1.,"bounded_heteroscedastic":1.}
 cases.append(Case("bounded_cross_regime_coverage",True,rates))
 widths={k:v["mean_width_m"]for k,v in coverage["results"].items()};assert all(v<=.14 for v in widths.values())
 cases.append(Case("predeclared_nonvacuity_width_gate",True,widths))
 with tempfile.TemporaryDirectory(prefix="worldmodel-round167-")as raw:
  tmp=Path(raw);inputs=materialize(tmp/"source");reservation=tmp/"reservation";invoke("reserve","--learning-manifest",inputs["record_derived_dataset_manifest"],"--combined-manifest",inputs["combined_evaluation_manifest"],"--combined-policy",inputs["combined_evaluation_policy"],"--output",reservation,cwd=tmp);opening=tmp/"opening";invoke("open-evaluation-only","--reservation",reservation,"--test-artifact",inputs["future_test_artifact"],"--output",opening,cwd=tmp);rows=[json.loads(x)for x in(opening/"test_records.jsonl").read_text().splitlines()];candidate=tmp/"candidate.json";candidate.write_bytes(canonical({"candidate_id":"bounded-reference-v0","checkpoint_sha256":hashlib.sha256(b"bounded candidate").hexdigest()}));predfile=tmp/"predictions.json";predfile.write_bytes(canonical(preds(rows)));submission=tmp/"submission";submitted=invoke("submit-predictions","--opening",opening,"--candidate",candidate,"--predictions",predfile,"--output",submission,cwd=tmp);output=tmp/"bounded";evaluated=invoke("evaluate-bounded-concentration-blind","--opening",opening,"--submission",submission,"--protocol",CONFIG,"--output",output,cwd=tmp);inspected=invoke("inspect-stratified-blind","--evaluation",output,cwd=tmp);report=inspected["report"];estimate=report["estimate"];assert estimate["clusters"]==18 and estimate["lower_m"]<=estimate["rmse_m"]<=estimate["upper_m"]and report["physical_error_bound_m"]==.2
  cases.append(Case("sealed_candidate_bounded_interval",True,{"report_id":report["report_id"],"clusters":18,"rmse_m":estimate["rmse_m"],"lower_m":estimate["lower_m"],"upper_m":estimate["upper_m"],"width_m":estimate["width_m"]}))
  text=(output/"candidate_blind_report.json").read_text();private=load(output/"private_lineage.json");assert submitted["candidate_id"]not in text and submitted["submission_id"]not in text and private["submission_id"]==submitted["submission_id"]and private["report_id"]==report["report_id"]
  cases.append(Case("candidate_blind_private_lineage",True,{"report_private_fields":0,"private_lineage_bound":True,"artifacts_verified":2}))
  badpred=tmp/"badpred.json";badpred.write_bytes(canonical(preds(rows,True)));badsub=tmp/"badsub";invoke("submit-predictions","--opening",opening,"--candidate",candidate,"--predictions",badpred,"--output",badsub,cwd=tmp);abstain=invoke("evaluate-bounded-concentration-blind","--opening",opening,"--submission",badsub,"--protocol",CONFIG,"--output",tmp/"abstained",cwd=tmp,expected=2);badconfig=tmp/"badconfig.json";mut={**protocol,"error_bound_m":.21};badconfig.write_bytes(canonical(mut));mutation=invoke("evaluate-bounded-concentration-blind","--opening",opening,"--submission",submission,"--protocol",badconfig,"--output",tmp/"mutated",cwd=tmp,expected=2);overwrite=invoke("evaluate-bounded-concentration-blind","--opening",opening,"--submission",submission,"--protocol",CONFIG,"--output",output,cwd=tmp,expected=2);assert"abstains"in abstain["error"]and not(tmp/"abstained").exists()and"frozen contract"in mutation["error"]and"output exists"in overwrite["error"]
  cases.append(Case("out_of_bound_abstention_and_protocol_refusal",True,{"error_0_21_m_rejected":True,"output_created":False,"bound_mutation_rejected":True,"overwrite_rejected":True}))
  output2=tmp/"bounded2";invoke("evaluate-bounded-concentration-blind","--opening",opening,"--submission",submission,"--protocol",CONFIG,"--output",output2,cwd=tmp);assert(output/"candidate_blind_report.json").read_bytes()==(output2/"candidate_blind_report.json").read_bytes();audit1=tmp/"audit1";audit2=tmp/"audit2";r1=subprocess.run([sys.executable,str(AUDIT_CLI),"--protocol",str(CONFIG),"--output",str(audit1)],capture_output=True,text=True,timeout=30);r2=subprocess.run([sys.executable,str(AUDIT_CLI),"--protocol",str(CONFIG),"--output",str(audit2)],capture_output=True,text=True,timeout=30);assert r1.returncode==r2.returncode==0 and(audit1/"coverage_report.json").read_bytes()==(audit2/"coverage_report.json").read_bytes()
  cases.append(Case("evaluation_and_audit_reproduction",True,{"evaluation_byte_identical":True,"coverage_audit_byte_identical":True,"stable_report_id":evaluated["report_id"]}))
  schema=load(ROOT/"schemas"/"candidate_blind_bounded_concentration.schema.json");Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(report)
 status=report["status"];source=(ROOT/"src"/"bounded_concentration.py").read_text()+(ROOT/"bounded_coverage_audit.py").read_text();assert status["finite_sample_bound_valid_under_declared_assumptions"]and status["synthetic_coverage_audit_passed"]and not status["physical_cluster_independence_verified"]and not status["deployment_coverage_authority"]and all(token not in source for token in("fit(","optimizer","backward(",'add_parser("train")'))
 cases.append(Case("assumption_limited_authority_boundary",True,{"training_calls":0,"finite_sample_math_valid":True,"synthetic_audit_passed":True,"physical_independence_verified":False,"deployment_coverage_authority":False,"hardware_approved":False}))
 assert len(cases)==9 and all(c.passed for c in cases);payload={"schema_version":"worldmodel-round167-evidence/1.0","round":167,"title":"Physically bounded finite-sample cluster concentration","passed":True,"gates_passed":9,"gates_total":9,"training_calls":0,"project_complete":False,"accepted_claim":"bounded Hoeffding cluster-loss intervals pass known-population coverage and width gates while abstaining outside the physical bound","cases":[asdict(c)for c in cases],"coverage_results":coverage["results"],"limits":["coverage requires bounded independent causal clusters","physical cluster independence is declared but not externally verified","intervals are conservative and audit covers three bounded synthetic laws","object-position RMSE only; no deployment, hardware, or safety authority"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

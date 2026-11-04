"""Round 165 expanded future-test and causal-cluster bootstrap Gauntlet."""
from __future__ import annotations
import hashlib,json,math,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from jsonschema import Draft202012Validator
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round165_expanded_future_test_fixture import materialize
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.metric_evaluation import _cluster_intervals

ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"evaluation.py";PROTOCOL=ROOT/"configs"/"round165_cluster_bootstrap_evaluation.json";EVIDENCE=ROOT/"data"/"round-165-expanded-cluster-aware-evaluation.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def load(p):return json.loads(Path(p).read_text())
def invoke(*args,cwd,expected=0):
 r=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=120);assert r.returncode==expected,r.stdout+r.stderr;return json.loads(r.stdout if expected==0 else r.stderr)
def predictions(rows):
 out=[]
 for r in rows:
  bias=(int(hashlib.sha256(r["causal_group_id"].encode()).hexdigest()[:8],16)%7)*.01
  out.append({"record_id":r["record_id"],"post_robot_position_m":r["post_robot_position_m"],"post_object_position_m":[x+bias for x in r["post_object_position_m"]],"post_object_velocity_m_s":r["post_object_velocity_m_s"],"contact_probability":.9 if r["contact_occurred"]else.1,"normal_impulse_n_s":r["normal_impulse_n_s"]})
 return out
def main():
 cases=[]
 with tempfile.TemporaryDirectory(prefix="worldmodel-round165-")as raw:
  tmp=Path(raw);inputs=materialize(tmp/"source");combined=load(inputs["combined_evaluation_manifest"]);assert combined["roles"]=={"fit_observational":126,"fit_on_policy":126,"calibration":126,"test":162}and combined["coverage"]["programs"]==60
  test_rows=[json.loads(x)for x in inputs["future_test_artifact"].read_text().splitlines()];groups={r["causal_group_id"]for r in test_rows};initials={(r["causal_group_id"],tuple(r["pre_object_position_m"]))for r in test_rows if r["branch_depth"]==1};assert len(test_rows)==162 and len(groups)==len(initials)==18 and all(sum(r["branch_depth"]==d for r in test_rows)==18 for d in range(1,10))
  cases.append(Case("expanded_distinct_causal_program_population",True,{"test_records":162,"test_programs":18,"causal_groups":18,"distinct_initial_states":18,"records_per_depth":18}))
  reservation=tmp/"reservation";reserved=invoke("reserve","--learning-manifest",inputs["record_derived_dataset_manifest"],"--combined-manifest",inputs["combined_evaluation_manifest"],"--combined-policy",inputs["combined_evaluation_policy"],"--output",reservation,cwd=tmp);inspection=invoke("inspect","--reservation",reservation,cwd=tmp);assert reserved["reservation_id"]==inspection["reservation_id"]=="e249a7e8bbc896c1"and inspection["split_audit"]["programs"]==60 and inspection["split_audit"]["pairs_evaluated"]==672
  cases.append(Case("expanded_test_split_and_resolution_audit",True,{"reservation_id":reserved["reservation_id"],"combined_programs":60,"cross_role_pairs":672,"near_pairs":0}))
  opening=tmp/"opening";invoke("open-evaluation-only","--reservation",reservation,"--test-artifact",inputs["future_test_artifact"],"--output",opening,cwd=tmp);candidate=tmp/"candidate.json";candidate.write_bytes(canonical({"candidate_id":"cluster-varying-reference-v0","checkpoint_sha256":hashlib.sha256(b"cluster varying candidate").hexdigest()}));predfile=tmp/"predictions.json";predfile.write_bytes(canonical(predictions(test_rows)));submission=tmp/"submission";submitted=invoke("submit-predictions","--opening",opening,"--candidate",candidate,"--predictions",predfile,"--output",submission,cwd=tmp);output=tmp/"bootstrap";created=invoke("evaluate-cluster-bootstrap-blind","--opening",opening,"--submission",submission,"--protocol",PROTOCOL,"--output",output,cwd=tmp);inspected=invoke("inspect-stratified-blind","--evaluation",output,cwd=tmp);report=inspected["report"]
  assert report["bootstrap"]=={"resampling_unit":"causal_group_id","replicates":512,"confidence_level":.9,"seed":"round165-cluster-bootstrap-v1","minimum_rows":15,"minimum_clusters":8}and report["aggregate"]["rows"]==162 and report["aggregate"]["clusters"]==18
  cases.append(Case("frozen_whole_cluster_bootstrap_protocol",True,{**report["bootstrap"],"aggregate_clusters":18}))
  depth=report["strata"]["rollout_depth"];assert len(depth)==9 and all(v["rows"]==v["clusters"]==18 and v["sufficient_support"]and v["estimates"]is not None for v in depth.values())
  cases.append(Case("expanded_depth_support_authorized",True,{"depth_groups":9,"rows_per_depth":18,"clusters_per_depth":18,"previously_suppressed":9,"now_reportable":9}))
  summaries=[report["aggregate"],*report["strata"]["mechanism"].values(),*report["strata"]["contact_regime"].values(),*depth.values()];assert all(s["sufficient_support"]for s in summaries)
  for summary in summaries:
   for estimate in summary["estimates"].values():assert all(math.isfinite(estimate[k])for k in("point","lower","upper"))and estimate["lower"]<=estimate["upper"]
  cases.append(Case("finite_cluster_interval_reporting",True,{"published_summaries":len(summaries),"metrics_per_summary":4,"confidence_level":.9,"all_finite_ordered":True}))
  predmap={r["record_id"]:r for r in predictions(test_rows)};pairs=[(r,predmap[r["record_id"]])for r in test_rows];protocol=load(PROTOCOL);once=_cluster_intervals(pairs,protocol);duplicated=_cluster_intervals([pair for pair in pairs for _ in range(2)],protocol);assert once["clusters"]==duplicated["clusters"]==18 and once["estimates"]==duplicated["estimates"]
  cases.append(Case("within_cluster_duplication_invariance",True,{"original_rows":162,"duplicated_rows":324,"clusters":18,"point_and_intervals_identical":True}))
  private=load(output/"private_lineage.json");text=(output/"candidate_blind_report.json").read_text();assert submitted["candidate_id"]not in text and submitted["submission_id"]not in text and private["submission_id"]==submitted["submission_id"]and private["report_id"]==report["report_id"]
  output2=tmp/"bootstrap2";invoke("evaluate-cluster-bootstrap-blind","--opening",opening,"--submission",submission,"--protocol",PROTOCOL,"--output",output2,cwd=tmp);assert(output/"candidate_blind_report.json").read_bytes()==(output2/"candidate_blind_report.json").read_bytes()
  cases.append(Case("candidate_blind_deterministic_reproduction",True,{"report_private_fields":0,"private_lineage_bound":True,"reports_byte_identical":True,"stable_report_id":created["report_id"]}))
  bad_protocol=tmp/"bad-protocol.json";bad={**protocol,"bootstrap_replicates":511};bad_protocol.write_bytes(canonical(bad));mutation=invoke("evaluate-cluster-bootstrap-blind","--opening",opening,"--submission",submission,"--protocol",bad_protocol,"--output",tmp/"bad",cwd=tmp,expected=2);overwrite=invoke("evaluate-cluster-bootstrap-blind","--opening",opening,"--submission",submission,"--protocol",PROTOCOL,"--output",output2,cwd=tmp,expected=2);(output2/"private_lineage.json").write_bytes((output2/"private_lineage.json").read_bytes()+b" ");tamper=invoke("inspect-stratified-blind","--evaluation",output2,cwd=tmp,expected=2);assert"frozen contract"in mutation["error"]and"output exists"in overwrite["error"]and"integrity"in tamper["error"]
  cases.append(Case("protocol_overwrite_lineage_refusals",True,{"replicate_mutation":True,"overwrite":True,"private_lineage_tamper":True}))
  source=(ROOT/"src"/"metric_evaluation.py").read_text();help_text=subprocess.run([sys.executable,str(CLI),"--help"],text=True,capture_output=True).stdout;assert"evaluate-cluster-bootstrap-blind"in help_text and all(token not in source for token in("fit(","optimizer","backward(",'add_parser("train")'))and report["status"]["metric_only"]and not report["status"]["simulation_eligible"]and not report["status"]["hardware_approved"]
  assert report["status"]["coverage_calibrated"]is False
  cases.append(Case("uncertainty_only_authority_boundary",True,{"training_commands":0,"fitting_symbols":0,"training_calls":0,"candidate_selection":False,"coverage_calibrated":False,"simulation_eligible":False,"hardware_approved":False}))
  for schema_name,artifact in(("candidate_blind_cluster_bootstrap_evaluation.schema.json",output/"candidate_blind_report.json"),("private_evaluation_lineage.schema.json",output/"private_lineage.json")):
   schema=load(ROOT/"schemas"/schema_name);Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(load(artifact))
  assert len(cases)==9 and all(c.passed for c in cases);payload={"schema_version":"worldmodel-round165-evidence/1.0","round":165,"title":"Expanded future test and causal-cluster-aware uncertainty","passed":True,"gates_passed":9,"gates_total":9,"training_calls":0,"project_complete":False,"accepted_claim":"expanded analytical causal programs make every depth reportable and support deterministic whole-program bootstrap intervals without fitting or identity disclosure","cases":[asdict(c)for c in cases],"limits":["analytical causal groups, not independently collected physical trials","percentile bootstrap intervals are descriptive and do not prove nominal frequentist coverage","18 clusters and two mechanisms remain a small reference population","no learned-model, simulation, hardware, or safety authority"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

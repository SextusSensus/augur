"""Round 152: audit bounded-memory record-derived coverage and incompatibility."""
from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile,traceback
from dataclasses import asdict,dataclass
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];CONFIG=ROOT/"configs"/"round152_streaming_coverage_manifest.json";EVIDENCE=ROOT/"data"/"round-152-streaming-coverage-manifest.json";MANIFEST=ROOT/"data"/"round-152-record-derived-dataset-manifest.json"
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.recursive_onboarding import validate_embodiment,validate_dataset
from src.streaming_coverage import dataset_manifest,derive_coverage,sha,stream_top_level_array
@dataclass(frozen=True)
class Case:name:str;passed:bool;evidence:dict;error:str|None=None
def load(p):return json.loads(p.read_text())
def paths(c):return{k:(CONFIG.parent/c[k]["path"]).resolve() for k in("round144_population","round145_manifest","round149_population")}
def core():
 c=load(CONFIG);p=paths(c);h={k:sha(v)for k,v in p.items()};assert all(h[k]==c[k]["sha256"]for k in h);cov=derive_coverage(p["round144_population"],p["round145_manifest"],p["round149_population"],c["maximum_parser_buffer_bytes"]);return c,p,h,cov,dataset_manifest(c["dataset_identity"],cov,h)
def exact_derivation():
 c,p,h,cov,m=core();assert m==load(MANIFEST);assert hashlib.sha256(MANIFEST.read_bytes()).hexdigest()=="313b906f2ed8833da20a7844ea390423301f3555ef6eadc8956f4a7f619e4327";assert cov["roles"]=={"fit_observational":97200,"fit_on_policy":87480,"calibration":75600,"test":0};assert cov["rows_streamed"]=={"round144_programs":17280,"round149_interventions":87480};return{"manifest_sha256":sha(MANIFEST),"roles":cov["roles"],"rows_streamed":cov["rows_streamed"],"coverage":cov["coverage"]}
def bounded_streaming():
 _,_,_,cov,_=core();p=cov["parser"];assert p["maximum_buffer_bytes"]<=p["configured_limit_bytes"]and p["maximum_buffer_bytes"]<p["full_population_bytes"]/1000;return{**p,"buffer_to_population_ratio":p["maximum_buffer_bytes"]/p["full_population_bytes"]}
def independent_reproduction():
 with tempfile.TemporaryDirectory(prefix="r152-",dir=ROOT)as d:
  out=Path(d)/"manifest.json";r=subprocess.run([sys.executable,str(ROOT/"derive_coverage_manifest.py"),"--output",str(out)],cwd=ROOT,text=True,capture_output=True,timeout=120,check=True);assert out.read_bytes()==MANIFEST.read_bytes();reported=json.loads(r.stdout);assert reported["sha256"]==sha(MANIFEST)
 return{"independent_process":True,"byte_identical":True,"sha256":sha(MANIFEST)}
def declared_manifest_discrepancy():
 declared=load(ROOT/"examples"/"round151_recursive_onboarding"/"dataset_manifest.json");derived=load(MANIFEST);dc,rc=declared["coverage"],derived["coverage"];assert rc["maximum_object_speed_m_s"]>dc["maximum_object_speed_m_s"]and rc["maximum_abs_position_m"]>dc["maximum_abs_position_m"]and rc["distinct_actions"]>dc["distinct_actions"]
 return{"declared":{"maximum_object_speed_m_s":dc["maximum_object_speed_m_s"],"maximum_abs_position_m":dc["maximum_abs_position_m"],"distinct_actions":dc["distinct_actions"]},"derived":{"maximum_object_speed_m_s":rc["maximum_object_speed_m_s"],"maximum_abs_position_m":rc["maximum_abs_position_m"],"distinct_actions":rc["distinct_actions"]},"declared_manifest_understated_envelope":True}
def compatibility_refusal():
 derived=validate_dataset(load(MANIFEST));emb=load(ROOT/"examples"/"round151_recursive_onboarding"/"embodiment_manifest.json")
 try:validate_embodiment(emb,derived)
 except ContractValidationError as e:message=str(e)
 else:raise AssertionError("record-derived out-of-envelope dataset was accepted")
 assert "limits"in message;return{"reference_embodiment_rejected":True,"reason":message,"embodiment_speed_limit_m_s":emb["limits"]["maximum_object_speed_m_s"],"derived_maximum_speed_m_s":derived["coverage"]["maximum_object_speed_m_s"]}
def parser_refusals():
 samples=['{"rows":[{"x":1}', '{"other":[]}', '{"rows":[1]}'];rejected=0
 with tempfile.TemporaryDirectory(prefix="r152-parser-",dir=ROOT)as d:
  for i,s in enumerate(samples):
   p=Path(d)/f"{i}.json";p.write_text(s)
   try:list(stream_top_level_array(p,chunk_bytes=3))
   except ContractValidationError:rejected+=1
 assert rejected==3;return{"truncated_missing_nonobject_streams_rejected":rejected}
def execution_boundary():
 source=(ROOT/"src"/"streaming_coverage.py").read_text();cli=(ROOT/"derive_coverage_manifest.py").read_text();forbidden=("select_model(","fit(","train_project(","run_training_project(");assert not any(x in source+cli for x in forbidden);return{"training_calls":0,"fitter_symbols_present":False}
CASES=(("exact_derivation",exact_derivation),("bounded_streaming",bounded_streaming),("independent_reproduction",independent_reproduction),("declared_manifest_discrepancy",declared_manifest_discrepancy),("compatibility_refusal",compatibility_refusal),("parser_refusals",parser_refusals),("execution_boundary",execution_boundary))
def main():
 rs=[]
 for n,f in CASES:
  try:rs.append(Case(n,True,f()))
  except Exception as e:rs.append(Case(n,False,{},f"{type(e).__name__}: {e}\n{traceback.format_exc()}"))
 passed=sum(x.passed for x in rs);payload={"schema_version":"worldmodel-round152-evidence/1.0","round":152,"title":"Streaming record-derived coverage manifest","passed":passed==len(rs),"gates_passed":passed,"gates_total":len(rs),"training_calls":0,"project_complete":False,"accepted_claim":"bounded-memory reproducible record-derived coverage with correct compatibility refusal"if passed==len(rs)else"no record-derived coverage authority","cases":[asdict(x)for x in rs],"limits":["PyBullet planar source artifacts","no external-company records","reference embodiment incompatible with combined observed speed envelope","no training, model repair, simulation eligibility, or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1
if __name__=="__main__":raise SystemExit(main())

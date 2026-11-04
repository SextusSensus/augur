"""Round 154: integrated no-training readiness lifecycle Gauntlet."""
from __future__ import annotations
import hashlib,json,sys,tempfile,traceback
from dataclasses import asdict,dataclass
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];CONFIG=ROOT/"configs"/"round154_integrated_training_readiness.json";PACKAGE=ROOT/"packages"/"round-154-integrated-readiness-v0_1";EVIDENCE=ROOT/"data"/"round-154-integrated-training-readiness.json"
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.integrated_readiness import ARTIFACTS,inspect_readiness,resolve_readiness,validate_project,validate_readiness
from src.streaming_coverage import sha
@dataclass(frozen=True)
class Case:name:str;passed:bool;evidence:dict;error:str|None=None
def load(p):return json.loads(p.read_text())
def reject(f):
 try:f()
 except ContractValidationError:return True
 return False
def clean_lifecycle():
 report,_=validate_readiness(CONFIG);inspected=inspect_readiness(PACKAGE);assert report["readiness_id"]==inspected["readiness_id"]=="7469c401e22dd29e";s=inspected["status"];assert s=={"validated":True,"resolved":True,"training_recipe_ready":True,"training_launch_enabled":False,"trained":False,"evaluated":False,"runtime_authority_configured":True,"simulation_eligible":False,"hardware_approved":False};return{"readiness_id":report["readiness_id"],"status":s,"learning_support":inspected["learning_support"],"runtime_authority":inspected["runtime_authority"]}
def integrity():
 m=load(PACKAGE/"artifact_manifest.json")
 for n,h in m["files"].items():assert sha(PACKAGE/n)==h
 c=load(CONFIG)
 for k in ARTIFACTS:assert sha((CONFIG.parent/c[k]["path"]).resolve())==c[k]["sha256"]
 return{"package_files_verified":len(m["files"]),"input_artifacts_verified":len(ARTIFACTS)}
def relocated():
 base=load(CONFIG)
 for k in ARTIFACTS:base[k]["path"]=str((CONFIG.parent/base[k]["path"]).resolve())
 copies=[]
 with tempfile.TemporaryDirectory(prefix="r154-a-",dir=ROOT)as a,tempfile.TemporaryDirectory(prefix="r154-b-",dir=ROOT)as b:
  for d in(Path(a),Path(b)):
   p=json.loads(json.dumps(base));p["export"]["directory"]="package";f=d/"project.json";f.write_text(json.dumps(p));r=resolve_readiness(f);copies.append((r,{x.name:x.read_bytes()for x in(d/"package").iterdir()}))
  assert copies[0][0]["readiness_id"]==copies[1][0]["readiness_id"]=="7469c401e22dd29e"and copies[0][1]==copies[1][1]
 return{"fresh_resolutions":2,"byte_identical":True,"path_independent_identity":True}
def mutated(key,mutator):
 base=load(CONFIG)
 with tempfile.TemporaryDirectory(prefix=f"r154-{key}-",dir=ROOT)as d:
  d=Path(d)
  for k in ARTIFACTS:base[k]["path"]=str((CONFIG.parent/base[k]["path"]).resolve())
  doc=load(Path(base[key]["path"]));mutator(doc);a=d/f"{key}.json";a.write_text(json.dumps(doc));base[key]={"path":str(a),"sha256":sha(a)};base["export"]["directory"]="package";f=d/"project.json";f.write_text(json.dumps(base));return reject(lambda:validate_readiness(f))
def data_policy_refusals():
 tests=[("record_derived_dataset_manifest",lambda d:d["roles"].__setitem__("fit_on_policy",87479)),("envelope_policy_manifest",lambda d:d["counts"]["all"].__setitem__("extreme_outcome_training_only",6809)),("envelope_policy_manifest",lambda d:d["invariants"].__setitem__("values_clipped",1)),("envelope_policy_manifest",lambda d:d["lineage"].__setitem__("round152_manifest","0"*64))];assert all(mutated(k,f)for k,f in tests);return{"role_count_policy_count_clipping_lineage_mutations_rejected":len(tests)}
def authority_safety_refusals():
 tests=[lambda d:d["action_interface"].__setitem__("maximum_speed_m_s",1.0),lambda d:d["limits"].__setitem__("maximum_object_speed_m_s",1.0),lambda d:d["adapter"].__setitem__("contains_planning_logic",True),lambda d:d["hardware_status"].__setitem__("independent_safety_controller_required",False)];assert all(mutated("embodiment_manifest",f)for f in tests);return{"command_input_adapter_safety_mutations_rejected":len(tests)}
def project_refusals():
 b=load(CONFIG);vs=[]
 x=json.loads(json.dumps(b));x["action"]="train";vs.append(x)
 x=json.loads(json.dumps(b));x["unknown"]=1;vs.append(x)
 x=json.loads(json.dumps(b));x["export"]["overwrite"]=True;vs.append(x)
 x=json.loads(json.dumps(b));x["resolved_recipe_plan"]["sha256"]="0"*64;vs.append(x)
 assert all(reject(lambda v=v:validate_project(v))for v in vs[:3])
 with tempfile.TemporaryDirectory(prefix="r154-hash-",dir=ROOT)as d:
  p=Path(d)/"project.json";vs[3]["export"]["directory"]="package";p.write_text(json.dumps(vs[3]));assert reject(lambda:validate_readiness(p))
 return{"invalid_projects_rejected":4,"training_action_rejected":True}
def status_boundary():
 r=inspect_readiness(PACKAGE);s=r["status"];assert s["training_recipe_ready"]and not any(s[k]for k in("training_launch_enabled","trained","evaluated","simulation_eligible","hardware_approved"));assert r["learning_support"]["extreme_outcome_training_only_records"]==6810 and r["learning_support"]["values_clipped"]==r["learning_support"]["labels_rewritten"]==0 and r["runtime_authority"]["out_of_envelope_input"]=="abstain_and_safe_controller";return{"ready_is_not_trained_or_eligible":True,"extreme_outcomes_retained":6810,"runtime_abstention_bound":True}
def integrity_and_execution_refusals():
 assert reject(lambda:resolve_readiness(CONFIG));source=(ROOT/"src"/"integrated_readiness.py").read_text()+(ROOT/"readiness.py").read_text();assert not any(x in source for x in("select_model(","fit(","train_project(","run_training_project("))and's.add_parser("train")'not in source
 with tempfile.TemporaryDirectory(prefix="r154-tamper-",dir=ROOT)as d:
  d=Path(d)
  for p in PACKAGE.iterdir():(d/p.name).write_bytes(p.read_bytes())
  (d/"status.json").write_text('{}');assert reject(lambda:inspect_readiness(d))
 return{"existing_output_rejected":True,"training_command_absent":True,"fitter_symbols_present":False,"tampered_package_rejected":True,"training_calls":0}
CASES=(("clean_lifecycle",clean_lifecycle),("integrity",integrity),("relocated",relocated),("data_policy_refusals",data_policy_refusals),("authority_safety_refusals",authority_safety_refusals),("project_refusals",project_refusals),("status_boundary",status_boundary),("integrity_and_execution_refusals",integrity_and_execution_refusals))
def main():
 rs=[]
 for n,f in CASES:
  try:rs.append(Case(n,True,f()))
  except Exception as e:rs.append(Case(n,False,{},f"{type(e).__name__}: {e}\n{traceback.format_exc()}"))
 passed=sum(x.passed for x in rs);payload={"schema_version":"worldmodel-round154-evidence/1.0","round":154,"title":"Integrated training readiness lifecycle","passed":passed==len(rs),"gates_passed":passed,"gates_total":len(rs),"training_calls":0,"project_complete":False,"accepted_claim":"deterministic integrated recipe/data/policy/embodiment readiness without training"if passed==len(rs)else"no integrated readiness authority","cases":[asdict(x)for x in rs],"limits":["reference project artifacts, not independent-company onboarding","training launch intentionally disabled","no trained recursive repair","no simulation eligibility or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1
if __name__=="__main__":raise SystemExit(main())

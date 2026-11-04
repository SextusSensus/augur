"""Round 151: dataset/embodiment compatibility dry-run Gauntlet; no training."""
from __future__ import annotations
import hashlib, inspect, json, sys, tempfile, traceback
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; CONFIG=ROOT/"configs"/"round151_recursive_onboarding.json"; PACKAGE=ROOT/"packages"/"round-151-onboarding-dry-run-v0_1"; EVIDENCE=ROOT/"data"/"round-151-recursive-onboarding-dry-run.json"
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.recursive_onboarding import dry_run,validate_project

@dataclass(frozen=True)
class Case:name:str;passed:bool;evidence:dict;error:str|None=None
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def reject(f):
 try:f()
 except ContractValidationError:return True
 return False

def clean():
 r=load(PACKAGE/"onboarding_report.json");s=load(PACKAGE/"status.json")
 assert r["onboarding_id"]=="1b30a5431e234644" and all(r["compatibility"].values())
 assert s=={"onboarded":True,"dry_run_complete":True,"trained":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False}
 assert r["compute"]["estimate_status"]=="heuristic-not-benchmarked-on-user-hardware" and r["compute"]["records_total"]==260280
 return{"onboarding_id":r["onboarding_id"],"compatibility_gates":len(r["compatibility"]),"status":s,"compute":r["compute"]}

def integrity():
 m=load(PACKAGE/"artifact_manifest.json")
 for n,h in m["files"].items():assert sha(PACKAGE/n)==h
 c=load(CONFIG)
 for a in ("resolved_recipe_plan","dataset_manifest","embodiment_manifest"):
  p=(CONFIG.parent/c[a]["path"]).resolve();assert sha(p)==c[a]["sha256"]
 return{"package_files_verified":len(m["files"]),"input_files_verified":3}

def relocated():
 base=load(CONFIG)
 for a in ("resolved_recipe_plan","dataset_manifest","embodiment_manifest"):base[a]["path"]=str((CONFIG.parent/base[a]["path"]).resolve())
 copies=[]
 with tempfile.TemporaryDirectory(prefix="r151-a-",dir=ROOT) as a,tempfile.TemporaryDirectory(prefix="r151-b-",dir=ROOT) as b:
  for d in (Path(a),Path(b)):
   p=json.loads(json.dumps(base));p["export"]["directory"]="package";f=d/"project.json";f.write_text(json.dumps(p));res=dry_run(f);copies.append((res,{x.name:x.read_bytes() for x in (d/"package").iterdir()}))
  assert copies[0][0]["onboarding_id"]==copies[1][0]["onboarding_id"]=="1b30a5431e234644" and copies[0][1]==copies[1][1]
 return{"fresh_runs":2,"byte_identical":True,"onboarding_id":copies[0][0]["onboarding_id"]}

def mutated(kind,mutator):
 base=load(CONFIG)
 with tempfile.TemporaryDirectory(prefix=f"r151-{kind}-",dir=ROOT) as d:
  d=Path(d)
  for a in ("resolved_recipe_plan","dataset_manifest","embodiment_manifest"):base[a]["path"]=str((CONFIG.parent/base[a]["path"]).resolve())
  key="dataset_manifest" if kind=="dataset" else "embodiment_manifest";doc=load(Path(base[key]["path"]));mutator(doc);artifact=d/f"{kind}.json";artifact.write_text(json.dumps(doc));base[key]={"path":str(artifact),"sha256":sha(artifact)};base["export"]["directory"]="package";project=d/"project.json";project.write_text(json.dumps(base));return reject(lambda:dry_run(project))

def dataset_refusals():
 tests=[
  lambda d:d["contract"].__setitem__("length_unit","cm"),lambda d:d["contract"].__setitem__("frame","robot"),lambda d:d["contract"].__setitem__("control_dt_s",0.1),
  lambda d:d.__setitem__("required_fields",d["required_fields"][:-1]),lambda d:d["coverage"].__setitem__("distinct_actions",1),lambda d:d["coverage"].__setitem__("branch_depths",[1]),lambda d:d["coverage"].__setitem__("contact_records",0),lambda d:d["dataset"].__setitem__("license","")]
 assert all(mutated("dataset",t) for t in tests);return{"semantic_dataset_mutations_rejected":len(tests)}

def embodiment_refusals():
 tests=[lambda d:d["action_interface"].__setitem__("control_mode","joint_torque"),lambda d:d["action_interface"].__setitem__("frame","base"),lambda d:d["action_interface"].__setitem__("control_hz",10.0),lambda d:d["limits"].__setitem__("workspace_half_extent_m",1.0),lambda d:d["limits"].__setitem__("maximum_object_speed_m_s",0.5),lambda d:d["adapter"].__setitem__("contains_planning_logic",True),lambda d:d["adapter"].__setitem__("contains_world_dynamics",True),lambda d:d["hardware_status"].__setitem__("independent_safety_controller_required",False)]
 assert all(mutated("embodiment",t) for t in tests);return{"unsafe_or_incompatible_embodiment_mutations_rejected":len(tests)}

def project_refusals():
 b=load(CONFIG);vs=[]
 x=json.loads(json.dumps(b));x["action"]="train";vs.append(x)
 x=json.loads(json.dumps(b));x["unknown"]=1;vs.append(x)
 x=json.loads(json.dumps(b));x["compute_profile"]="magic-cloud";vs.append(x)
 x=json.loads(json.dumps(b));x["export"]["overwrite"]=True;vs.append(x)
 x=json.loads(json.dumps(b));x["dataset_manifest"]["sha256"]="0"*64;vs.append(x)
 assert all(reject(lambda v=v:validate_project(v)) for v in vs[:4])
 with tempfile.TemporaryDirectory(prefix="r151-hash-",dir=ROOT) as d:
  p=Path(d)/"project.json";vs[4]["export"]["directory"]="package";p.write_text(json.dumps(vs[4]));assert reject(lambda:dry_run(p))
 return{"invalid_projects_rejected":len(vs),"training_action_rejected":True}

def estimate_profiles():
 base=load(CONFIG);results={}
 with tempfile.TemporaryDirectory(prefix="r151-compute-",dir=ROOT) as d:
  d=Path(d)
  for a in ("resolved_recipe_plan","dataset_manifest","embodiment_manifest"):base[a]["path"]=str((CONFIG.parent/base[a]["path"]).resolve())
  for profile in ("cpu","single-gpu","multi-gpu"):
   p=json.loads(json.dumps(base));p["compute_profile"]=profile;p["export"]["directory"]=f"package-{profile}";f=d/f"{profile}.json";f.write_text(json.dumps(p));results[profile]=dry_run(f)["compute"]
 assert results["cpu"]["optimizer_steps"]>results["single-gpu"]["optimizer_steps"]>results["multi-gpu"]["optimizer_steps"] and all(x["estimate_status"].startswith("heuristic") for x in results.values())
 return{"profiles":{k:{"batch_size":v["batch_size"],"optimizer_steps":v["optimizer_steps"],"duration_range_seconds":v["estimated_duration_range_seconds"]} for k,v in results.items()},"estimates_labeled_heuristic":True}

def execution_boundary():
 src=(ROOT/"src"/"recursive_onboarding.py").read_text();cli=(ROOT/"onboard_recursive.py").read_text();forbidden=("select_model(","fit(","train_project(","run_training_project(")
 assert not any(x in src for x in forbidden) and "dry_run(args.project)" in cli and reject(lambda:dry_run(CONFIG))
 return{"fitter_symbols_present":False,"training_calls":0,"existing_output_rejected":True}

CASES=(("clean",clean),("integrity",integrity),("relocated",relocated),("dataset_refusals",dataset_refusals),("embodiment_refusals",embodiment_refusals),("project_refusals",project_refusals),("estimate_profiles",estimate_profiles),("execution_boundary",execution_boundary))
def main():
 rs=[]
 for n,f in CASES:
  try:rs.append(Case(n,True,f()))
  except Exception as e:rs.append(Case(n,False,{},f"{type(e).__name__}: {e}\n{traceback.format_exc()}"))
 passed=sum(x.passed for x in rs);payload={"schema_version":"worldmodel-round151-evidence/1.0","round":151,"title":"Recursive dataset and embodiment onboarding dry run","passed":passed==len(rs),"gates_passed":passed,"gates_total":len(rs),"training_calls":0,"project_complete":False,"accepted_claim":"deterministic semantic dataset/embodiment compatibility dry run" if passed==len(rs) else "no onboarding dry-run authority","cases":[asdict(x) for x in rs],"limits":["reference-shaped fixture, not independent company data","declared manifest coverage depends on upstream converter evidence","heuristic compute estimates","no training, evaluation, simulation eligibility, or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"] else 1
if __name__=="__main__":raise SystemExit(main())

"""Round 153: audit no-clipping learning/deployment envelope policy."""
from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile,traceback
from dataclasses import asdict,dataclass
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];CONFIG=ROOT/"configs"/"round153_out_of_envelope_data_policy.json";MANIFEST=ROOT/"data"/"round-153-out-of-envelope-policy-manifest.json";EVIDENCE=ROOT/"data"/"round-153-out-of-envelope-data-policy.json"
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.envelope_policy import classify,derive
from src.streaming_coverage import sha
@dataclass(frozen=True)
class Case:name:str;passed:bool;evidence:dict;error:str|None=None
def load(p):return json.loads(p.read_text())
def exact_counts():
 m=load(MANIFEST);expected={"all":{"deployment_supported":253470,"extreme_outcome_training_only":6810},"observational_calibration":{"deployment_supported":75600},"observational_fit":{"deployment_supported":97200},"on_policy_fit":{"deployment_supported":80670,"extreme_outcome_training_only":6810}};assert m["records_classified"]==260280 and m["counts"]==expected;return{"records":m["records_classified"],"counts":m["counts"]}
def physical_separation():
 m=load(MANIFEST);x=m["maxima"];assert all(v["command_speed_m_s"]<=1.5 for v in x.values())and all(v["pre_object_speed_m_s"]<=1.5 for v in x.values())and x["on_policy_fit"]["post_object_speed_m_s"]>1.5 and x["observational_fit"]["post_object_speed_m_s"]<=1.5 and x["observational_calibration"]["post_object_speed_m_s"]<=1.5
 return{"command_max_m_s":max(v["command_speed_m_s"]for v in x.values()),"pre_state_max_m_s":max(v["pre_object_speed_m_s"]for v in x.values()),"post_state_max_m_s":max(v["post_object_speed_m_s"]for v in x.values()),"extremes_are_realized_outcomes_not_commands":True}
def no_mutation():
 m=load(MANIFEST);i=m["invariants"];assert i["values_modified"]==i["values_clipped"]==i["labels_rewritten"]==0 and i["original_roles_preserved"]and m["policy"]["clipping_allowed"]is False and m["policy"]["relabeling_allowed"]is False;return i
def calibration_and_runtime():
 m=load(MANIFEST);assert m["counts"]["observational_calibration"]=={"deployment_supported":75600}and m["policy"]["calibration_policy"].startswith("preserve_original_role")and m["invariants"]["runtime_authority_requires_deployment_supported_input"]and m["invariants"]["out_of_envelope_runtime_disposition"]=="abstain_and_safe_controller";return{"calibration_role_preserved":True,"calibration_supported_records":75600,"runtime_extreme_input":"abstain_and_safe_controller"}
def independent_reproduction():
 with tempfile.TemporaryDirectory(prefix="r153-",dir=ROOT)as d:
  o=Path(d)/"manifest.json";r=subprocess.run([sys.executable,str(ROOT/"derive_envelope_policy.py"),"--output",str(o)],cwd=ROOT,text=True,capture_output=True,timeout=120,check=True);assert o.read_bytes()==MANIFEST.read_bytes()and json.loads(r.stdout)["sha256"]==sha(MANIFEST)
 return{"byte_identical":True,"sha256":sha(MANIFEST)}
def boundary_cases():
 p=load(CONFIG)["policy"];position=[[0,0],[1,1]];cases={"supported":([1.5,0],[1.5,0],[1.5,0],"deployment_supported"),"outcome":([1.5,0],[1.5,0],[1.50000000001,0],"extreme_outcome_training_only"),"recovery":([1.5,0],[1.50000000001,0],[1,0],"recovery_training_only"),"command":([1.50000000001,0],[1,0],[1,0],"invalid_command")}
 for _,(a,pre,post,want)in cases.items():assert classify(a,pre,post,position,p)==want
 assert classify([0,0],[0,0],[0,0],[[4.00000000001,0]],p)=="invalid_workspace";return{"exact_tolerance_aware_classes":5}
def policy_refusals():
 c=load(CONFIG);paths={k:(CONFIG.parent/c[k]["path"]).resolve()for k in("round144_population","round145_manifest","round149_population")};bad=[]
 for key in("clipping_allowed","relabeling_allowed"):
  p=json.loads(json.dumps(c["policy"]));p[key]=True;bad.append(p)
 rejected=0
 for p in bad:
  try:derive(paths["round144_population"],paths["round145_manifest"],paths["round149_population"],p)
  except ContractValidationError:rejected+=1
 assert rejected==2;return{"clipping_or_relabeling_policies_rejected":rejected}
def execution_boundary():
 source=(ROOT/"src"/"envelope_policy.py").read_text()+(ROOT/"derive_envelope_policy.py").read_text();assert not any(x in source for x in("select_model(","fit(","train_project(","run_training_project("));return{"fitter_symbols_present":False,"training_calls":0}
CASES=(("exact_counts",exact_counts),("physical_separation",physical_separation),("no_mutation",no_mutation),("calibration_and_runtime",calibration_and_runtime),("independent_reproduction",independent_reproduction),("boundary_cases",boundary_cases),("policy_refusals",policy_refusals),("execution_boundary",execution_boundary))
def main():
 rs=[]
 for n,f in CASES:
  try:rs.append(Case(n,True,f()))
  except Exception as e:rs.append(Case(n,False,{},f"{type(e).__name__}: {e}\n{traceback.format_exc()}"))
 passed=sum(x.passed for x in rs);payload={"schema_version":"worldmodel-round153-evidence/1.0","round":153,"title":"Out-of-envelope physical data policy","passed":passed==len(rs),"gates_passed":passed,"gates_total":len(rs),"training_calls":0,"project_complete":False,"accepted_claim":"record-preserving separation of learning outcomes from deployment authority"if passed==len(rs)else"no out-of-envelope data-policy authority","cases":[asdict(x)for x in rs],"limits":["policy over current planar simulator corpus","1.5 m/s reference deployment envelope is a fixture, not hardware certification","extreme outcomes retained but no model trained on them","no simulation eligibility or hardware approval"]};EVIDENCE.write_text(json.dumps(payload,indent=2,sort_keys=True)+"\n");print(json.dumps(payload,indent=2,sort_keys=True));return 0 if payload["passed"]else 1
if __name__=="__main__":raise SystemExit(main())

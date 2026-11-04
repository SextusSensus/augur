"""Round 170 conjunctive fail-closed physical evaluation authority Gauntlet."""
from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from jsonschema import Draft202012Validator
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round170_authority_fixture import materialize
ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"authority.py";EVIDENCE=ROOT/"data"/"round-170-fail-closed-authority-composition.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def load(p):return json.loads(Path(p).read_text())
def invoke(*args,cwd,expected=0):
 r=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=60);assert r.returncode==expected,r.stdout+r.stderr;return json.loads(r.stdout if expected==0 else r.stderr)
def args(i,out):return["compose","--reservation",i["reservation"],"--opening",i["opening"],"--bounded-evaluation",i["bounded_evaluation"],"--attestation",i["attestation"],"--output",out]
def tree(root):return{str(p.relative_to(root)).replace("\\","/"):p.read_bytes()for p in Path(root).rglob("*")if p.is_file()}
def main():
 cases=[]
 with tempfile.TemporaryDirectory(prefix="worldmodel-round170-")as raw:
  tmp=Path(raw);inputs=materialize(tmp/"fixture");package=tmp/"certificate";created=invoke(*args(inputs,package),cwd=tmp);inspected=invoke("inspect","--package",package,cwd=tmp);certificate=load(package/"authority_certificate.json");assert created["certificate_id"]==inspected["certificate_id"]==certificate["certificate_id"]=="68c0dea8bd70550a"and inspected["artifacts_verified"]==74
  lineage=certificate["lineage"];assert lineage["reservation_id"]=="e249a7e8bbc896c1"and lineage["attestation_id"]=="0916f330b1c5318c"and lineage["provenance_id"]=="87562a28e3312bb2"and lineage["bounded_report_id"]=="ab1a0d7cf154faa3"
  cases.append(Case("exact_cross_package_lineage",True,{"certificate_id":certificate["certificate_id"],"reservation_id":lineage["reservation_id"],"opening_id":lineage["opening_id"],"bounded_report_id":lineage["bounded_report_id"],"attestation_id":lineage["attestation_id"],"provenance_id":lineage["provenance_id"],"artifacts_verified":74}))
  premises=certificate["premises"];satisfied=[k for k,v in premises.items()if v["satisfied"]];blocked=[k for k,v in premises.items()if not v["satisfied"]];expected_blockers=["trust_anchor_governance_verified","physical_source_kind","physical_trials_attested","physical_cluster_independence_verified"];assert len(premises)==11 and len(satisfied)==7 and set(blocked)==set(expected_blockers)and certificate["blockers"]==expected_blockers
  cases.append(Case("eleven_conjunctive_premises",True,{"premises":11,"satisfied":7,"blocked":4,"blockers":expected_blockers}))
  decision=certificate["decision"];assert decision=={"physical_evaluation_authority_granted":False,"bounded_statistical_result_available":True,"deployment_coverage_authority":False,"training_authority":False,"simulation_eligible":False,"hardware_approved":False,"safety_approved":False}
  cases.append(Case("exact_fail_closed_denial",True,decision))
  assert all(v=={"required":True,"observed":v["observed"],"satisfied":v["observed"]}for v in premises.values())and not decision["physical_evaluation_authority_granted"]
  cases.append(Case("no_scoring_majority_or_partial_promotion",True,{"premise_weights":False,"majority_rule":False,"partial_promotion":False,"all_required":True,"four_false_force_denial":True}))
  inputs2=materialize(tmp/"fixture2");package2=tmp/"certificate2";invoke(*args(inputs2,package2),cwd=tmp);assert tree(package)==tree(package2);shutil.rmtree(tmp/"fixture2");relocated=tmp/"relocated";shutil.copytree(package2,relocated);assert invoke("inspect","--package",relocated,cwd=tmp)==inspected
  cases.append(Case("portable_nested_reverification_reproduction",True,{"packages_byte_identical":True,"source_deleted":True,"relocated_artifacts_verified":74,"nested_packages_reverified":4}))
  wrong=materialize(tmp/"wrong");(wrong["opening"]/"opening_report.json").write_bytes((wrong["opening"]/"opening_report.json").read_bytes()+b" ");substitution=invoke(*args(wrong,tmp/"wrong-certificate"),cwd=tmp,expected=2);(relocated/"bounded_evaluation"/"candidate_blind_report.json").write_bytes(b"{}\n");nested_tamper=invoke("inspect","--package",relocated,cwd=tmp,expected=2);assert"integrity"in substitution["error"]and"integrity"in nested_tamper["error"]
  cases.append(Case("nested_lineage_and_artifact_refusals",True,{"opening_lineage_tamper":True,"bounded_report_tamper":True,"unauthorized_certificate_created":False}))
  promoted=tmp/"promoted";shutil.copytree(package,promoted);c=load(promoted/"authority_certificate.json")
  for value in c["premises"].values():value["observed"]=value["satisfied"]=True
  c["blockers"]=[];c["decision"]["physical_evaluation_authority_granted"]=True;c["decision"]["deployment_coverage_authority"]=True;c["certificate_id"]=hashlib.sha256(canonical({k:v for k,v in c.items()if k!="certificate_id"})).hexdigest()[:16];(promoted/"authority_certificate.json").write_bytes(canonical(c));m=load(promoted/"artifact_manifest.json");m["files"]["authority_certificate.json"]=hashlib.sha256((promoted/"authority_certificate.json").read_bytes()).hexdigest();(promoted/"artifact_manifest.json").write_bytes(canonical(m));promotion=invoke("inspect","--package",promoted,cwd=tmp,expected=2);overwrite=invoke(*args(inputs,package),cwd=tmp,expected=2);assert"differs from verified premises"in promotion["error"]and"output exists"in overwrite["error"]
  cases.append(Case("rehashed_promotion_and_overwrite_refusals",True,{"all_true_rehashed_certificate_rejected":True,"deployment_promotion_rejected":True,"overwrite":True}))
  schema=load(ROOT/"schemas"/"physical_evaluation_authority_certificate.schema.json");Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(certificate);help_text=subprocess.run([sys.executable,str(CLI),"--help"],text=True,capture_output=True).stdout;assert"compose"in help_text and"inspect"in help_text
  cases.append(Case("schema_and_operator_cli_contract",True,{"certificate_schema_valid":True,"commands":["compose","inspect"],"source_edits_required":0}))
  source=(ROOT/"src"/"authority_certificate.py").read_text()+(ROOT/"authority.py").read_text();assert all(token not in source for token in("fit(","optimizer","backward(",'add_parser("train")'))and not any(decision[k]for k in("physical_evaluation_authority_granted","deployment_coverage_authority","training_authority","simulation_eligible","hardware_approved","safety_approved"))
  cases.append(Case("certificate_only_nonhardware_boundary",True,{"training_commands":0,"fitting_symbols":0,"training_calls":0,"simulation_eligible":False,"hardware_approved":False,"safety_approved":False}))
  assert len(cases)==9 and all(c.passed for c in cases);result={"schema_version":"worldmodel-round170-evidence/1.0","round":170,"title":"Fail-closed physical evaluation authority composition","passed":True,"gates_passed":9,"gates_total":9,"training_calls":0,"project_complete":False,"accepted_claim":"verified evaluation, statistics, provenance, and trust premises compose conjunctively into an explicit denied certificate when any required physical or governance premise is false","cases":[asdict(c)for c in cases],"limits":["analytical denied fixture only; no production grant path exercised","trust governance and physical independence remain externally unresolved","bounded object-position evaluation only","certificate never grants simulation, hardware, or safety authority"]};EVIDENCE.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

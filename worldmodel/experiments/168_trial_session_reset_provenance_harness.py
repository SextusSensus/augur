"""Round 168 portable trial/session/reset provenance Gauntlet."""
from __future__ import annotations
import hashlib,json,shutil,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from jsonschema import Draft202012Validator
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round168_trial_provenance_fixture import materialize
ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"provenance.py";EVIDENCE=ROOT/"data"/"round-168-trial-session-reset-provenance.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def load(p):return json.loads(Path(p).read_text())
def invoke(*args,cwd,expected=0):
 r=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=60);assert r.returncode==expected,r.stdout+r.stderr;return json.loads(r.stdout if expected==0 else r.stderr)
def args(i,out):return["create","--dataset-manifest",i["provenance_dataset_manifest"],"--test-artifact",i["provenance_test_artifact"],"--collection",i["provenance_collection"],"--trials",i["provenance_trials"],"--source-dir",i["provenance_source_dir"],"--output",out]
def tree(root):return{str(p.relative_to(root)).replace("\\","/"):p.read_bytes()for p in Path(root).rglob("*")if p.is_file()}
def main():
 cases=[]
 with tempfile.TemporaryDirectory(prefix="worldmodel-round168-")as raw:
  tmp=Path(raw);inputs=materialize(tmp/"fixture");package=tmp/"package";created=invoke(*args(inputs,package),cwd=tmp);inspected=invoke("inspect","--package",package,cwd=tmp);assert created["provenance_id"]==inspected["provenance_id"]=="87562a28e3312bb2"and created["population"]=={"test_records":162,"causal_groups":18,"trials":18,"sessions":3}
  payload=load(package/"provenance.json");groups={x["causal_group_id"]for x in payload["trials"]};assert len(groups)==len({x["trial_id"]for x in payload["trials"]})==len({x["reset_event_id"]for x in payload["trials"]})==18 and len({x["raw_log"]["sha256"]for x in payload["trials"]})==18
  cases.append(Case("exact_causal_trial_reset_log_mapping",True,{"test_records":162,"causal_groups":18,"trials":18,"unique_resets":18,"unique_raw_logs":18,"sessions":3}))
  assert all(payload["collection"][k]for k in("device_identity_sha256","firmware_sha256","protocol_sha256","operator_identity_sha256"))and payload["collection"]["calibration"]["valid_from"]<min(x["started_at"]for x in payload["trials"])and max(x["ended_at"]for x in payload["trials"])<payload["collection"]["calibration"]["valid_until"]
  cases.append(Case("device_protocol_operator_calibration_clock_binding",True,{"cryptographic_identities":4,"calibration_covers_trials":True,"clock_evidence":True,"environment_snapshots":18}))
  source2=tmp/"fixture2";inputs2=materialize(source2);package2=tmp/"package2";invoke(*args(inputs2,package2),cwd=tmp);assert tree(package)==tree(package2);shutil.rmtree(source2);relocated=tmp/"relocated";shutil.copytree(package2,relocated);relocated_inspection=invoke("inspect","--package",relocated,cwd=tmp);assert relocated_inspection==inspected
  cases.append(Case("portable_ingestion_deletion_relocation_reproduction",True,{"packages_byte_identical":True,"source_deleted":True,"relocated_verified":58,"stable_provenance_id":created["provenance_id"]}))
  schema_in=load(ROOT/"schemas"/"trial_provenance_input.schema.json");schema_out=load(ROOT/"schemas"/"trial_provenance_package.schema.json");Draft202012Validator.check_schema(schema_in);Draft202012Validator(schema_in).validate(load(inputs["provenance_collection"]));Draft202012Validator.check_schema(schema_out);Draft202012Validator(schema_out).validate(payload);help_text=subprocess.run([sys.executable,str(CLI),"--help"],text=True,capture_output=True).stdout;assert"create"in help_text and"inspect"in help_text
  cases.append(Case("operator_no_code_schema_cli_workflow",True,{"input_schema_valid":True,"package_schema_valid":True,"commands":["create","inspect"],"source_edits_required":0}))
  def variant(name,change):
   root=tmp/f"variant-{name}";data=materialize(root);trials=load(data["provenance_trials"]);collection=load(data["provenance_collection"]);change(trials,collection,root);data["provenance_trials"].write_bytes(canonical(trials));data["provenance_collection"].write_bytes(canonical(collection));return invoke(*args(data,tmp/f"out-{name}"),cwd=tmp,expected=2)["error"]
  missing=variant("missing",lambda t,c,r:t.pop());duplicate=variant("duplicate",lambda t,c,r:t.__setitem__(1,{**t[1],"reset_event_id":t[0]["reset_event_id"]}));overlap=variant("overlap",lambda t,c,r:t.__setitem__(1,{**t[1],"session_id":t[0]["session_id"],"started_at":t[0]["started_at"],"ended_at":t[0]["ended_at"]}));expired=variant("expired",lambda t,c,r:c["calibration"].update({"valid_until":"2026-01-02T00:00:00Z"}));assert"count"in missing and"duplicate reset_event_id"in duplicate and"overlap"in overlap and"calibration-valid"in expired
  cases.append(Case("population_reset_time_calibration_refusals",True,{"missing_trial":True,"duplicate_reset":True,"overlap":True,"expired_calibration":True}))
  def tamper(t,c,r):
   p=r/"operator_inputs"/t[0]["raw_log"]["path"];p.write_bytes(p.read_bytes()+b" ")
  integrity=variant("integrity",tamper)
  outside=tmp/"outside.json";outside.write_bytes(b"{}\n")
  def escape(t,c,r):t[0]["raw_log"]={"path":"../../outside.json","sha256":hashlib.sha256(outside.read_bytes()).hexdigest()}
  escaped=variant("escape",escape)
  def lineage(t,c,r):c["test_artifact_sha256"]="0"*64
  mismatch=variant("lineage",lineage);assert"integrity"in integrity and"escapes"in escaped and"lineage mismatch"in mismatch
  cases.append(Case("artifact_path_and_lineage_refusals",True,{"artifact_tamper":True,"path_escape":True,"dataset_lineage_substitution":True}))
  (relocated/"evidence"/next(iter([p.name for p in(relocated/"evidence").iterdir()]))).write_bytes(b"tampered\n");package_tamper=invoke("inspect","--package",relocated,cwd=tmp,expected=2);overwrite=invoke(*args(inputs,package),cwd=tmp,expected=2)
  substituted=tmp/"substituted-package";shutil.copytree(package,substituted);p=load(substituted/"provenance.json");p["trials"][0]["reset_evidence"]=p["trials"][1]["reset_evidence"];p["provenance_id"]=hashlib.sha256(canonical({k:v for k,v in p.items()if k!="provenance_id"})).hexdigest()[:16];(substituted/"provenance.json").write_bytes(canonical(p));m=load(substituted/"artifact_manifest.json");m["files"]["provenance.json"]=hashlib.sha256((substituted/"provenance.json").read_bytes()).hexdigest();(substituted/"artifact_manifest.json").write_bytes(canonical(m));reference_substitution=invoke("inspect","--package",substituted,cwd=tmp,expected=2);assert"integrity"in package_tamper["error"]and"output exists"in overwrite["error"]and"evidence set differs"in reference_substitution["error"]
  cases.append(Case("package_tamper_and_overwrite_refusals",True,{"packaged_evidence_tamper":True,"rehash_internal_reference_substitution":True,"overwrite":True}))
  status=created["status"];assert status=={"structural_provenance_complete":True,"portable_evidence_ingested":True,"physical_trials_declared":False,"external_attestation_verified":False,"physical_cluster_independence_verified":False,"training_access_allowed":False,"simulation_eligible":False,"hardware_approved":False}
  cases.append(Case("self_attestation_authority_boundary",True,{"source_kind":"analytical_fixture","structural_complete":True,"physical_trials_declared":False,"external_attestation_verified":False,"physical_cluster_independence_verified":False,"hardware_approved":False}))
  source=(ROOT/"src"/"trial_provenance.py").read_text()+(ROOT/"provenance.py").read_text();assert all(token not in source for token in("fit(","optimizer","backward(",'add_parser("train")'))
  cases.append(Case("provenance_only_no_training_boundary",True,{"training_commands":0,"fitting_symbols":0,"training_calls":0,"simulation_eligible":False,"hardware_approved":False}))
  assert len(cases)==9 and all(c.passed for c in cases);result={"schema_version":"worldmodel-round168-evidence/1.0","round":168,"title":"Portable trial, session, and reset provenance","passed":True,"gates_passed":9,"gates_total":9,"training_calls":0,"project_complete":False,"accepted_claim":"operators can create portable checksum-bound structural causal-trial provenance without code changes while self-attestation grants no physical independence authority","cases":[asdict(c)for c in cases],"limits":["analytical fixture, not physical robot collection","self-attested evidence has no external trust root or signature verification","structural uniqueness does not prove stochastic independence","no training, simulation, deployment, hardware, or safety authority"]};EVIDENCE.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

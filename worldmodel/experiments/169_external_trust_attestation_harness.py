"""Round 169 Ed25519 root/policy/dual-role attestation Gauntlet."""
from __future__ import annotations
import base64,hashlib,json,shutil,subprocess,sys,tempfile
from dataclasses import asdict,dataclass
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from jsonschema import Draft202012Validator
from materialize_round156_independent_canonical_fixture import canonical
from materialize_round169_trust_attestation_fixture import EVALUATION_TIME,materialize
ROOT=Path(__file__).resolve().parents[1];CLI=ROOT/"attestation.py";EVIDENCE=ROOT/"data"/"round-169-external-trust-attestation.json"
@dataclass
class Case:name:str;passed:bool;evidence:dict
def load(p):return json.loads(Path(p).read_text())
def invoke(*args,cwd,expected=0):
 r=subprocess.run([sys.executable,str(CLI),*(str(x)for x in args)],cwd=cwd,text=True,capture_output=True,timeout=60);assert r.returncode==expected,r.stdout+r.stderr;return json.loads(r.stdout if expected==0 else r.stderr)
def args(i,out,time=EVALUATION_TIME):return["verify","--provenance",i["provenance_package"],"--trust-root",i["trust_root"],"--pinned-root-sha256",i["pinned_root_sha256"],"--policy",i["signer_policy"],"--policy-signature",i["policy_signature"],"--attestations",i["attestations"],"--evaluation-time",time,"--output",out]
def tree(root):return{str(p.relative_to(root)).replace("\\","/"):p.read_bytes()for p in Path(root).rglob("*")if p.is_file()}
def private(label):return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(label.encode()).digest())
def b64(x):return base64.b64encode(x).decode()
def resign_policy(i,policy):
 i["signer_policy"].write_bytes(canonical(policy));root=load(i["trust_root"]);sig={"root_key_id":root["key_id"],"policy_sha256":hashlib.sha256(i["signer_policy"].read_bytes()).hexdigest(),"signature_b64":b64(private("round169-root").sign(canonical(policy)))};i["policy_signature"].write_bytes(canonical(sig))
def main():
 cases=[]
 with tempfile.TemporaryDirectory(prefix="worldmodel-round169-")as raw:
  tmp=Path(raw);inputs=materialize(tmp/"fixture");output=tmp/"package";created=invoke(*args(inputs,output),cwd=tmp);inspected=invoke("inspect","--package",output,cwd=tmp);report=load(output/"attestation_report.json");assert created["attestation_id"]==inspected["attestation_id"]==report["attestation_id"]=="0916f330b1c5318c"and inspected["artifacts_verified"]==64
  cases.append(Case("pinned_root_signed_policy_chain",True,{"attestation_id":created["attestation_id"],"root_key_id":report["trust_root"]["key_id"],"pinned_root_sha256":inputs["pinned_root_sha256"],"policy_id":report["policy"]["policy_id"],"cryptographic_chain_verified":True,"artifacts_verified":64}))
  roles=report["verified_attestations"];assert set(roles)=={"independent_auditor","facility_quality_officer"}and len({v["signer_key_id"]for v in roles.values()})==len({v["signer_entity_id"]for v in roles.values()})==2
  cases.append(Case("distinct_required_roles_keys_entities",True,{"roles":list(roles),"distinct_keys":2,"distinct_entities":2,"required_signer_roles_verified":True}))
  provenance=load(output/"provenance"/"provenance.json");attestations=load(output/"trust_inputs"/"attestations.json");assert all(x["statement"]["provenance_id"]==provenance["provenance_id"]and x["statement"]["provenance_sha256"]==hashlib.sha256((output/"provenance"/"provenance.json").read_bytes()).hexdigest()and x["statement"]["source_kind"]=="analytical_fixture"for x in attestations)
  cases.append(Case("exact_provenance_source_claim_binding",True,{"provenance_id":provenance["provenance_id"],"signed_statements":2,"source_kind":"analytical_fixture","claims_per_statement":2}))
  expired=materialize(tmp/"expired");expiry=invoke(*args(expired,tmp/"expired-out","2026-12-02T00:00:00Z"),cwd=tmp,expected=2)
  revoked=materialize(tmp/"revoked");policy=load(revoked["signer_policy"]);policy["keys"][0]["revoked_at"]="2026-05-15T00:00:00Z";resign_policy(revoked,policy);revocation=invoke(*args(revoked,tmp/"revoked-out"),cwd=tmp,expected=2);assert"validity window"in expiry["error"]and"revoked"in revocation["error"]
  cases.append(Case("expiry_and_revocation_enforcement",True,{"expired_attestation":True,"revoked_signer_key":True,"unauthorized_packages_created":0}))
  altered=materialize(tmp/"altered");a=load(altered["attestations"]);a[0]["statement"]["provenance_sha256"]="0"*64;altered["attestations"].write_bytes(canonical(a));altered_error=invoke(*args(altered,tmp/"altered-out"),cwd=tmp,expected=2)
  badroot=materialize(tmp/"badroot");root=load(badroot["trust_root"]);raw=private("substitute-root").public_key().public_bytes_raw();root["public_key_b64"]=b64(raw);root["key_id"]="root-"+hashlib.sha256(raw).hexdigest()[:16];badroot["trust_root"].write_bytes(canonical(root));ps=load(badroot["policy_signature"]);ps["root_key_id"]=root["key_id"];badroot["policy_signature"].write_bytes(canonical(ps));root_error=invoke(*args(badroot,tmp/"badroot-out"),cwd=tmp,expected=2)
  duplicate=materialize(tmp/"duplicate");policy=load(duplicate["signer_policy"]);policy["keys"][1]["role"]="independent_auditor";policy["keys"][1]["entity_id"]=policy["keys"][0]["entity_id"];resign_policy(duplicate,policy);dupatt=load(duplicate["attestations"]);dupatt[1]["statement"]["signer_role"]="independent_auditor";dupatt[1]["statement"]["signer_entity_id"]=policy["keys"][0]["entity_id"];dupatt[1]["signature_b64"]=b64(private("round169-facility_quality_officer").sign(canonical(dupatt[1]["statement"])));duplicate["attestations"].write_bytes(canonical(dupatt));duplicate_error=invoke(*args(duplicate,tmp/"duplicate-out"),cwd=tmp,expected=2);assert"lineage or claims"in altered_error["error"]and"out-of-band pin"in root_error["error"]and("distinct"in duplicate_error["error"]or"incomplete"in duplicate_error["error"])
  cases.append(Case("substitution_and_signer_collision_refusals",True,{"statement_lineage_substitution":True,"out_of_band_root_pin_substitution":True,"duplicate_role_entity":True}))
  inputs2=materialize(tmp/"fixture2");output2=tmp/"package2";invoke(*args(inputs2,output2),cwd=tmp);assert tree(output)==tree(output2);shutil.rmtree(tmp/"fixture2");relocated=tmp/"relocated";shutil.copytree(output2,relocated);assert invoke("inspect","--package",relocated,cwd=tmp)==inspected
  cases.append(Case("portable_deletion_relocation_reproduction",True,{"packages_byte_identical":True,"sources_deleted":True,"relocated_artifacts_verified":64,"stable_attestation_id":created["attestation_id"]}))
  (relocated/"trust_inputs"/"attestations.json").write_bytes(b"[]\n");tamper=invoke("inspect","--package",relocated,cwd=tmp,expected=2);overwrite=invoke(*args(inputs,output),cwd=tmp,expected=2);assert"integrity"in tamper["error"]and"output exists"in overwrite["error"]
  cases.append(Case("package_tamper_and_overwrite_refusals",True,{"packaged_attestation_tamper":True,"overwrite":True}))
  schema=load(ROOT/"schemas"/"trust_attestation_report.schema.json");Draft202012Validator.check_schema(schema);Draft202012Validator(schema).validate(report);help_text=subprocess.run([sys.executable,str(CLI),"--help"],text=True,capture_output=True).stdout;assert"verify"in help_text and"inspect"in help_text
  cases.append(Case("schema_and_operator_cli_contract",True,{"report_schema_valid":True,"commands":["verify","inspect"],"source_edits_required":0}))
  status=report["status"];assert status=={"cryptographic_chain_verified":True,"required_signer_roles_verified":True,"external_role_attestation_verified":True,"trust_anchor_governance_verified":False,"physical_trials_attested":False,"physical_cluster_independence_verified":False,"training_access_allowed":False,"simulation_eligible":False,"hardware_approved":False};source=(ROOT/"src"/"trust_attestation.py").read_text()+(ROOT/"attestation.py").read_text();assert all(token not in source for token in("fit(","optimizer","backward(",'add_parser("train")'))
  cases.append(Case("cryptographic_but_nonphysical_authority_boundary",True,{"external_role_attestation_verified":True,"trust_anchor_governance_verified":False,"physical_trials_attested":False,"physical_cluster_independence_verified":False,"training_calls":0,"hardware_approved":False}))
  assert len(cases)==9 and all(c.passed for c in cases);result={"schema_version":"worldmodel-round169-evidence/1.0","round":169,"title":"External-role cryptographic provenance attestation","passed":True,"gates_passed":9,"gates_total":9,"training_calls":0,"project_complete":False,"accepted_claim":"a pinned Ed25519 test root can verify a time-bounded dual-role provenance attestation chain with distinct signers, revocation, expiry, and portable integrity","cases":[asdict(c)for c in cases],"limits":["deterministic test trust domain, not externally governed production PKI","analytical provenance source, not physical trials","cryptographic signatures authenticate keys and bytes, not truth of claims","no physical independence, deployment, hardware, or safety authority"]};EVIDENCE.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

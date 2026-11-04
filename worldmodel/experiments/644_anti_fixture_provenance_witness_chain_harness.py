from __future__ import annotations
import base64,copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.anti_fixture_provenance_witness_chain import ProvenanceWitnessChainError,canonical,compile_provenance_witness_chain
def main()->int:
 checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 gate5=ROOT/"data/round-644-remote-execution-environment-attestation-evidence.json";chain=json.loads((ROOT/"examples/round644_external_trust/anti-fixture-provenance-witness-chain.json").read_text());artifact_hash=hashlib.sha256(b"round644-fixture-artifact-payload").hexdigest();chain.update({"remote_environment_attestation_receipt_id":"63f2018e7e05888cf889aba2f1d84b563fe94b18baa6ee1548915e2f310365cc","chain_id":"round644-fixture-provenance-chain","artifact":{"artifact_id":"round644-fixture-artifact","media_type":"application/octet-stream","sha256":artifact_hash,"size_bytes":35,"content_addressed":True}})
 keys=[Ed25519PrivateKey.from_private_bytes(hashlib.sha256(("round644-witness-"+str(i)).encode()).digest()) for i in (1,2)];owners=["fixture-capture-witness","fixture-custody-witness"]
 def make_events(value):
  events=[];previous="0"*64
  for i,(kind,key,owner) in enumerate(zip(("artifact_captured","custody_handoff"),keys,owners),1):
   public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);statement={"schema":"worldmodel.provenance-witness-statement.v1","chain_id":value["chain_id"],"sequence":i,"event_type":kind,"previous_event_sha256":previous,"artifact_sha256":value["artifact"]["sha256"],"occurred_at_utc":f"2026-08-19T21:0{i}:00Z","witness_owner":owner,"witness_key_id":f"fixture-witness-{i}-key","witness_public_key_base64":base64.b64encode(public).decode(),"witness_fingerprint_sha256":hashlib.sha256(public).hexdigest(),"observed_origin":"repository_fixture","production_claimed":False};raw=canonical(statement);proof={"schema":"worldmodel.provenance-witness-proof.v1","algorithm":"Ed25519","key_id":statement["witness_key_id"],"key_owner":owner,"signed_statement_sha256":hashlib.sha256(raw).hexdigest(),"signature_base64":base64.b64encode(key.sign(raw)).decode(),"external_root_attestations_verified":0,"production_trusted":False};event={"statement":statement,"proof":proof};events.append(event);previous=hashlib.sha256(canonical(event)).hexdigest()
  value["events"]=events
 with tempfile.TemporaryDirectory(prefix="wm644-g6-") as temporary:
  root=Path(temporary);chain_path=root/"chain.json"
  def write(value):make_events(value);chain_path.write_bytes(canonical(value))
  def rejected(value,mutator=None):
   write(value)
   if mutator:
    encoded=json.loads(chain_path.read_text());mutator(encoded);chain_path.write_bytes(canonical(encoded))
   try:compile_provenance_witness_chain(gate5,chain_path)
   except (ProvenanceWitnessChainError,OSError,ValueError):return True
   return False
  write(chain);receipt=compile_provenance_witness_chain(gate5,chain_path)
  check("gate5_lineage_bound",receipt["gate5_evidence_identity"]==chain["gate5_evidence_identity"])
  check("artifact_identity_bound",receipt["artifact_sha256"]==artifact_hash and receipt["artifact_identity_verified"])
  check("ordered_chain_verified",receipt["event_count"]==2 and receipt["chain_continuity_verified"])
  check("independent_witnesses_verified",receipt["witness_owner_count"]==2 and receipt["witness_signatures_verified"]==2)
  check("fixture_origin_preserved",receipt["declared_origin"]=="repository_fixture" and not receipt["fixture_promotion_permitted"])
  check("unanchored_not_production",receipt["external_root_attestations_verified"]==0 and not receipt["production_trust_activated"])
  check("zero_authority",not receipt["authentic_external_evidence_accepted"] and receipt["training_runs_performed"]==0 and not receipt["hardware_dispatch_performed"])
  out=root/"receipt.json";done=subprocess.run([sys.executable,str(ROOT/"build_anti_fixture_provenance_witness_chain.py"),"--gate5-evidence",str(gate5),"--chain",str(chain_path),"--output",str(out)],cwd=root,capture_output=True,text=True);check("cli_relocation_and_determinism",done.returncode==0 and json.loads(out.read_text())["provenance_witness_chain_receipt_id"]==receipt["provenance_witness_chain_receipt_id"])
  changed=copy.deepcopy(chain);changed["gate5_evidence_identity"]="0"*64;check("lineage_substitution_rejected",rejected(changed))
  changed=copy.deepcopy(chain);changed["artifact"]["sha256"]="0"*64;check("artifact_substitution_rejected",rejected(changed,lambda x:x["events"][1]["statement"].update({"artifact_sha256":artifact_hash})))
  check("chain_link_tamper_rejected",rejected(copy.deepcopy(chain),lambda x:x["events"][1]["statement"].update({"previous_event_sha256":"0"*64})))
  check("witness_collapse_rejected",rejected(copy.deepcopy(chain),lambda x:x["events"][1]["statement"].update({"witness_owner":owners[0]})))
  changed=copy.deepcopy(chain);changed["declared_origin"]="external";check("fixture_relabel_rejected",rejected(changed))
  check("chronology_reversal_rejected",rejected(copy.deepcopy(chain),lambda x:x["events"][1]["statement"].update({"occurred_at_utc":"2026-08-19T21:00:00Z"})))
  changed=copy.deepcopy(chain);changed["authority"]["fixture_promotion_permitted"]=True;check("promotion_authority_rejected",rejected(changed))
  check("signature_tamper_rejected",rejected(copy.deepcopy(chain),lambda x:x["events"][0]["proof"].update({"signature_base64":base64.b64encode(b"x"*64).decode()})))
  passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round644.anti-fixture-provenance-witness-chain-evidence.v1","round":644,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"provenance_witness_chain_receipt_id":receipt["provenance_witness_chain_receipt_id"],"gate5_evidence_identity":receipt["gate5_evidence_identity"],"artifact_identity_verified":True,"chain_continuity_verified":True,"witness_signatures_verified":2,"witness_owner_count":2,"declared_origin":"repository_fixture","external_root_attestations_verified":0,"production_trust_activated":False,"fixture_promotion_permitted":False,"authentic_external_evidence_accepted":False,"training_runs_performed":0,"hardware_dispatch_performed":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-644-anti-fixture-provenance-witness-chain-evidence.json").write_bytes(canonical(evidence))
  if passed!=16:raise AssertionError(json.dumps(evidence,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())

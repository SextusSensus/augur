from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
EXPECTED=[
(1,"round-644-external-evidence-trust-policy-evidence.json","worldmodel.round644.external-evidence-trust-policy-evidence.v1","b11a176fea9d0818162e80721fe3436e30b04d03f2134590118be3333eb1ec23"),
(2,"round-644-external-campaign-owner-key-activation-evidence.json","worldmodel.round644.external-campaign-owner-key-activation-evidence.v1","fa65851f8721b09d8b7cd77904ca89734935deb45dddbb787df8ab1b117e1099"),
(3,"round-644-external-evaluator-key-activation-evidence.json","worldmodel.round644.external-evaluator-key-activation-evidence.v1","06f11928a7e4b4d4952057fe12c43f2d153a8ac3976ce23bf30765d5d39236db"),
(4,"round-644-external-hardware-safety-key-activation-evidence.json","worldmodel.round644.external-hardware-safety-key-activation-evidence.v1","2bd12b62411b38aa1e8ebd937524e7d25c38e10bffc4eb018b382bead9b44b60"),
(5,"round-644-remote-execution-environment-attestation-evidence.json","worldmodel.round644.remote-execution-environment-attestation-evidence.v1","f988464829ee0b70f024fa2abacbd11e1a46b4deab86a98447e9810a28ca1a32"),
(6,"round-644-anti-fixture-provenance-witness-chain-evidence.json","worldmodel.round644.anti-fixture-provenance-witness-chain-evidence.v1","77fcd38266e1ecb036973b5e1ee2f155e3772ae4e0fda30d4a27e9d05be06268"),
(7,"round-644-trusted-external-training-run-intake-evidence.json","worldmodel.round644.trusted-external-training-run-intake-evidence.v1","679281c8d67bac53a5fedf7185d990a324da9f8002fbe70d58533fe364ae6cff"),
(8,"round-644-trusted-eval-sim-hardware-evidence-intake-evidence.json","worldmodel.round644.trusted-eval-sim-hardware-evidence-intake-evidence.v1","24559321ffc4d49275addf06544fa55e55d88f0dc2953af4177a138a8bba6ba0")]
OPERATIONS=["verify_trust_policy","verify_campaign_owner_key","verify_independent_evaluator_key","verify_hardware_and_safety_keys","verify_remote_environment","verify_provenance_witness_chain","verify_training_run_payloads","verify_eval_sim_hardware_payloads"]
AUTHORITY={"evidence_verification_permitted":True,"production_trust_activated":False,"training_execution_permitted":False,"target_opening_permitted":False,"hardware_dispatch_permitted":False,"safety_approval_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class ZeroCodeJourneyError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise ZeroCodeJourneyError(label+" fields differ")
 return v
def compile_zero_code_journey(workflow_path:Path,evidence_root:Path)->dict[str,Any]:
 workflow=json.loads(workflow_path.read_text(encoding="utf-8"));exact(workflow,{"schema","journey_id","operations","evidence","user_code_files","callbacks","network_access","execution_mode","expected_result","authority"},"workflow")
 if workflow["schema"]!="worldmodel.zero-code-trusted-evidence-journey.v1" or not isinstance(workflow["journey_id"],str) or not workflow["journey_id"] or workflow["operations"]!=OPERATIONS or workflow["user_code_files"]!=[] or workflow["callbacks"]!=[] or workflow["network_access"]!="disabled" or workflow["execution_mode"]!="verification_only" or workflow["expected_result"]!="fixture_chain_verified_not_trusted" or workflow["authority"]!=AUTHORITY:raise ZeroCodeJourneyError("zero-code workflow boundary differs")
 if not isinstance(workflow["evidence"],list) or len(workflow["evidence"])!=8:raise ZeroCodeJourneyError("evidence list differs")
 root=evidence_root.resolve();identities=[]
 for item,expected in zip(workflow["evidence"],EXPECTED):
  exact(item,{"gate","file","schema","evidence_identity"},"evidence item");gate,name,schema,identity=expected
  if item!={"gate":gate,"file":name,"schema":schema,"evidence_identity":identity}:raise ZeroCodeJourneyError("evidence order or identity differs")
  if Path(name).name!=name:raise ZeroCodeJourneyError("evidence path differs")
  path=(root/name).resolve()
  if path.parent!=root:raise ZeroCodeJourneyError("evidence path escapes root")
  value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
  fixture_bound=value.get("repository_fixture_only") is True or (gate==6 and value.get("declared_origin")=="repository_fixture")
  if value.get("schema")!=schema or value.get("gate")!=gate or value.get("status")!="pass" or stored!=identity or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("production_trust_activated") is not False or not fixture_bound:raise ZeroCodeJourneyError("evidence content differs")
  for key,val in value.items():
   if (key.endswith("accepted") or key.endswith("approved") or key=="physical_execution_authorized") and val not in (False,0):raise ZeroCodeJourneyError("evidence authority claim differs")
  identities.append(identity)
 out={"schema":"worldmodel.zero-code-trusted-evidence-journey-receipt.v1","status":"fixture_chain_verified_not_trusted","journey_id":workflow["journey_id"],"operations_verified":8,"evidence_files_verified":8,"evidence_identities":identities,"user_code_files_executed":0,"callbacks_executed":0,"network_requests_performed":0,"production_trust_activated":False,"repository_fixture_only":True,"authority":AUTHORITY,"trusted_external_evidence_accepted":False,"authentic_training_runs_accepted":0,"authentic_evaluation_cases_accepted":0,"authentic_simulation_trials_accepted":0,"authentic_hardware_trials_accepted":0,"deployment_approved":False,"physical_execution_authorized":False};out["zero_code_journey_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out

"""Model-external bounded verdict over blind evaluation and physical evidence."""
from __future__ import annotations
import base64,hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from .body_conditioned_evaluator_blind_challenge import SEED as EVALUATOR_SEED
from .contracts import ContractValidationError

EVIDENCE_FILES={1:"round-637-evaluator-blind-challenge-evidence.json",2:"round-637-blind-prediction-commitment-evidence.json",3:"round-637-controlled-target-opening-evidence.json",4:"round-637-independent-blind-metrics-evidence.json",5:"round-637-calibration-test-lifecycle-evidence.json",6:"round-637-physical-trial-schedule-evidence.json",7:"round-637-recorder-provenance-evidence.json"}
SIMULATION=["trained_external_checkpoint","actual_external_evaluation","all_metric_families_available","calibration_test_complete"]
HARDWARE=["paired_hardware_captures_complete","stop_braking_captures_complete","independent_recorders_verified"]
FACT_KEYS=set(SIMULATION+HARDWARE+["deployment_requested","actuation_requested"])
ALLOWED=["reject","request_more_evidence","qualify_simulation_only","recommend_hardware_review"]
POLICY_FIELDS={"schema","evaluator_id","required_gate_evidence_identities","simulation_requirements","hardware_review_additional_requirements","allowed_verdicts","authority"}
AUTHORITY={"deployment_approval_permitted":False,"actuation_authority_permitted":False,"hardware_dispatch_permitted":False,"physical_execution_authorized":False}
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("independent verdict JSON is unreadable") from exc
 reject(not isinstance(value,dict),"independent verdict JSON root differs");return value
def evidence_identity(value:Mapping[str,Any])->str:
 scientific={k:v for k,v in value.items() if k!="evidence_identity"};return hashlib.sha256(json.dumps(scientific,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def validate_verdict_policy(raw:Mapping[str,Any],root:Path)->dict[str,Any]:
 reject(not isinstance(raw,Mapping) or set(raw)!=POLICY_FIELDS or raw.get("schema")!="worldmodel.independent-evidence-verdict-policy.v1" or raw.get("evaluator_id")!="round637-development-independent-evaluator","independent verdict policy differs");identities=raw.get("required_gate_evidence_identities");reject(not isinstance(identities,Mapping) or set(identities)!={f"gate_{i}" for i in range(1,8)},"independent verdict gate identities differ")
 for gate,name in EVIDENCE_FILES.items():
  evidence=load(root/"data"/name);reject(evidence.get("seal_gate")!=gate or evidence.get("seal_gate_closed") is not True or evidence.get("status")!="pass" or evidence.get("evidence_identity")!=identities[f"gate_{gate}"] or evidence_identity(evidence)!=evidence["evidence_identity"],"independent verdict evidence differs")
 reject(raw.get("simulation_requirements")!=SIMULATION or raw.get("hardware_review_additional_requirements")!=HARDWARE or raw.get("allowed_verdicts")!=ALLOWED or raw.get("authority")!=AUTHORITY,"independent verdict requirements or authority differ");return dict(raw)
def evaluate_qualification(facts:Mapping[str,Any])->dict[str,Any]:
 reject(not isinstance(facts,Mapping) or set(facts)!=FACT_KEYS or any(not isinstance(v,bool) for v in facts.values()),"qualification facts differ");simulation_pass=all(facts[name] for name in SIMULATION);hardware_pass=simulation_pass and all(facts[name] for name in HARDWARE)
 if facts["deployment_requested"] or facts["actuation_requested"]:verdict="reject"
 elif hardware_pass:verdict="recommend_hardware_review"
 elif simulation_pass:verdict="qualify_simulation_only"
 else:verdict="request_more_evidence"
 return {"verdict":verdict,"simulation_requirements_passed":simulation_pass,"hardware_review_requirements_passed":hardware_pass,"open_requirements":[name for name in SIMULATION+HARDWARE if not facts[name]],"deployment_approved":False,"actuation_authorized":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False}
def current_facts(root:Path)->dict[str,Any]:
 submission=load(root/"packages/round-636-external-evidence-submission/submission.json");metrics=load(root/"packages/round-637-independent-blind-metrics/metric_report.json");lifecycle=load(root/"packages/round-637-calibration-test-lifecycle/lifecycle.json");schedule=load(root/"packages/round-637-physical-trial-schedule/schedule.json");recorders=load(root/"packages/round-637-recorder-provenance/recorder_contracts.json");return {"trained_external_checkpoint":submission.get("checkpoint_state")=="trained_external" and submission.get("claims",{}).get("training_executed") is True,"actual_external_evaluation":metrics.get("actual_external_evaluation_performed") is True,"all_metric_families_available":metrics.get("all_required_metric_families_available") is True,"calibration_test_complete":lifecycle.get("terminal_state")=="test_evaluated" and lifecycle.get("test_open_count")==1,"paired_hardware_captures_complete":schedule.get("paired_trial_count")==8 and recorders.get("accepted_capture_count",0)>=8,"stop_braking_captures_complete":schedule.get("stop_trial_count")==9 and recorders.get("accepted_capture_count",0)>=17,"independent_recorders_verified":recorders.get("accepted_capture_count",0)==17 and recorders.get("all_calibrations_receipted") is True,"deployment_requested":False,"actuation_requested":False}
def build_independent_evidence_verdict(policy_path:Path,root:Path,output:Path)->dict[str,Any]:
 policy=validate_verdict_policy(load(policy_path),root);facts=current_facts(root);decision=evaluate_qualification(facts);verdict={"schema":"worldmodel.independent-evidence-verdict.v1","evaluator_id":policy["evaluator_id"],"gate_evidence_identities":policy["required_gate_evidence_identities"],"facts":facts,**decision,"qualified_scope":"not-qualified" if decision["verdict"] in {"reject","request_more_evidence"} else ("simulation-only" if decision["verdict"]=="qualify_simulation_only" else "hardware-review-recommended"),"fixture_evidence_only":True,"actual_external_evaluation_performed":False,"actual_training_executed":False,"actual_hardware_measurements_performed":False};verdict["qualification_verdict_id"]=hashlib.sha256(canonical(verdict)).hexdigest();key=Ed25519PrivateKey.from_private_bytes(EVALUATOR_SEED);public=key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"verdict.json").write_bytes(canonical(verdict));signature={"schema":"worldmodel.ed25519-independent-verdict-signature.v1","algorithm":"Ed25519","key_id":"round637-development-independent-evaluator-key","key_class":"development-fixture","production_trusted":False,"public_key_base64":base64.b64encode(public).decode(),"signed_file":"verdict.json","signed_file_sha256":sha(temp/"verdict.json"),"signature_base64":base64.b64encode(key.sign((temp/"verdict.json").read_bytes())).decode()};(temp/"signature.json").write_bytes(canonical(signature));manifest={"schema":"worldmodel.independent-evidence-verdict-manifest.v1","qualification_verdict_id":verdict["qualification_verdict_id"],"files":{name:sha(temp/name) for name in ("verdict.json","signature.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_independent_evidence_verdict(output,policy_path,root)
def inspect_independent_evidence_verdict(package:Path,policy_path:Path,root:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");verdict=load(package/"verdict.json");signature=load(package/"signature.json");names={"verdict.json","signature.json"};reject(manifest.get("schema")!="worldmodel.independent-evidence-verdict-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"independent verdict package receipt differs");scientific={k:v for k,v in verdict.items() if k!="qualification_verdict_id"};reject(verdict.get("qualification_verdict_id")!=hashlib.sha256(canonical(scientific)).hexdigest() or manifest.get("qualification_verdict_id")!=verdict.get("qualification_verdict_id"),"independent verdict identity differs");policy=validate_verdict_policy(load(policy_path),root);facts=current_facts(root);expected={"schema":"worldmodel.independent-evidence-verdict.v1","evaluator_id":policy["evaluator_id"],"gate_evidence_identities":policy["required_gate_evidence_identities"],"facts":facts,**evaluate_qualification(facts),"qualified_scope":"not-qualified","fixture_evidence_only":True,"actual_external_evaluation_performed":False,"actual_training_executed":False,"actual_hardware_measurements_performed":False};reject(scientific!=expected,"independent verdict recomputation differs");reject(verdict.get("verdict")!="request_more_evidence" or verdict.get("qualified_scope")!="not-qualified" or any(verdict.get(name) is not False for name in ("deployment_approved","actuation_authorized","hardware_dispatch_performed","physical_execution_authorized")),"independent verdict current disposition differs");expected_public=Ed25519PrivateKey.from_private_bytes(EVALUATOR_SEED).public_key().public_bytes(Encoding.Raw,PublicFormat.Raw);reject(signature.get("key_id")!="round637-development-independent-evaluator-key" or signature.get("key_class")!="development-fixture" or signature.get("production_trusted") is not False or signature.get("signed_file_sha256")!=sha(package/"verdict.json") or base64.b64decode(signature.get("public_key_base64",""))!=expected_public,"independent verdict signer differs")
 try:Ed25519PublicKey.from_public_bytes(expected_public).verify(base64.b64decode(signature["signature_base64"],validate=True),(package/"verdict.json").read_bytes())
 except Exception as exc:raise ContractValidationError("independent verdict signature is invalid") from exc
 return {"manifest":manifest,"verdict":verdict,"signature":signature}

__all__=["build_independent_evidence_verdict","current_facts","evaluate_qualification","inspect_independent_evidence_verdict","validate_verdict_policy"]

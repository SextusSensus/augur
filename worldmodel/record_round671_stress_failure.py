from __future__ import annotations
import hashlib,json
from pathlib import Path
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 output=ROOT/"data/round-671-stress-protected-evaluation.json"
 if output.exists():raise RuntimeError("a stress result already exists")
 policy=ROOT/"specs/round671_gate8_stress_protected_evaluation_policy.json";implementation=ROOT/"src/multitask_stress_evaluation.py";cli=ROOT/"evaluate_round671_stress.py";predecessor=json.loads((ROOT/"data/round-671-whole-embodiment-protected-evaluation-evidence.json").read_text())
 result={"schema":"worldmodel.round671.stress-protected-evaluation-failure.v1","round":671,"gate":8,"stage":"stress","status":"execution_failed_preserved_no_retry","accepted":False,"predecessor_whole_embodiment_evidence_identity":predecessor["evidence_identity"],"role":"stress","attempt_count":1,"retry_count":0,"role_open_count":1,"episode_count_committed":89,"example_count_committed":18994,"droid_target_accessed":True,"panda_target_accessed_for_commitment":True,"droid_metrics_completed_in_memory_but_not_emitted":True,"panda_metrics_completed":False,"accepted_metrics_emitted":False,"failure_type":"KeyError","failure_message":"target_commitment","failure_location":"src.multitask_within_domain_evaluation._panda","failure_cause":"stress policy binds the Panda source bytes and role but omits the target_commitment field required by the reused protected loader","repair_and_retry_forbidden":True,"raw_target_artifact_emitted":False,"decision_outcomes_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"policy_sha256":sha(policy),"executed_implementation_sha256":sha(implementation),"cli_sha256":sha(cli)};result["stress_failure_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

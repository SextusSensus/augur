from __future__ import annotations
import hashlib,json
from pathlib import Path
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def ref(path):return {"path":path,"sha256":sha(ROOT/path)}
def main():
 candidate=ref("specs/round674_gate3_development_calibration_candidate.json");custody=ref("data/round-674-evaluation-custody.json");evaluator=ref("src/round674_evaluator.py");implementation=ref("src/round674_development_calibration.py");static=ref("data/round-674-development-calibration-static-preflight-evidence.json")
 policy=json.loads((ROOT/candidate["path"]).read_text());preflight=json.loads((ROOT/static["path"]).read_text())
 if policy["calibration_execution_authorized"] or policy["development_calibration_open_count"] or policy["protected_target_open_count"]:raise ValueError("candidate open state differs")
 if preflight["status"]!="pass" or preflight["evidence_identity"]!="e01a0263f02ef52734bdfa54bf0d6f765010833132459b7ccb01832cbcde7772":raise ValueError("static preflight differs")
 output="data/round-674-development-calibration.json";registry="data/round674-development-calibration/authorization-consumed.json"
 if (ROOT/output).exists() or (ROOT/registry).exists():raise ValueError("calibration already consumed")
 result={"schema":"worldmodel.round674.development-calibration-authorization.v1","round":674,"gate":3,"candidate":candidate,"custody":custody,"evaluator":evaluator,"implementation":implementation,"static_preflight":{**static,"evidence_identity":preflight["evidence_identity"]},"output":output,"one_use_registry":registry,"calibration_role":"development_calibration","episode_count":63,"one_step_example_count":8691,"cell_count":30,"development_calibration_open_count":0,"protected_target_open_count":0,"retry_after_open_forbidden":True,"checkpoint_selection_allowed":False,"weights_modified":False,"raw_target_artifact_allowed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"progress_change_allowed":False,"status":"authorized-one-use-before-open"};result["authorization_id"]=hashlib.sha256(canonical(result)).hexdigest();out=ROOT/"data/round-674-development-calibration-authorization.json";out.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

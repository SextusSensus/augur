from __future__ import annotations
import hashlib,json
from pathlib import Path
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 path=ROOT/"specs/round672_gate6_development_training_authorization.json";raw=json.loads(path.read_text())
 if raw.get("schema")!="worldmodel.round672.development-training-authorization-candidate.v1" or raw.get("status")!="frozen-before-one-use-authorization":raise ValueError("authorization candidate differs")
 for key in ("predecessor","training_core","execution_source","runner_preflight_evidence","gate5_policy"):
  if sha(ROOT/raw[key]["path"])!=raw[key]["sha256"]:raise ValueError(f"{key} custody differs")
 pred=json.loads((ROOT/raw["predecessor"]["path"]).read_text())
 if pred.get("status")!="pass" or pred.get("evidence_identity")!=raw["predecessor"]["evidence_identity"]:raise ValueError("execution evidence differs")
 if sha(ROOT/raw["semantics_policy"])!=raw["semantics_policy_sha256"]:raise ValueError("semantics custody differs")
 if len(raw["runs"])!=11 or len({x["seed"] for x in raw["runs"].values()})!=11 or sum(x["steps"] for x in raw["runs"].values())!=raw["maximum_total_steps"]!=38000:raise ValueError("run inventory differs")
 outputs=[x["output"] for x in raw["runs"].values()]
 if len(set(outputs))!=11 or any((ROOT/x).exists() for x in outputs) or (ROOT/raw["central_one_use_registry"]).exists():raise ValueError("run output or consumption state differs")
 result={k:v for k,v in raw.items() if k not in {"schema","status"}};result={"schema":"worldmodel.round672.development-training-authorization.v1",**result,"training_allowed":True,"optimizer_steps_completed":0,"training_executed":False,"authorization_consumptions":0,"status":"authorized-one-use-before-step-one"};result["authorization_id"]=hashlib.sha256(canonical(result)).hexdigest();out=ROOT/"data/round-672-development-training-authorization.json";out.write_bytes(canonical(result));print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

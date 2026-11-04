from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.semantic_schemas import TaskContext
from src.semantic_world_model import SemanticWorldModel
from src.round680_decision_head import canonical_id

class FakeBackend:
 def __init__(self):self.calls=0
 def generate_json(self,system,user,schema):
  self.calls+=1
  if self.calls==1:return json.dumps({"task_id":"PegInsertionSide-v1","objective":"insert the peg carefully","target_object":"peg","risk_tolerance":0.1,"constraints":["avoid_collision","prefer_low_uncertainty"]})
  return json.dumps({"summary":"The physical model selected a simulation action.","selected_action_index":1,"risk_statement":"The reported risk is experimental and not a safety guarantee.","simulation_only":True})

def main()->None:
 root=Path(__file__).resolve().parent;z=np.load(root/"data/round741-fresh-evaluation-corpus/counterfactuals.npz");i=0;history=np.concatenate([z["state"][i].reshape(-1),z["edge_features"][i].reshape(-1),z["previous_action"][i]])[None].astype(np.float32);context=TaskContext(task_id="PegInsertionSide-v1",task_geometry=z["task_geometry"][i].tolist(),task_geometry_mask=z["task_geometry_mask"][i].tolist(),previous_action=z["previous_action"][i].tolist(),decision_index=0);backend=FakeBackend();result=SemanticWorldModel(backend,root).decide("Insert the peg carefully.",z["state"][i],history,z["candidate_actions"][i],context);bad_extra=bad_task=False
 try:TaskContext.model_validate({**context.model_dump(),"unexpected":1})
 except Exception:bad_extra=True
 class WrongTask(FakeBackend):
  def generate_json(self,system,user,schema):return json.dumps({"task_id":"PushCube-v1","objective":"push cube","target_object":"cube","risk_tolerance":0.1,"constraints":[]})
 try:SemanticWorldModel(WrongTask(),root).language.parse_goal("insert","PegInsertionSide-v1")
 except ValueError:bad_task=True
 checks={"intent_validated":result["intent"].task_id=="PegInsertionSide-v1","physical_action_unchanged":result["decision"].selected_index==1,"explanation_bound":result["explanation"].selected_action_index==result["decision"].selected_index,"two_language_calls":backend.calls==2,"extra_fields_rejected":bad_extra,"task_change_rejected":bad_task,"simulation_only":result["explanation"].simulation_only and result["decision"].diagnostics["hardware_execution_enabled"] is False};checks={k:bool(v) for k,v in checks.items()};e={"schema":"worldmodel.semantic-interface-verification.v1","status":"passed" if all(checks.values()) else "failed","checks_passed":sum(checks.values()),"checks_total":len(checks),"checks":checks,"language_model_action_authority":False,"physical_model_action_authority":True,"hardware_execution_enabled":False};e["evidence_id"]=canonical_id(e);out=root/"build-semantic-world-model";out.mkdir(exist_ok=True);(out/"verification.json").write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2));raise SystemExit(0 if all(checks.values()) else 1)
if __name__=="__main__":main()

from __future__ import annotations
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Mapping,Any
import numpy as np
from run_round740_catastrophic_tail_diagnostic import native_predictions
from select_round741_beta import predictions as tail_predictions
from src.round678_comparison_providers import ComparisonRequest,validate_request
from src.round678_fresh_simulator_collector import EDGE_INDEX,NODE_MASK,edge_features
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter

@dataclass(frozen=True)
class Decision:
 selected_index:int;selected_action:np.ndarray;predicted_successor:np.ndarray;expected_utility:float;uncertainty:float;regret_q90:float;catastrophic_probability:float;decision_source:str;diagnostics:dict[str,Any]

class PhysicalWorldModel:
 """Structured-state research runtime. It performs inference only and claims no execution authority."""
 def __init__(self,root:Path|str|None=None,*,enable_experimental_fallback:bool=True)->None:
  self.root=Path(root or Path(__file__).resolve().parents[1]);self.enable_experimental_fallback=enable_experimental_fallback;self.parent=json.loads((self.root/"build-round736-factorized-belief-value/training-result.json").read_text());self.tail=json.loads((self.root/"build-round741-distributional-tail/training-result.json").read_text());self.freeze=json.loads((self.root/"build-round741-distributional-tail/hybrid-freeze.json").read_text());self.adapter=FrozenRound676EnsembleAdapter(self.root)
 def decide(self,state:np.ndarray,history:np.ndarray,candidate_actions:np.ndarray,goal:Mapping[str,Any])->Decision:
  state=np.asarray(state,dtype=np.float32);history=np.asarray(history,dtype=np.float32);actions=np.asarray(candidate_actions,dtype=np.float32)
  if history.ndim!=2 or history.shape[1:]!=(204,) or not 1<=len(history)<=8 or not np.isfinite(history).all():raise ValueError("history must be finite [1..8,204]")
  geometry=np.asarray(goal["task_geometry"],dtype=np.float32);gmask=np.asarray(goal["task_geometry_mask"],dtype=np.bool_);previous=np.asarray(goal.get("previous_action",np.zeros(8)),dtype=np.float32);request=ComparisonRequest(state,NODE_MASK.copy(),EDGE_INDEX.copy(),edge_features(state),str(goal["task_id"]),0,previous,actions,geometry,gmask,int(goal.get("decision_index",len(history)-1)));validate_request(request)
  h=np.zeros((1,8,204),np.float32);h[0,:len(history)]=history;q=np.concatenate([actions,np.broadcast_to(np.concatenate([geometry,gmask.astype(np.float32)]),(8,12))],axis=1)[None];base=self.adapter.predict_members(request).mean(0).reshape(1,8,124);member,success,information,successors=native_predictions(self.root,{"history":h,"history_length":np.asarray([len(history)]),"query":q,"base_successor":base},self.parent["runs"]);features=np.concatenate([member.transpose(1,2,0),member.mean(0)[...,None],member.std(0)[...,None],q,successors.mean(0),successors.std(0)],axis=2).astype(np.float32);pred=tail_predictions(self.root,{"history":h,"history_length":np.asarray([len(history)]),"candidate_features":features},self.tail["runs"]);utility=pred["expected_utility"].mean(0)[0];regret=pred["regret_q90"].mean(0)[0];risk=pred["catastrophic_probability"].mean(0)[0];selected=int(np.argmax(utility));source="learned"
  threshold=float(self.freeze["chosen"]["risk_threshold"])
  if self.enable_experimental_fallback and risk[selected]>=threshold:selected=int(np.argmin(np.sum((actions-previous[None])**2,axis=1)));source="analytic_fallback"
  candidate_uncertainty=pred["expected_utility"][:,0].std(0)
  return Decision(selected,actions[selected].copy(),successors.mean(0)[0,selected].reshape(4,31),float(utility[selected]),float(candidate_uncertainty[selected]),float(regret[selected]),float(risk[selected]),source,{"experimental_simulation_enabled":True,"validated_simulation_autonomy":False,"hardware_execution_enabled":False,"execution_authorized":False,"learned_only_calibration_passed":False,"hybrid_calibration_passed":False,"predicted_success":float(success.mean(0)[0,selected]),"information_gain":float(information.mean(0)[0,selected]),"candidate_scores":utility.tolist(),"candidate_uncertainty":candidate_uncertainty.tolist(),"candidate_regret_q90":regret.tolist(),"candidate_catastrophic_probability":risk.tolist(),"checkpoint_result_ids":{"parent":self.parent["result_id"],"tail":self.tail["result_id"]}})

__all__=["PhysicalWorldModel","Decision"]

from __future__ import annotations
from pathlib import Path
import numpy as np
from .physical_world_model import PhysicalWorldModel
from .round721_expanded_contact_planner import Round721ExpandedContactPlanner

class SoftwareAutonomyScorer:
 """Experimental stateful scorer: learned reasoning with local planner fallback."""
 def __init__(self,root:Path):
  self.model=PhysicalWorldModel(root,enable_experimental_fallback=False);self.planner=Round721ExpandedContactPlanner(root);self.history_by_step:dict[int,np.ndarray]={};self.decision_cache:dict[int,tuple[np.ndarray,dict]]={};self.threshold=float(self.model.freeze["chosen"]["risk_threshold"]);self.fallback_count=0;self.learned_count=0
 def score(self,request):
  step=int(request.decision_index);row=np.concatenate([request.state.reshape(-1),request.edge_features.reshape(-1),request.previous_action]).astype(np.float32)
  if step in self.decision_cache:
   original,cached=self.decision_cache[step];mapping=[]
   for action in request.candidate_actions:
    matches=np.flatnonzero(np.all(original==action,axis=1))
    if len(matches)!=1:raise ValueError("candidate set differs within a decision")
    mapping.append(int(matches[0]))
   mapping=np.asarray(mapping);inverse={old:new for new,old in enumerate(mapping.tolist())};return {**cached,"selected_index":inverse[cached["selected_index"]],"scores":cached["scores"][mapping],"mean_scores":cached["mean_scores"][mapping],"uncertainty":cached["uncertainty"][mapping],"candidate_catastrophic_probability":cached["candidate_catastrophic_probability"][mapping]}
  if step not in self.history_by_step:
   prior_steps=[i for i in self.history_by_step if i<step];prior=self.history_by_step[max(prior_steps)] if prior_steps else np.empty((0,204),np.float32);self.history_by_step[step]=np.concatenate([prior,row[None]],axis=0)[-8:]
  goal={"task_id":request.task_id,"task_geometry":request.task_geometry,"task_geometry_mask":request.task_geometry_mask,"previous_action":request.previous_action,"decision_index":step};decision=self.model.decide(request.state,self.history_by_step[step],request.candidate_actions,goal);planner=self.planner.score(request);risk=np.asarray(decision.diagnostics["candidate_catastrophic_probability"]);learned_scores=np.asarray(decision.diagnostics["candidate_scores"]);learned_index=int(np.argmax(learned_scores));fallback=bool(risk[learned_index]>=self.threshold)
  if fallback:scores=np.asarray(planner["scores"],dtype=np.float64);selected=int(planner["selected_index"]);source="local_planner_fallback";self.fallback_count+=1
  else:scores=learned_scores.astype(np.float64);selected=learned_index;source="learned_world_model";self.learned_count+=1
  result={"selected_index":selected,"scores":scores,"mean_scores":learned_scores.astype(np.float64),"uncertainty":np.asarray(decision.diagnostics["candidate_uncertainty"],dtype=np.float64),"predicted_successor":decision.predicted_successor if selected==decision.selected_index else self.model.adapter.predict_members(request).mean(0)[selected],"decision_source":source,"fallback_used":fallback,"candidate_catastrophic_probability":risk};self.decision_cache[step]=(request.candidate_actions.copy(),result);return result

__all__=["SoftwareAutonomyScorer"]

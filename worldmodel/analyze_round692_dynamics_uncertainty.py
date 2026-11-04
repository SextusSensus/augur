from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id
def main()->None:
 root=Path(__file__).resolve().parent;report=json.loads((root/"build-round692-direct-planner-development/development-campaign.json").read_text());rows=[{**x,"task":e["task"]} for e in report["episodes"] for x in e["trace"]];grid=(0.,.1,.25,.5,1.,2.,4.);sweep={}
 for penalty in grid:
  regrets=[];advantages=[];per={}
  for row in rows:
   score=np.asarray(row["candidate_scores"])-penalty*np.asarray(row["candidate_uncertainty"]);truth=np.asarray(row["true_candidate_utilities"]);selected=int(np.argmax(score));regrets.append(float(truth.max()-truth[selected]));advantages.append(float(truth[selected]-truth.mean()))
  for task in ("PickCube-v1","PushCube-v1","PegInsertionSide-v1"):
   task_rows=[row for row in rows if row["task"]==task];rr=[]
   for row in task_rows:
    selected=int(np.argmax(np.asarray(row["candidate_scores"])-penalty*np.asarray(row["candidate_uncertainty"])));truth=np.asarray(row["true_candidate_utilities"]);rr.append(float(truth.max()-truth[selected]))
   per[task]={"epsilon_optimal_rate":float(np.mean(np.asarray(rr)<=.005)),"mean_regret":float(np.mean(rr))}
  sweep[str(penalty)]={"epsilon_optimal_rate":float(np.mean(np.asarray(regrets)<=.005)),"mean_regret":float(np.mean(regrets)),"mean_advantage":float(np.mean(advantages)),"per_task":per}
 selected_uncertainty=np.asarray([row["candidate_uncertainty"][row["selected_candidate_index"]] for row in rows]);observed_regret=np.asarray([row["selected_oracle_regret"] for row in rows]);correlation=float(np.corrcoef(selected_uncertainty,observed_regret)[0,1]) if np.std(selected_uncertainty)>0 else None;best=max(grid,key=lambda p:(sweep[str(p)]["epsilon_optimal_rate"],-sweep[str(p)]["mean_regret"]));e={"schema":"worldmodel.round692.dynamics-uncertainty-analysis.v1","round":692,"status":"analysis_only_complete","source_report_id":report["report_id"],"selected_uncertainty_regret_correlation":correlation,"fixed_state_penalty_sweep":sweep,"best_fixed_state_penalty":best,"claim_boundary":"rejected development states used for diagnosis only; no acceptance or training claim","round684_seeds_opened":False};e["evidence_id"]=canonical_id(e);out=root/"build-round692-direct-planner-development/uncertainty-analysis.json";out.write_text(json.dumps(e,indent=2)+"\n");print(json.dumps(e,indent=2))
if __name__=="__main__":main()

from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id

def main()->None:
 root=Path(__file__).resolve().parent;r=json.loads((root/"build-software-autonomy-audit/report.json").read_text());rows=[]
 for ep in r["episodes"]:
  for x in ep["trace"]:
   learned=np.asarray(x["candidate_mean_scores"]);used=np.asarray(x["candidate_scores"]);source="learned_world_model" if np.array_equal(learned,used) else "local_planner_fallback";order=np.sort(used);rows.append({"seed":ep["seed"],"step":x["step"],"source":source,"regret":x["selected_oracle_regret"],"score_margin":float(order[-1]-order[-2]),"selected":x["selected_candidate_index"],"oracle":x["oracle_candidate_index"]})
 cat=[x for x in rows if x["regret"]>.1];eps=[x for x in rows if x["regret"]>.01];by={s:{"decision_count":sum(x["source"]==s for x in rows),"epsilon_failure_count":sum(x["source"]==s and x["regret"]>.01 for x in rows),"catastrophic_count":sum(x["source"]==s and x["regret"]>.1 for x in rows),"mean_regret":float(np.mean([x["regret"] for x in rows if x["source"]==s]))} for s in ("learned_world_model","local_planner_fallback")};out={"schema":"worldmodel.experimental-software-autonomy-failure-analysis.v1","status":"complete","decision_count":len(rows),"epsilon_failure_count":len(eps),"catastrophic_count":len(cat),"routing_metrics":by,"catastrophic_cases":cat,"repair_target":"action ranking and fallback routing; physical transition model is retained","hardware_execution_enabled":False};out["analysis_id"]=canonical_id(out);(root/"build-software-autonomy-audit/failure-analysis.json").write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out,indent=2))
if __name__=="__main__":main()

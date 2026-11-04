"""Propagate calibrated sensor uncertainty into causal-persistence binning."""
from __future__ import annotations
import hashlib,json,math
from typing import Mapping
from .causal_abstraction_calibration import validate_data,validate_policy
from .contracts import ContractValidationError
from .empirical_causal_scales import validate_estimator
from .sealed_evaluation import canonical
SCHEMA="worldmodel-uncertain-causal-persistence/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def _bin(v,w):return int(math.copysign(math.floor(abs(v)/w+.5+1e-12),v))
def analyze(derived,estimator,policy,uncertainty):
 d=validate_data(derived,derived.get("split"));e=validate_estimator(estimator);p=validate_policy(policy)
 if not isinstance(uncertainty,Mapping) or set(uncertainty)!={"position_uncertainty_m","velocity_uncertainty_m_s"} or any(not isinstance(uncertainty[k],(int,float)) or isinstance(uncertainty[k],bool) or not math.isfinite(uncertainty[k]) or uncertainty[k]<=0 for k in uncertainty):raise ContractValidationError("calibration uncertainty invalid")
 bound=2*uncertainty["position_uncertainty_m"]/e["position_scale_m"]+2*uncertainty["velocity_uncertainty_m_s"]/e["velocity_scale_m_s"];width=p["thresholds"]["persistence_resolution"];rows=[]
 for task in d["tasks"]:
  for b in task["branches"]:
   lo=max(0,b["causal_persistence"]-bound);hi=b["causal_persistence"]+bound;lb=_bin(lo,width);hb=_bin(hi,width);risk=b["risk"]>=p["thresholds"]["risk_retention_threshold"] or b["irreversible"];stable=lb==hb and not risk;rows.append({"task_id":task["task_id"],"branch_id":b["branch_id"],"persistence_estimate":b["causal_persistence"],"persistence_interval":[lo,hi],"lower_bin":lb,"upper_bin":hb,"bin_stable":lb==hb,"risk_or_irreversibility_retained":risk,"disposition":"merge_eligible" if stable else "retain_distinct"})
 report={"schema_version":SCHEMA,"derived_split":d["split"],"estimator_id":e["estimator_id"],"policy_id":p["policy_id"],"uncertainty":dict(uncertainty),"persistence_error_bound":bound,"branches":rows,"summary":{"branches":len(rows),"merge_eligible":sum(x["disposition"]=="merge_eligible" for x in rows),"retained_distinct":sum(x["disposition"]=="retain_distinct" for x in rows),"bin_boundary_crossings":sum(not x["bin_stable"] for x in rows),"risk_retained":sum(x["risk_or_irreversibility_retained"] for x in rows)},"authority":{"intervals_conservative_under_declared_bounds":True,"physical_uncertainty_validated":False,"command_executed":False,"simulation_eligible":False,"hardware_approved":False}};report["report_id"]=_id(report,"report_id");return report
__all__=["SCHEMA","analyze"]

"""Label-free convergence-regime dispatch for sparse contact forecasts."""
from __future__ import annotations
import math
import numpy as np
from .condition_supported_forecast import KEYS,condition_signature
from .contracts import ContractValidationError
from .residual_progress_forecast import solve_with_early_forecast

REGIMES=("low_degree","cyclic_compliant","cyclic_near_rigid")
def fit_regime_policy(records,margin=.1,slack=.1,pilot_sweeps=20,coupling_split="largest_gap"):
 if len(records)<6 or margin<0 or slack<0 or pilot_sweeps<2:raise ContractValidationError("regime calibration policy differs")
 signatures=[x["signature"]for x in records]
 upper={key:float(max(s[key]for s in signatures)*(1+margin))for key in KEYS}
 degrees=sorted(set(int(s["maximum_graph_degree"])for s in signatures))
 if len(degrees)<2:raise ContractValidationError("degree regimes are not separated")
 gaps=[degrees[i+1]-degrees[i]for i in range(len(degrees)-1)];index=int(np.argmax(gaps));degree_threshold=(degrees[index]+degrees[index+1])/2
 cyclic=sorted(s["maximum_normalized_coupling"]for s in signatures if s["maximum_graph_degree"]>degree_threshold)
 if len(cyclic)<4:raise ContractValidationError("cyclic regimes lack support")
 if coupling_split=="largest_gap":ci=int(np.argmax(np.diff(cyclic)))
 elif coupling_split=="two_cluster_sse":
  candidates=[]
  for split in range(2,len(cyclic)-1):
   left=np.asarray(cyclic[:split]);right=np.asarray(cyclic[split:]);score=float(np.sum((left-left.mean())**2)+np.sum((right-right.mean())**2));candidates.append((score,split-1))
  ci=min(candidates)[1]
 else:raise ContractValidationError("cyclic split policy differs")
 if cyclic[ci+1]<=cyclic[ci]:raise ContractValidationError("cyclic coupling regimes are not separated")
 coupling_threshold=float((cyclic[ci]+cyclic[ci+1])/2)
 base={"upper_support":upper,"degree_threshold":degree_threshold,"coupling_threshold":coupling_threshold}
 grouped={name:[]for name in REGIMES}
 for record in records:
  regime=dispatch_regime(record["signature"],base,check_support=False);raw=record["raw_forecast_sweeps"];actual=record["actual_sweeps"]
  if raw is None or raw<=pilot_sweeps or actual<0:raise ContractValidationError("regime work record differs")
  grouped[regime].append(max(0.,(actual-pilot_sweeps)/(raw-pilot_sweeps)))
 if any(not values for values in grouped.values()):raise ContractValidationError("regime calibration is empty")
 base["safety_factors"]={key:max(1.,(1+slack)*max(values))for key,values in grouped.items()};return base
def dispatch_regime(signature,policy,check_support=True):
 required={"upper_support","degree_threshold","coupling_threshold"}
 if not required.issubset(policy)or set(policy["upper_support"])!=set(KEYS):raise ContractValidationError("regime policy schema differs")
 for key in KEYS:
  if not np.isfinite(policy["upper_support"][key])or policy["upper_support"][key]<0:raise ContractValidationError("regime support differs")
  if check_support and signature[key]>policy["upper_support"][key]:return None
 if signature["maximum_graph_degree"]<=policy["degree_threshold"]:return"low_degree"
 return"cyclic_compliant"if signature["maximum_normalized_coupling"]<=policy["coupling_threshold"]else"cyclic_near_rigid"
def solve_with_regime_forecast(row_ptr,column_indices,values,b,term_budget,pilot_sweeps,omega,policy,tolerance=1e-10):
 signature=condition_signature(row_ptr,column_indices,values);regime=dispatch_regime(signature,policy);authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if regime is None:return{"schema_version":"worldmodel-regime-contact-forecast/1.0","status":"abstained_unsupported_condition","impulses":None,"dual":None,"terms_used":0,"term_budget":term_budget,"condition_signature":signature,"forecast_regime":None,"authority":authority}
 factors=policy.get("safety_factors",{})
 if set(factors)!=set(REGIMES)or any(not np.isfinite(x)or x<1 for x in factors.values()):raise ContractValidationError("regime safety factors differ")
 result=solve_with_early_forecast(row_ptr,column_indices,values,b,term_budget,pilot_sweeps,omega,factors[regime],tolerance);result["schema_version"]="worldmodel-regime-contact-forecast/1.0";result["condition_signature"]=signature;result["forecast_regime"]=regime;return result
__all__=["REGIMES","fit_regime_policy","dispatch_regime","solve_with_regime_forecast"]

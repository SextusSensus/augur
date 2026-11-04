"""Observable CSR condition support around residual-progress forecasting."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .residual_progress_forecast import solve_with_early_forecast

KEYS=("maximum_normalized_coupling","diagonal_spread","maximum_graph_degree")
def condition_signature(row_ptr,column_indices,values):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float)
 if r.ndim!=1 or c.ndim!=1 or v.ndim!=1 or len(r)<2 or r[0]!=0 or r[-1]!=len(c)or len(c)!=len(v)or not np.isfinite(v).all():raise ContractValidationError("condition signature CSR differs")
 n=len(r)-1;diagonal=np.zeros(n);coupling=np.zeros(n);degree=np.zeros(n,int)
 for i in range(n):
  cols=c[r[i]:r[i+1]];vals=v[r[i]:r[i+1]]
  if np.any(cols<0)or np.any(cols>=n):raise ContractValidationError("condition signature column differs")
  hits=np.flatnonzero(cols==i)
  if len(hits)!=1:raise ContractValidationError("condition signature diagonal differs")
  diagonal[i]=vals[hits[0]];mask=cols!=i;coupling[i]=np.sum(np.abs(vals[mask]));degree[i]=np.count_nonzero(mask)
 if np.any(diagonal<=0):raise ContractValidationError("condition signature diagonal is nonpositive")
 return{"maximum_normalized_coupling":float(np.max(coupling/diagonal)),"diagonal_spread":float(np.max(diagonal)/np.min(diagonal)),"maximum_graph_degree":int(np.max(degree))}
def fit_support_envelope(signatures,margin=.1):
 if not signatures or not np.isfinite(margin)or margin<0:raise ContractValidationError("condition support fit policy differs")
 envelope={}
 for key in KEYS:
  values=np.asarray([x[key]for x in signatures],float)
  if not np.isfinite(values).all()or np.any(values<0):raise ContractValidationError("condition support signature differs")
  low=max(0.,float(np.min(values))*(1-margin));high=float(np.max(values))*(1+margin)
  envelope[key]={"minimum":low,"maximum":high}
 return envelope
def signature_supported(signature,envelope):
 if set(signature)!=set(KEYS)or set(envelope)!=set(KEYS):raise ContractValidationError("condition support schema differs")
 for key in KEYS:
  bounds=envelope[key]
  if set(bounds)!={"minimum","maximum"}or not np.isfinite(bounds["minimum"])or not np.isfinite(bounds["maximum"])or bounds["minimum"]<0 or bounds["maximum"]<bounds["minimum"]:raise ContractValidationError("condition support envelope differs")
  if not bounds["minimum"]<=signature[key]<=bounds["maximum"]:return False
 return True
def solve_with_condition_support(row_ptr,column_indices,values,b,term_budget,pilot_sweeps,omega,safety_factor,envelope,tolerance=1e-10):
 signature=condition_signature(row_ptr,column_indices,values);supported=signature_supported(signature,envelope);authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if not supported:return{"schema_version":"worldmodel-condition-supported-forecast/1.0","status":"abstained_unsupported_condition","impulses":None,"dual":None,"terms_used":0,"term_budget":term_budget,"condition_signature":signature,"condition_supported":False,"authority":authority}
 result=solve_with_early_forecast(row_ptr,column_indices,values,b,term_budget,pilot_sweeps,omega,safety_factor,tolerance)
 result["schema_version"]="worldmodel-condition-supported-forecast/1.0";result["condition_signature"]=signature;result["condition_supported"]=True;return result
__all__=["condition_signature","fit_support_envelope","signature_supported","solve_with_condition_support"]

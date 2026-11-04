"""Covariance and temporal-correlation-aware persistence uncertainty."""
from __future__ import annotations
import hashlib,json,math
from typing import Mapping
from .contracts import ContractValidationError
from .sealed_evaluation import canonical
MODEL="worldmodel-covariance-persistence-model/1.0";REPORT="worldmodel-covariance-persistence-coverage/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def _finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _vec(x):return isinstance(x,list) and len(x)==4 and all(_finite(v) for v in x)
def _psd(a,tol=1e-12):
 l=[[0.0]*4 for _ in range(4)]
 for i in range(4):
  for j in range(i+1):
   s=a[i][j]-sum(l[i][k]*l[j][k] for k in range(j))
   if i==j:
    if s < -tol:return False
    l[i][j]=math.sqrt(max(0,s))
   elif l[j][j]>tol:l[i][j]=s/l[j][j]
   elif abs(s)>tol:return False
 return True
def fit(residuals):
 if not isinstance(residuals,list) or len(residuals)<20 or not all(_vec(x) for x in residuals):raise ContractValidationError("calibration residuals invalid")
 n=len(residuals);mean=[sum(x[i] for x in residuals)/n for i in range(4)];cov=[[sum((x[i]-mean[i])*(x[j]-mean[j]) for x in residuals)/(n-1) for j in range(4)] for i in range(4)]
 rhos=[]
 for i in range(4):
  den=sum((x[i]-mean[i])**2 for x in residuals);num=sum((residuals[k][i]-mean[i])*(residuals[k-1][i]-mean[i]) for k in range(1,n));rhos.append(num/den if den else 0)
 rho=max(0,min(.95,sum(rhos)/4));inflation=math.sqrt(1+2*rho/(1-rho));model={"schema_version":MODEL,"dimensions":["position_x_m","position_y_m","velocity_x_m_s","velocity_y_m_s"],"mean":mean,"covariance":cov,"lag1_correlation":rho,"temporal_inflation":inflation,"quantile":1.6448536269514722,"calibration_records":n,"authority":{"analytical_residuals_only":True,"physical_coverage_validated":False,"simulation_eligible":False,"hardware_approved":False}};model["model_id"]=_id(model,"model_id");return model
def validate_model(m):
 if not isinstance(m,Mapping) or m.get("schema_version")!=MODEL or m.get("model_id")!=_id(m,"model_id") or not isinstance(m.get("covariance"),list) or len(m["covariance"])!=4 or any(not _vec(x) for x in m["covariance"]) or any(abs(m["covariance"][i][j]-m["covariance"][j][i])>1e-12 for i in range(4) for j in range(4)) or not _psd(m["covariance"]):raise ContractValidationError("covariance model invalid")
 return json.loads(json.dumps(m))
def bound(model,gradient,diagonal=False):
 m=validate_model(model)
 if not _vec(gradient):raise ContractValidationError("persistence gradient invalid")
 c=m["covariance"];variance=2*sum(gradient[i]*gradient[j]*c[i][j] for i in range(4) for j in range(4) if not diagonal or i==j)
 if variance < -1e-12:raise ContractValidationError("propagated variance is negative")
 return m["quantile"]*m["temporal_inflation"]*math.sqrt(max(0,variance))
def evaluate(model,cases):
 if not isinstance(cases,list) or not cases:raise ContractValidationError("heldout cases empty")
 rows=[]
 for i,c in enumerate(cases):
  if not isinstance(c,Mapping) or set(c)!={"case_id","gradient","realized_error"} or not _vec(c["gradient"]) or not _finite(c["realized_error"]):raise ContractValidationError("heldout case invalid")
  full=bound(model,c["gradient"]);diag=bound(model,c["gradient"],True);rows.append({"case_id":c["case_id"],"absolute_error":abs(c["realized_error"]),"covariance_bound":full,"diagonal_bound":diag,"covariance_covered":abs(c["realized_error"])<=full,"diagonal_covered":abs(c["realized_error"])<=diag})
 report={"schema_version":REPORT,"model_id":model["model_id"],"cases":rows,"coverage":{"covariance":sum(x["covariance_covered"] for x in rows)/len(rows),"diagonal":sum(x["diagonal_covered"] for x in rows)/len(rows),"nominal":.9},"authority":{"analytical_coverage_only":True,"physical_coverage_validated":False,"command_executed":False,"hardware_approved":False}};report["report_id"]=_id(report,"report_id");return report
__all__=["bound","evaluate","fit","validate_model"]

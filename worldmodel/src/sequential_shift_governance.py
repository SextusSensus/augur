"""Alpha-spending online monitoring and fail-closed delayed-label governance."""
from __future__ import annotations
import hashlib,json,math
from typing import Mapping
from .contracts import ContractValidationError
from .label_free_shift_monitor import _ks,_scores,validate as validate_reference
from .regime_conditional_covariance import REGIMES
from .sealed_evaluation import canonical
SCHEMA="worldmodel-sequential-shift-state/1.0"
def _id(x,key):return hashlib.sha256(canonical({k:v for k,v in x.items() if k!=key})).hexdigest()[:16]
def initialize(reference_id,calibrator_id):
 s={"schema_version":SCHEMA,"reference_id":reference_id,"calibrator_id":calibrator_id,"window_count":0,"familywise_alpha_spent":0.0,"status":"active","events":[]};s["state_id"]=_id(s,"state_id");return s
def validate_state(s):
 if not isinstance(s,Mapping) or set(s)!={"schema_version","reference_id","calibrator_id","window_count","familywise_alpha_spent","status","events","state_id"} or s["schema_version"]!=SCHEMA or s["state_id"]!=_id(s,"state_id") or s["status"] not in ("active","suspended") or not isinstance(s["window_count"],int) or s["window_count"]<0 or not 0<=s["familywise_alpha_spent"]<=.05+1e-12:raise ContractValidationError("sequential shift state invalid")
 return json.loads(json.dumps(s))
def monitor_window(reference,state,records):
 p=validate_reference(reference);s=validate_state(state)
 if s["status"]!="active":raise ContractValidationError("calibration authority is suspended")
 if s["reference_id"]!=p["reference_id"]:raise ContractValidationError("reference binding differs")
 scores=_scores(records);t=s["window_count"]+1;family_alpha=.05/(t*(t+1));per=family_alpha/5;rows={};shifted=[]
 for r in REGIMES:
  a=p["regimes"][r];b=sorted(scores[r]);d=_ks(a,b);threshold=math.sqrt(-.5*math.log(per/2))*math.sqrt((len(a)+len(b))/(len(a)*len(b)));flag=d>threshold;rows[r]={"ks_statistic":d,"threshold":threshold,"shift_detected":flag};shifted.extend([r] if flag else [])
 event={"event":"online_window","window":t,"family_alpha":family_alpha,"per_regime_alpha":per,"shifted_regimes":shifted,"disposition":"suspend" if shifted else "continue"};event["event_id"]=_id(event,"event_id");out={**s,"window_count":t,"familywise_alpha_spent":s["familywise_alpha_spent"]+family_alpha,"status":"suspended" if shifted else "active","events":s["events"]+[event]};out["state_id"]=_id(out,"state_id");return out,rows
def apply_delayed_audit(state,audit_report_id,disposition,maximum_ece):
 s=validate_state(state)
 if not isinstance(audit_report_id,str) or len(audit_report_id)!=16 or any(c not in "0123456789abcdef" for c in audit_report_id) or disposition not in ("report","abstain_calibration_shift") or not isinstance(maximum_ece,(int,float)) or not math.isfinite(maximum_ece) or maximum_ece<0:raise ContractValidationError("delayed audit invalid")
 failed=disposition!="report";event={"event":"delayed_label_audit","audit_report_id":audit_report_id,"maximum_ece":maximum_ece,"disposition":"suspend" if failed else "continue"};event["event_id"]=_id(event,"event_id");out={**s,"status":"suspended" if failed or s["status"]=="suspended" else "active","events":s["events"]+[event]};out["state_id"]=_id(out,"state_id");return out
def resume(*_):raise ContractValidationError("automatic resume forbidden; issue a new validated calibration artifact")
__all__=["apply_delayed_audit","initialize","monitor_window","resume","validate_state"]

"""Round 188 sequential alpha-spending and governance Gauntlet."""
import copy,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.label_free_shift_monitor import fit_reference
from src.regime_conditional_covariance import REGIMES
from src.sealed_evaluation import canonical
from src.sequential_shift_governance import apply_delayed_audit,initialize,monitor_window,resume,validate_state
def records(n,shift=0):return [{"scores":{r:min(.999,max(.001,((i*7+ri*11)%100)/100+shift)) for ri,r in enumerate(REGIMES)}} for i in range(n)]
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 reference=fit_reference(records(5000));state=initialize(reference["reference_id"],"a"*16);null_false=0
 for _ in range(20):
  state,rows=monitor_window(reference,state,records(1000));null_false+=sum(x["shift_detected"] for x in rows.values())
 g=[];g.append(("telescoping_alpha_spending",abs(state["familywise_alpha_spent"]-.05*(1-1/21))<1e-15 and state["familywise_alpha_spent"]<.05))
 g.append(("twenty_null_windows_remain_active",state["status"]=="active" and null_false==0 and state["window_count"]==20))
 shifted,_=monitor_window(reference,state,records(1000,.7));g.append(("online_shift_suspends",shifted["status"]=="suspended" and shifted["events"][-1]["disposition"]=="suspend"))
 g.append(("suspended_monitor_refuses_more_windows",reject(lambda:monitor_window(reference,shifted,records(1000)))))
 clean=initialize(reference["reference_id"],"a"*16);passed=apply_delayed_audit(clean,"b"*16,"report",.01);failed=apply_delayed_audit(passed,"c"*16,"abstain_calibration_shift",.6);g.append(("delayed_concept_failure_suspends",passed["status"]=="active" and failed["status"]=="suspended"))
 g.append(("no_automatic_resume",reject(lambda:resume(failed))))
 event=shifted["events"][-1];g.append(("event_and_state_content_identity",len(event["event_id"])==16 and validate_state(shifted)==shifted))
 tampered=copy.deepcopy(shifted);tampered["familywise_alpha_spent"]=0;g.append(("state_tampering_refused",reject(lambda:validate_state(tampered))))
 g.append(("invalid_delayed_audit_refused",reject(lambda:apply_delayed_audit(clean,"bad","report",0)) and reject(lambda:apply_delayed_audit(clean,"d"*16,"unknown",0))))
 g.append(("governance_never_grants_execution",all("execute" not in json.dumps(e) and "hardware" not in json.dumps(e) for e in shifted["events"])))
 ev={"round":188,"title":"Sequential shift governance","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"null_windows":20,"null_false_regime_rejections":null_false,"familywise_alpha_spent":state["familywise_alpha_spent"],"online_shift_status":shifted["status"],"delayed_concept_shift_status":failed["status"],"automatic_resume":False,"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Telescoping lifetime alpha spending, repeated-null monitoring, online and delayed-label suspension, immutable event identities, and no automatic resume.","not_demonstrated":"Anytime-valid adaptive windows, physical score streams, operational incident response, approved recalibration, or deployment authority."}}
 (ROOT/"data"/"round-188-sequential-shift-governance.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

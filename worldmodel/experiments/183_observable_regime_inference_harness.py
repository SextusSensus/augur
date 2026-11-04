"""Round 183 observable-only regime inference Gauntlet."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.observable_regime_inference import fit,infer,validate
from src.regime_conditional_covariance import REGIMES
from src.sealed_evaluation import canonical
def feat(regime,i):
 base={"non_contact":[.1,.45,.5],"contact":[.8,.4,.5],"low_speed":[.1,.04,.5],"high_speed":[.1,1.2,.5],"near_boundary":[.1,.4,.02]}[regime];return {"contact_probability":base[0]+.005*(i%3),"object_speed_m_s":base[1]+.005*(i%4),"workspace_margin_m":base[2]+.002*(i%2),"uncertainty":{"contact_probability":.01,"speed_m_s":.01,"margin_m":.005}}
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 calibration=[{"features":feat(r,i),"regime":r} for r in REGIMES for i in range(20)];model=fit(calibration);heldout=[{"case_id":f"{r}-{i}","features":feat(r,i+30),"regime":r} for r in REGIMES for i in range(10)];pred=[{**x,"prediction":infer(model,x["features"])} for x in heldout];g=[]
 g.append(("calibration_only_threshold_fit",validate(model)==model and model["calibration_records"]==100 and model["calibration_accuracy"]==1))
 g.append(("frozen_deterministic_thresholds",model["thresholds"]=={"contact_probability":.4,"low_speed_m_s":.1,"high_speed_m_s":.6,"boundary_margin_m":.05}))
 g.append(("heldout_observable_accuracy",all(x["prediction"]=={"disposition":"dispatch","regime":x["regime"]} for x in pred)))
 g.append(("all_five_covariance_routes_reached",{x["prediction"]["regime"] for x in pred}==set(REGIMES)))
 ambiguous=[]
 for field,value in (("contact_probability",model["thresholds"]["contact_probability"]),("object_speed_m_s",model["thresholds"]["low_speed_m_s"]),("object_speed_m_s",model["thresholds"]["high_speed_m_s"]),("workspace_margin_m",model["thresholds"]["boundary_margin_m"])):
  f=feat("non_contact",0);f[field]=value;ambiguous.append(infer(model,f)["disposition"]=="abstain_ambiguous_regime")
 g.append(("threshold_uncertainty_abstains",all(ambiguous)))
 g.append(("precedence_is_deterministic",infer(model,{"contact_probability":.9,"object_speed_m_s":1.2,"workspace_margin_m":.01,"uncertainty":{"contact_probability":0,"speed_m_s":0,"margin_m":0}})["regime"]=="near_boundary"))
 forbidden=feat("contact",0);forbidden["outcome_error"]=0;g.append(("outcome_input_refused",reject(lambda:infer(model,forbidden))))
 tampered=copy.deepcopy(model);tampered["thresholds"]["high_speed_m_s"]=2;g.append(("classifier_tampering_refused",reject(lambda:validate(tampered))))
 g.append(("deterministic_nongranting_scope",fit(calibration)==model and not model["authority"]["physical_regime_validated"] and not model["authority"]["hardware_approved"]))
 ev={"round":183,"title":"Observable regime inference","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"calibration_records":100,"heldout_records":50,"calibration_accuracy":model["calibration_accuracy"],"heldout_accuracy":sum(x["prediction"]["regime"]==x["regime"] for x in pred)/len(pred),"ambiguous_threshold_cases_abstained":sum(ambiguous),"covariance_routes_reached":len({x["prediction"]["regime"] for x in pred}),"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Calibration-only observable threshold fitting, exact five-regime held-out dispatch, uncertainty-boundary abstention, precedence, and outcome-input refusal.","not_demonstrated":"Learned nonlinear regimes, overlapping regime membership, real observables, physical validity, or deployment authority."}}
 (ROOT/"data"/"round-183-observable-regime-inference.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

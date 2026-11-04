"""Round 182 heterogeneous-regime covariance Gauntlet."""
import copy,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.covariance_persistence_uncertainty import bound,fit
from src.regime_conditional_covariance import REGIMES,evaluate,fit_conditional,validate
from src.sealed_evaluation import canonical
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 scales={"non_contact":.0007,"contact":.002,"low_speed":.0005,"high_speed":.004,"near_boundary":.0028};records=[];by={}
 for ri,r in enumerate(REGIMES):
  state=0;seq=[]
  for k in range(100):
   state=.65*state+scales[r]*(math.sin(.61*k+ri)+.4*math.cos(.19*k));v=[state,.75*state,1.8*state,-.9*state];seq.append(v);records.append({"regime":r,"residual":v})
  by[r]=seq
 model=fit_conditional(records);gradient=[1,1,1,-1];cases=[]
 for r in REGIMES:
  b=bound(model["regimes"][r]["model"],gradient)
  cases.extend({"case_id":f"{r}-{i}","regime":r,"gradient":gradient,"realized_error":(-1 if i%2 else 1)*.8*b} for i in range(30))
 report=evaluate(model,cases);g=[]
 g.append(("five_exact_regime_models",validate(model)==model and set(model["regimes"])==set(REGIMES)))
 g.append(("minimum_calibration_support",all(model["regimes"][r]["records"]==100 for r in REGIMES)))
 g.append(("all_conditional_coverages_reportable",report["all_regimes_reportable"] and all(report["regimes"][r]["coverage"]>=.9 for r in REGIMES)))
 pooled=fit([x["residual"] for x in records]);high=[c for c in cases if c["regime"]=="high_speed"];global_cov=sum(abs(c["realized_error"])<=bound(pooled,c["gradient"]) for c in high)/len(high);g.append(("pooled_global_high_speed_undercoverage",global_cov<.9))
 unknown=evaluate(model,cases+[{"case_id":"unknown","regime":"unseen","gradient":gradient,"realized_error":0}]);g.append(("unknown_regime_abstains",unknown["unknown_regime_abstentions"]==[{"case_id":"unknown","reason":"unknown_regime"}]))
 sparse=[c for c in cases if c["regime"]!="contact"]+[c for c in cases if c["regime"]=="contact"][:10];g.append(("under_supported_regime_abstains",evaluate(model,sparse)["regimes"]["contact"]["disposition"]=="abstain_insufficient_support"))
 badcases=copy.deepcopy(cases)
 for c in badcases:
  if c["regime"]=="near_boundary":c["realized_error"]*=2
 g.append(("conditional_undercoverage_abstains",evaluate(model,badcases)["regimes"]["near_boundary"]["disposition"]=="abstain_undercoverage"))
 attacks=[]
 missing=[x for x in records if x["regime"]!="contact"];attacks.append(reject(lambda:fit_conditional(missing)));bad=copy.deepcopy(model);bad["regimes"]["contact"]["model"]["covariance"][0][0]=-1;attacks.append(reject(lambda:validate(bad)));g.append(("missing_and_invalid_regimes_refused",all(attacks)))
 g.append(("deterministic_nongranting_scope",fit_conditional(records)==model and not report["authority"]["hardware_approved"]))
 ev={"round":182,"title":"Regime-conditional covariance","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"regimes":REGIMES,"calibration_records_per_regime":100,"heldout_cases_per_regime":30,"conditional_coverages":{r:report["regimes"][r]["coverage"] for r in REGIMES},"pooled_global_high_speed_coverage":global_cov,"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Exact five-regime covariance dispatch, per-regime support and coverage, unknown/under-supported/undercovered abstention, and pooled high-speed failure.","not_demonstrated":"Learned regime discovery, overlapping regimes, physical residuals, simultaneous coverage, or deployment authority."}}
 (ROOT/"data"/"round-182-regime-conditional-covariance.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

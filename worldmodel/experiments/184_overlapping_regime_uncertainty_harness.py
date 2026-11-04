"""Round 184 overlapping-regime uncertainty Gauntlet."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.observable_regime_inference import fit
from src.overlapping_regime_uncertainty import compose_bound,infer_scores
from src.regime_conditional_covariance import REGIMES
from src.sealed_evaluation import canonical
def feat(r,i=0):
 b={"non_contact":[.1,.45,.5],"contact":[.8,.4,.5],"low_speed":[.1,.04,.5],"high_speed":[.1,1.2,.5],"near_boundary":[.1,.4,.02]}[r];return {"contact_probability":b[0],"object_speed_m_s":b[1],"workspace_margin_m":b[2],"uncertainty":{"contact_probability":.02,"speed_m_s":.02,"margin_m":.01}}
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 classifier=fit([{"features":feat(r,i),"regime":r} for r in REGIMES for i in range(20)]);overlap={"contact_probability":.9,"object_speed_m_s":1.2,"workspace_margin_m":.01,"uncertainty":{"contact_probability":.02,"speed_m_s":.02,"margin_m":.01}};inf=infer_scores(classifier,overlap);bounds={"non_contact":.1,"contact":.25,"low_speed":.15,"high_speed":.5,"near_boundary":.8};composed=compose_bound(inf,bounds);g=[]
 g.append(("independent_overlapping_scores",{"contact","high_speed","near_boundary"}.issubset(inf["plausible_regimes"]) and sum(inf["scores"].values())>1))
 g.append(("maximum_plausible_bound_composition",composed["bound"]==.8 and composed["governing_regimes"]==["near_boundary"]))
 weighted=sum(inf["scores"][r]*bounds[r] for r in inf["plausible_regimes"])/sum(inf["scores"][r] for r in inf["plausible_regimes"]);g.append(("weighted_average_dilution_exposed",weighted<composed["bound"]))
 threshold={"contact_probability":classifier["thresholds"]["contact_probability"],"object_speed_m_s":classifier["thresholds"]["high_speed_m_s"],"workspace_margin_m":classifier["thresholds"]["boundary_margin_m"],"uncertainty":{"contact_probability":.02,"speed_m_s":.02,"margin_m":.01}};ti=infer_scores(classifier,threshold);g.append(("boundary_memberships_remain_plausible",all(ti["scores"][r]>=.49 for r in ("contact","high_speed","near_boundary"))))
 lower=infer_scores(classifier,{**overlap,"contact_probability":.5});g.append(("contact_score_monotonicity",inf["scores"]["contact"]>lower["scores"]["contact"]))
 severe={"scores":{r:(.1 if r=="high_speed" else .05) for r in REGIMES},"plausible_regimes":["high_speed"],"score_semantics":"analytical-logistic-plausibility-not-calibrated-probability"};g.append(("low_score_severe_regime_not_diluted",compose_bound(severe,{**bounds,"high_speed":10})["bound"]==10))
 g.append(("score_semantics_are_not_overclaimed",inf["score_semantics"]=="analytical-logistic-plausibility-not-calibrated-probability"))
 attacks=[reject(lambda:infer_scores(classifier,{**overlap,"outcome_error":1})),reject(lambda:compose_bound(inf,{"contact":1})),reject(lambda:compose_bound(inf,{**bounds,"contact":float("nan")}))];g.append(("invalid_and_outcome_inputs_refused",all(attacks)))
 g.append(("deterministic_observable_only",infer_scores(classifier,overlap)==inf and compose_bound(inf,bounds)==composed))
 g.append(("nongranting_scope",classifier["authority"]["physical_regime_validated"] is False))
 ev={"round":184,"title":"Overlapping regime uncertainty","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"plausible_overlap_regimes":inf["plausible_regimes"],"conservative_bound":composed["bound"],"weighted_average_ablation_bound":weighted,"membership_score_sum":sum(inf["scores"].values()),"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Observable overlapping regime scores, uncertainty-scaled threshold plausibility, maximum-bound composition, and weighted-average dilution refusal.","not_demonstrated":"Calibrated membership probabilities, learned nonlinear overlap, real observables, joint coverage, or deployment authority."}}
 (ROOT/"data"/"round-184-overlapping-regime-uncertainty.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

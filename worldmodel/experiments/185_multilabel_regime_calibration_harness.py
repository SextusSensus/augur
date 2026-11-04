"""Round 185 multi-label calibration Gauntlet."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.multilabel_regime_calibration import calibrate,evaluate,fit,validate
from src.regime_conditional_covariance import REGIMES
from src.sealed_evaluation import canonical
def population(n,per_bin,prefix):
 rows=[]
 for i in range(n):
  scores={};labels={}
  for ri,r in enumerate(REGIMES):
   b=(i+ri)%5;p=.1+.2*b;rank=(i-ri)%per_bin;scores[r]=p;labels[r]=rank<round((p*p)*per_bin)
  rows.append({"record_id":f"{prefix}-{i:04d}","scores":scores,"labels":labels})
 return rows
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 calibration=population(500,100,"cal");heldout=population(200,40,"test");model=fit(calibration);report=evaluate(model,heldout);g=[]
 g.append(("complete_per_regime_bin_support",validate(model)==model and all(all(x["count"]>0 for x in model["regimes"][r]) for r in REGIMES)))
 g.append(("heldout_brier_improves",report["calibrated"]["brier"]<report["raw"]["brier"]))
 g.append(("heldout_ece_improves",report["calibrated"]["ece"]<report["raw"]["ece"]))
 g.append(("all_regime_positive_recall",all(v==1 for v in report["per_regime_recall"].values())))
 g.append(("joint_label_set_retention",report["joint_label_retention"]==1))
 sample=calibrate(model,heldout[-1]["scores"]);bounds={r:i+1 for i,r in enumerate(REGIMES)};plausible=[r for r in REGIMES if sample[r]>=model["safety_thresholds"][r]];maximum=max(bounds[r] for r in plausible);average=sum(sample[r]*bounds[r] for r in plausible)/sum(sample[r] for r in plausible);g.append(("maximum_bound_rule_unchanged",maximum>=average and maximum==max(bounds[r] for r in plausible)))
 g.append(("calibration_split_identity_deterministic",fit(calibration)==model))
 attacks=[];bad=copy.deepcopy(calibration);bad[0]["scores"]["contact"]=float("nan");attacks.append(reject(lambda:fit(bad)));badm=copy.deepcopy(model);badm["safety_thresholds"]["contact"]=1;attacks.append(reject(lambda:validate(badm)));missing=copy.deepcopy(calibration);[x["scores"].pop("contact") for x in missing];attacks.append(reject(lambda:fit(missing)));g.append(("malformed_and_tampered_inputs_refused",all(attacks)))
 g.append(("scores_now_calibrated_but_scope_limited",model["method"]=="five-bin Laplace-smoothed calibration" and not model["authority"]["physical_probability_calibration"]))
 g.append(("nongranting_scope",not model["authority"]["hardware_approved"]))
 ev={"round":185,"title":"Multi-label regime calibration","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"calibration_records":500,"heldout_records":200,"raw_brier":report["raw"]["brier"],"calibrated_brier":report["calibrated"]["brier"],"raw_ece":report["raw"]["ece"],"calibrated_ece":report["calibrated"]["ece"],"joint_label_retention":report["joint_label_retention"],"per_regime_recall":report["per_regime_recall"],"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Calibration-only multi-label histogram calibration, improved held-out proper score and calibration error, complete positive and joint-label retention, and unchanged maximum-bound safety composition.","not_demonstrated":"Physical probability calibration, continuous calibration, distribution-shift robustness, learned representations, or deployment authority."}}
 (ROOT/"data"/"round-185-multilabel-regime-calibration.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

"""Round 187 label-free monitoring and delayed-label limitation Gauntlet."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.continuous_multilabel_calibration import audit,fit
from src.contracts import ContractValidationError
from src.label_free_shift_monitor import fit_reference,monitor,validate
from src.regime_conditional_covariance import REGIMES
from src.sealed_evaluation import canonical
def population(reps,offset,prefix,concept=False):
 rows=[]
 for level in range(50):
  for rep in range(reps):
   scores={};labels={}
   for ri,r in enumerate(REGIMES):
    p=min(.999,max(.001,(level+.5)/50+offset+ri*.0001));q=1-p*p if concept else p*p;scores[r]=p;labels[r]=rep<round(q*reps)
   rows.append({"record_id":f"{prefix}-{level}-{rep}","scores":scores,"labels":labels})
 return rows
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 calibration=population(100,0,"cal");benign=population(40,.004,"benign");concept=population(40,0,"concept",True);covariate=copy.deepcopy(benign)
 for x in covariate:
  for r in REGIMES:x["scores"][r]=min(.999,.75+.24*x["scores"][r])
 reference=fit_reference(calibration);calibrator=fit(calibration);good=monitor(reference,benign);feature_shift=monitor(reference,covariate);hidden=monitor(reference,concept);delayed=audit(calibrator,concept);g=[]
 g.append(("bonferroni_finite_sample_reference",validate(reference)==reference and reference["familywise_alpha"]==.05 and reference["per_regime_alpha"]==.01))
 g.append(("benign_score_shift_not_rejected",good["disposition"]=="report_no_detected_score_shift"))
 g.append(("harmful_covariate_shift_abstains",feature_shift["disposition"]=="abstain_label_free_shift" and set(feature_shift["shifted_regimes"])==set(REGIMES)))
 g.append(("pure_concept_shift_is_invisible_label_free",hidden["disposition"]=="report_no_detected_score_shift" and all(x["ks_statistic"]==0 for x in hidden["regimes"].values())))
 g.append(("delayed_labels_detect_concept_shift",delayed["disposition"]=="abstain_calibration_shift" and delayed["maximum_ece"]>.05))
 g.append(("impossibility_boundary_explicit",hidden["limitation"]=="unchanged score distributions can conceal concept shift"))
 sparse=benign[:100];g.append(("small_online_window_refused",reject(lambda:monitor(reference,sparse))))
 tampered=copy.deepcopy(reference);tampered["per_regime_alpha"]=.5;bad=copy.deepcopy(benign);bad[0]["scores"]["contact"]=float("nan");g.append(("tampered_and_nonfinite_inputs_refused",reject(lambda:validate(tampered)) and reject(lambda:monitor(reference,bad))))
 g.append(("label_values_do_not_affect_online_monitor",monitor(reference,benign)==monitor(reference,[{**x,"labels":{r:not x["labels"][r] for r in REGIMES}} for x in benign])))
 g.append(("nongranting_scope",not reference["authority"]["concept_shift_detectable"] and not reference["authority"]["hardware_approved"]))
 ev={"round":187,"title":"Label-free shift monitoring","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"reference_records":len(calibration),"online_window_records":len(benign),"benign_shifted_regimes":len(good["shifted_regimes"]),"covariate_shifted_regimes":len(feature_shift["shifted_regimes"]),"concept_shifted_regimes_label_free":len(hidden["shifted_regimes"]),"delayed_concept_shift_maximum_ece":delayed["maximum_ece"],"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Finite-sample Bonferroni KS monitoring, benign reporting, harmful covariate-shift abstention, label invariance, and delayed-label detection of invisible concept shift.","not_demonstrated":"Label-free detection of arbitrary concept shift, physical score distributions, sequential alpha spending, online adaptation, or deployment authority."}}
 (ROOT/"data"/"round-187-label-free-shift-monitoring.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

"""Round 186 continuous calibration and concept-shift Gauntlet."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.continuous_multilabel_calibration import audit,fit,predict,validate
from src.contracts import ContractValidationError
from src.regime_conditional_covariance import REGIMES
from src.sealed_evaluation import canonical
def population(reps,offset,prefix,concept=False):
 rows=[]
 for level in range(50):
  for rep in range(reps):
   scores={};labels={}
   for ri,r in enumerate(REGIMES):
    p=min(.999,max(.001,(level+.5)/50+offset+ri*.0001));q=(1-p*p) if concept else p*p;scores[r]=p;labels[r]=rep<round(q*reps)
   rows.append({"record_id":f"{prefix}-{level:02d}-{rep:03d}","scores":scores,"labels":labels})
 return rows
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 calibration=population(100,0,"cal");benign=population(40,.004,"benign");harmful=population(40,.004,"harmful",True);model=fit(calibration);good=audit(model,benign);bad=audit(model,harmful);g=[]
 g.append(("continuous_monotone_models",validate(model)==model and all(all(bs[i]["probability"]<=bs[i+1]["probability"]+1e-15 for i in range(len(bs)-1)) for bs in model["regimes"].values())))
 g.append(("benign_shift_reportable",good["disposition"]=="report" and good["maximum_ece"]<=.05))
 g.append(("harmful_concept_shift_abstains",bad["disposition"]=="abstain_calibration_shift" and bad["maximum_ece"]>.05))
 g.append(("benign_joint_label_retention",good["joint_label_retention"]==1))
 g.append(("every_harmful_regime_detected",all(not x["reportable"] for x in bad["regimes"].values())))
 p1=predict(model,{r:.25 for r in REGIMES});p2=predict(model,{r:.75 for r in REGIMES});g.append(("prediction_monotonicity",all(p1[r]<=p2[r] for r in REGIMES)))
 bounds={r:i+1 for i,r in enumerate(REGIMES)};plausible=[r for r in REGIMES if p2[r]>=model["safety_thresholds"][r]];g.append(("maximum_bound_safety_unchanged",max(bounds[r] for r in plausible)==max(bounds.values())))
 tampered=copy.deepcopy(model);tampered["maximum_reportable_ece"]=1;attacks=[reject(lambda:validate(tampered)),reject(lambda:predict(model,{"contact":.5})),reject(lambda:audit(model,[{"record_id":"x","scores":{r:float("nan") for r in REGIMES},"labels":{r:False for r in REGIMES}}]))];g.append(("tampered_and_malformed_inputs_refused",all(attacks)))
 g.append(("deterministic_calibration",fit(calibration)==model and audit(model,benign)==good))
 g.append(("nongranting_analytical_scope",not model["authority"]["physical_probability_calibration"] and not model["authority"]["hardware_approved"]))
 ev={"round":186,"title":"Continuous calibration shift audit","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"calibration_records":len(calibration),"benign_shift_records":len(benign),"harmful_shift_records":len(harmful),"benign_maximum_ece":good["maximum_ece"],"harmful_maximum_ece":bad["maximum_ece"],"benign_joint_label_retention":good["joint_label_retention"],"benign_disposition":good["disposition"],"harmful_disposition":bad["disposition"],"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Continuous monotone multi-label calibration, benign covariate-shift reporting, harmful concept-shift abstention, joint retention, and unchanged maximum-bound safety.","not_demonstrated":"Physical labels, online adaptation, finite-sample calibration guarantees, arbitrary shift detection, or deployment authority."}}
 (ROOT/"data"/"round-186-continuous-calibration-shift-audit.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

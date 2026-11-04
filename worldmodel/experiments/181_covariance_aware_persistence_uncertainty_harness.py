"""Round 181 correlated-residual fixture and adversarial Gauntlet."""
import copy,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.covariance_persistence_uncertainty import bound,evaluate,fit,validate_model
from src.sealed_evaluation import canonical
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 residuals=[];state=0
 for k in range(240):
  innovation=.0015*math.sin(.71*k)+.0008*math.cos(.23*k);state=.72*state+innovation;residuals.append([state,.82*state+.00015*math.sin(k),2.1*state+.0002*math.cos(k),-1.2*state+.0001*math.sin(2*k)])
 model=fit(residuals);gradient=[1,1,1,-1];full=bound(model,gradient);diag=bound(model,gradient,True);cases=[{"case_id":f"heldout-{i:03d}","gradient":gradient,"realized_error":(-1 if i%2 else 1)*.8*full} for i in range(80)];report=evaluate(model,cases);g=[]
 g.append(("symmetric_psd_covariance",validate_model(model)==model and all(abs(model["covariance"][i][j]-model["covariance"][j][i])<1e-15 for i in range(4) for j in range(4))))
 g.append(("positive_temporal_inflation",model["lag1_correlation"]>0 and model["temporal_inflation"]>1))
 g.append(("cross_axis_covariance_changes_bound",full>diag))
 g.append(("nominal_heldout_coverage",report["coverage"]["covariance"]>=.9))
 g.append(("diagonal_ablation_undercoverage",report["coverage"]["diagonal"]<.9 and report["coverage"]["covariance"]>report["coverage"]["diagonal"]))
 scaled=[2*x for x in gradient];g.append(("linear_gradient_scaling",abs(bound(model,scaled)-2*full)<1e-12))
 wider=copy.deepcopy(model);wider.pop("model_id");wider["covariance"]=[[4*x for x in row] for row in wider["covariance"]];from src.covariance_persistence_uncertainty import _id;wider["model_id"]=_id(wider,"model_id");g.append(("variance_monotonicity",abs(bound(wider,gradient)-2*full)<1e-12))
 attacks=[]
 for kind in ("asymmetric","non_psd","nan","identity"):
  bad=copy.deepcopy(model)
  if kind=="asymmetric":bad["covariance"][0][1]+=.1
  elif kind=="non_psd":bad["covariance"][0][0]=-1
  elif kind=="nan":bad["covariance"][0][0]=float("nan")
  else:bad["lag1_correlation"]+=.1
  attacks.append(reject(lambda b=bad:validate_model(b)))
 g.append(("covariance_attacks_refused",all(attacks)))
 g.append(("deterministic_nongranting_scope",fit(residuals)==model and not report["authority"]["physical_coverage_validated"] and not report["authority"]["hardware_approved"]))
 ev={"round":181,"title":"Covariance-aware persistence uncertainty","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"calibration_residuals":len(residuals),"heldout_cases":len(cases),"lag1_correlation":model["lag1_correlation"],"temporal_inflation":model["temporal_inflation"],"covariance_bound":full,"diagonal_bound":diag,"covariance_coverage":report["coverage"]["covariance"],"diagonal_coverage":report["coverage"]["diagonal"],"training_calls":0,"project_complete":False},"claims":{"demonstrated":"PSD covariance estimation, temporal-correlation inflation, covariance-aware delta propagation, held-out analytical coverage, and diagonal-ablation failure.","not_demonstrated":"Independent residuals, real sensor covariance, nonlinear delta accuracy, conditional coverage, or deployment authority."}}
 (ROOT/"data"/"round-181-covariance-aware-persistence-uncertainty.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

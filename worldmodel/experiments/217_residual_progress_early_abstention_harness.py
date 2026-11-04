"""Round 217 residual-progress early-abstention Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.deadline_contact_solver import solve_with_term_budget
from src.residual_progress_forecast import pilot_trace,raw_sweep_forecast,solve_with_early_forecast
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def graph(contacts,kind,seed):
 rng=np.random.default_rng(seed)
 if kind=="tree":bodies=contacts;edges=[(None,0)]+[((i-1)//2,i)for i in range(1,bodies)];compliance=0.
 else:
  side=math.ceil(math.sqrt(contacts));bodies=side*side;pool=[]
  for y in range(side):
   for x in range(side):
    i=y*side+x
    if x+1<side:pool.append((i,i+1))
    if y+1<side:pool.append((i,i+side))
  edges=[(None,0)]+pool[:contacts-1];compliance=1e-5
 j=np.zeros((contacts,bodies))
 for row,(a,b)in enumerate(edges):
  if a is not None:j[row,a]=-1
  j[row,b]=1
 masses=rng.uniform(.4,1.8,bodies);matrix=.02*j@np.diag(1/masses)@j.T+compliance*np.eye(contacts);rhs=rng.uniform(-.04,.06,contacts);return(*dense_to_csr(matrix),rhs)
def main():
 omega=1.6;tolerance=1e-10;pilot_sweeps=20;source=[];ratios=[]
 for index,(n,kind)in enumerate(((16,"tree"),(16,"grid"),(32,"tree"),(32,"grid"))):
  r,c,v,b=graph(n,kind,21710+index);complete=solve_with_term_budget(r,c,v,b,2_000_000,tolerance,omega);_,trace=pilot_trace(r,c,v,b,pilot_sweeps,omega);raw=raw_sweep_forecast(trace,tolerance)
  if complete["status"]!="converged_contact_solution"or math.isinf(raw)or raw<=pilot_sweeps:ratio=1.
  else:ratio=max(0.,(complete["sweeps_used"]-pilot_sweeps)/(raw-pilot_sweeps))
  ratios.append(ratio);source.append({"contacts":n,"kind":kind,"actual_sweeps":complete["sweeps_used"],"raw_forecast_sweeps":None if math.isinf(raw)else raw,"remaining_work_ratio":ratio,"pilot_residuals":trace})
 safety_factor=max(1.,1.1*max(ratios));calibration_safe=all(x["raw_forecast_sweeps"]is not None and pilot_sweeps+math.ceil(safety_factor*(x["raw_forecast_sweeps"]-pilot_sweeps))>=x["actual_sweeps"]for x in source)
 er,ec,ev,eb=graph(16,"tree",21750);easy=solve_with_early_forecast(er,ec,ev,eb,100_000,pilot_sweeps,omega,safety_factor,tolerance);easy_repeat=solve_with_early_forecast(er,ec,ev,eb,100_000,pilot_sweeps,omega,safety_factor,tolerance)
 hr,hc,hv,hb=graph(32,"grid",21751);hard=solve_with_early_forecast(hr,hc,hv,hb,20_000,pilot_sweeps,omega,safety_factor,tolerance);recovered=solve_with_early_forecast(hr,hc,hv,hb,2_000_000,pilot_sweeps,omega,safety_factor,tolerance)
 deterministic=easy["status"]==easy_repeat["status"]and easy["terms_used"]==easy_repeat["terms_used"]and easy["raw_forecast_sweeps"]==easy_repeat["raw_forecast_sweeps"]and np.array_equal(easy["impulses"],easy_repeat["impulses"])
 accepted=[easy,recovered];max_constraint=max(max(x["projected_residual"],x["primal_violation"],x["dual_violation"],x["complementarity_residual"])for x in accepted if x["status"]=="converged_contact_solution")if all(x["status"]=="converged_contact_solution"for x in accepted)else math.inf
 gates=[("safety_multiplier_fit_on_source_graphs_only",safety_factor>=1 and len(source)==4),("zero_source_false_acceptance_forecasts",calibration_safe),("heldout_easy_graph_is_accepted",easy["status"]=="converged_contact_solution"),("heldout_hard_graph_abstains_from_forecast",hard["status"]=="abstained_predicted_budget"),("early_abstention_uses_less_than_half_budget",hard["terms_used"]<hard["term_budget"]/2),("early_abstention_exposes_no_partial_state",hard["impulses"]is None and hard["dual"]is None),("larger_budget_recovers_identical_hard_case",recovered["status"]=="converged_contact_solution"),("accepted_constraints_are_bounded",max_constraint<=1e-8),("term_accounting_never_exceeds_budget",all(x["terms_used"]<=x["term_budget"]for x in(easy,hard,recovered))),("deterministic_forecast_and_replay",deterministic),("invalid_forecast_policies_are_refused",reject(lambda:solve_with_early_forecast(er,ec,ev,eb,100_000,1,omega,safety_factor,tolerance))and reject(lambda:solve_with_early_forecast(er,ec,ev,eb,100_000,pilot_sweeps,omega,.9,tolerance))),("forecast_layer_is_nongranting",all(not x["authority"]["runtime_active"]and not x["authority"]["hardware_approved"]for x in(easy,hard,recovered)))]
 evidence={"round":217,"title":"Residual-progress early abstention","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"pilot_sweeps":pilot_sweeps,"selected_omega":omega,"safety_factor":safety_factor,"easy_terms_used":easy["terms_used"],"easy_budget":easy["term_budget"],"hard_tight_terms_used":hard["terms_used"],"hard_tight_budget":hard["term_budget"],"hard_safe_forecast_terms":hard["safe_forecast_terms"],"hard_recovery_terms_used":recovered["terms_used"],"hard_recovery_budget":recovered["term_budget"],"maximum_accepted_constraint_residual":max_constraint,"runtime_active":False,"hardware_approved":False,"project_complete":False},"calibration":source,"claims":{"demonstrated":"A source-calibrated conservative geometric residual forecast can refuse a held-out contact solve early without exposing partial state, while accepting an easier held-out case and recovering the same hard case under a larger deterministic sparse-term budget.","not_demonstrated":"A universal convergence certificate, calibrated probabilities, wall-clock or real-time guarantees, arbitrary graphs, frictional contacts, simulator transfer, hardware, or deployment authority."}}
 (ROOT/"data"/"round-217-residual-forecast-calibration.json").write_bytes(canonical({"pilot_sweeps":pilot_sweeps,"omega":omega,"safety_factor":safety_factor,"source":source}));(ROOT/"data"/"round-217-residual-progress-early-abstention.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

"""Round 219 regime-conditional contact forecast Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.condition_supported_forecast import condition_signature
from src.contracts import ContractValidationError
from src.deadline_contact_solver import solve_with_term_budget
from src.regime_conditional_forecast import REGIMES,dispatch_regime,fit_regime_policy,solve_with_regime_forecast
from src.residual_progress_forecast import pilot_trace,raw_sweep_forecast
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def graph(contacts,kind,seed,mass_low=.3,mass_high=2.5,compliance=None):
 rng=np.random.default_rng(seed)
 if kind=="tree":bodies=contacts;edges=[(None,0)]+[((i-1)//2,i)for i in range(1,bodies)];regularizer=0. if compliance is None else compliance
 else:
  side=math.ceil(math.sqrt(contacts));bodies=side*side;pool=[]
  for y in range(side):
   for x in range(side):
    i=y*side+x
    if x+1<side:pool.append((i,i+1))
    if y+1<side:pool.append((i,i+side))
  edges=[(None,0)]+pool[:contacts-1];regularizer=1e-5 if compliance is None else compliance
 j=np.zeros((contacts,bodies))
 for row,(a,b)in enumerate(edges):
  if a is not None:j[row,a]=-1
  j[row,b]=1
 masses=rng.uniform(mass_low,mass_high,bodies);matrix=.02*j@np.diag(1/masses)@j.T+regularizer*np.eye(contacts);rhs=rng.uniform(-.04,.06,contacts);return(*dense_to_csr(matrix),rhs)
def star(contacts,seed):
 rng=np.random.default_rng(seed);j=np.zeros((contacts,contacts+1));j[0,0]=1
 for i in range(1,contacts):j[i,0]=-1;j[i,i]=1
 return(*dense_to_csr(.02*j@j.T+1e-5*np.eye(contacts)),rng.uniform(-.04,.06,contacts))
def main():
 pilot=20;omega=1.6;tolerance=1e-10;records=[];instances=[]
 designs=((16,"tree",1e-5),(32,"tree",1e-5),(16,"grid",1e-4),(32,"grid",1e-4),(16,"grid",1e-5),(32,"grid",1e-5))
 for index,(n,kind,comp)in enumerate(designs):
  r,c,v,b=graph(n,kind,21910+index,compliance=None if kind=="tree"else comp);complete=solve_with_term_budget(r,c,v,b,2_000_000,tolerance,omega);_,trace=pilot_trace(r,c,v,b,pilot,omega);raw=raw_sweep_forecast(trace,tolerance);record={"signature":condition_signature(r,c,v),"actual_sweeps":complete["sweeps_used"],"raw_forecast_sweeps":None if math.isinf(raw)else raw,"design":designs[index]};records.append(record);instances.append((r,c,v,b))
 policy=fit_regime_policy(records,.1,.1,pilot);assignments=[dispatch_regime(x["signature"],policy)for x in records]
 source_safe=all(pilot+math.ceil(policy["safety_factors"][regime]*(record["raw_forecast_sweeps"]-pilot))>=record["actual_sweeps"]for record,regime in zip(records,assignments))
 er,ec,ev,eb=graph(16,"tree",21950,.4,2.2);easy=solve_with_regime_forecast(er,ec,ev,eb,100_000,pilot,omega,policy,tolerance);easy2=solve_with_regime_forecast(er,ec,ev,eb,100_000,pilot,omega,policy,tolerance)
 hr,hc,hv,hb=graph(32,"grid",21951,.4,2.2,1e-5);tight=solve_with_regime_forecast(hr,hc,hv,hb,20_000,pilot,omega,policy,tolerance);recovered=solve_with_regime_forecast(hr,hc,hv,hb,10_000_000,pilot,omega,policy,tolerance)
 sr,sc,sv,sb=star(16,21952);unsupported=solve_with_regime_forecast(sr,sc,sv,sb,100_000,pilot,omega,policy,tolerance)
 accepted=[easy,recovered];max_res=max(max(x["projected_residual"],x["primal_violation"],x["dual_violation"],x["complementarity_residual"])for x in accepted)if all(x["status"]=="converged_contact_solution"for x in accepted)else math.inf
 deterministic=easy["forecast_regime"]==easy2["forecast_regime"]and easy["status"]==easy2["status"]and easy["terms_used"]==easy2["terms_used"]and np.array_equal(easy["impulses"],easy2["impulses"])
 gates=[("label_free_source_dispatch_covers_three_regimes",set(assignments)==set(REGIMES)and len(assignments)==len(records)),("zero_within_regime_source_underestimation",source_safe),("one_sided_support_accepts_easier_heldout_tree",easy["status"]=="converged_contact_solution"and easy["forecast_regime"]=="low_degree"),("near_rigid_heldout_refuses_tight_budget_early",tight["status"]=="abstained_predicted_budget"and tight["terms_used"]<tight["term_budget"]/2),("same_near_rigid_case_recovers_with_larger_budget",recovered["status"]=="converged_contact_solution"),("unsupported_degree_refused_before_pilot",unsupported["status"]=="abstained_unsupported_condition"and unsupported["terms_used"]==0),("every_abstention_exposes_no_contact_state",all(x["impulses"]is None and x["dual"]is None for x in(tight,unsupported))),("accepted_constraint_residuals_bounded",max_res<=1e-8),("term_accounting_exact_and_bounded",all(x["terms_used"]<=x["term_budget"]for x in(easy,tight,recovered,unsupported))),("deterministic_regime_dispatch_and_replay",deterministic),("invalid_or_empty_regime_policy_refused",reject(lambda:solve_with_regime_forecast(er,ec,ev,eb,100_000,pilot,omega,{"bad":1},tolerance))),("regime_forecast_is_nongranting",all(not x["authority"]["runtime_active"]and not x["authority"]["hardware_approved"]for x in(easy,tight,recovered,unsupported)))]
 evidence={"round":219,"title":"Regime-conditional contact forecasting","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"degree_threshold":policy["degree_threshold"],"coupling_threshold":policy["coupling_threshold"],"safety_factors":policy["safety_factors"],"source_assignments":assignments,"easy_regime":easy["forecast_regime"],"easy_terms":easy["terms_used"],"tight_regime":tight["forecast_regime"],"tight_terms":tight["terms_used"],"tight_budget":tight["term_budget"],"recovery_terms":recovered["terms_used"],"recovery_budget":recovered["term_budget"],"maximum_accepted_constraint_residual":max_res,"runtime_active":False,"hardware_approved":False,"project_complete":False},"policy":policy,"calibration":records,"claims":{"demonstrated":"Source-derived label-free convergence-regime dispatch, separate conservative work factors, useful held-out acceptance/refusal/recovery, one-sided condition support, and no-state fail-closed outputs on these analytical graph families.","not_demonstrated":"Universal solver phases, guaranteed convergence inside a regime, calibrated probabilities, wall-clock latency, friction, simulator transfer, hardware, or deployment authority."}}
 (ROOT/"data"/"round-219-regime-forecast-calibration.json").write_bytes(canonical({"policy":policy,"records":records,"assignments":assignments}));(ROOT/"data"/"round-219-regime-conditional-forecast.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

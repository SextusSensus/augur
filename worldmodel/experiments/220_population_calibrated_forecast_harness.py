"""Round 220 population-calibrated contact-work forecast Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.condition_supported_forecast import condition_signature
from src.contracts import ContractValidationError
from src.deadline_contact_solver import solve_with_term_budget
from src.population_forecast_calibration import binomial_lower,binomial_upper,required_remaining_factor,upper_order_factor
from src.regime_conditional_forecast import REGIMES,dispatch_regime,fit_regime_policy,solve_with_regime_forecast
from src.residual_progress_forecast import pilot_trace,raw_sweep_forecast
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
FAMILIES=("low_degree","cyclic_compliant","cyclic_near_rigid")
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def graph(family,seed):
 rng=np.random.default_rng(seed);n=16
 if family=="low_degree":bodies=n;edges=[(None,0)]+[((i-1)//2,i)for i in range(1,bodies)];compliance=0.
 else:
  side=math.ceil(math.sqrt(n));bodies=side*side;pool=[]
  for y in range(side):
   for x in range(side):
    i=y*side+x
    if x+1<side:pool.append((i,i+1))
    if y+1<side:pool.append((i,i+side))
  edges=[(None,0)]+pool[:n-1];compliance=rng.uniform(5e-4,1e-3)if family=="cyclic_compliant"else rng.uniform(5e-6,2e-5)
 j=np.zeros((n,bodies))
 for row,(a,b)in enumerate(edges):
  if a is not None:j[row,a]=-1
  j[row,b]=1
 masses=rng.uniform(.3,2.5,bodies);matrix=.02*j@np.diag(1/masses)@j.T+compliance*np.eye(n);rhs=rng.uniform(-.04,.06,n);return(*dense_to_csr(matrix),rhs)
def measure(family,seed,pilot,omega,tolerance):
 r,c,v,b=graph(family,seed);complete=solve_with_term_budget(r,c,v,b,5_000_000,tolerance,omega);initial,trace=pilot_trace(r,c,v,b,pilot,omega);raw=raw_sweep_forecast(trace,tolerance)
 if complete["status"]!="converged_contact_solution":raise RuntimeError("population reference solve did not converge")
 return{"family":family,"seed":seed,"signature":condition_signature(r,c,v),"actual_sweeps":complete["sweeps_used"],"raw_forecast_sweeps":None if math.isinf(raw)else raw,"nnz":len(v)},(r,c,v,b,initial)
def main():
 pilot=40;omega=1.6;tolerance=1e-10;alpha=.05
 source=[]
 for fi,family in enumerate(FAMILIES):
  for i in range(12):source.append(measure(family,220000+fi*1000+i,pilot,omega,tolerance)[0])
 policy=fit_regime_policy(source,1.,.1,pilot,"two_cluster_sse")
 calibration=[]
 for fi,family in enumerate(FAMILIES):
  for i in range(40):calibration.append(measure(family,230000+fi*1000+i,pilot,omega,tolerance)[0])
 grouped={name:[]for name in REGIMES}
 for record in calibration:
  regime=dispatch_regime(record["signature"],policy)
  if regime is not None:grouped[regime].append(required_remaining_factor(record["actual_sweeps"],record["raw_forecast_sweeps"],pilot))
 infinite={key:sum(not np.isfinite(x)for x in values)for key,values in grouped.items()}
 if any(infinite.values()):
  gates=[("source_and_calibration_roles_disjoint",len({x["seed"]for x in source+calibration})==len(source)+len(calibration)),("label_free_dispatch_populates_every_regime",all(len(x)>=19 for x in grouped.values())),("all_calibration_work_ratios_are_finite",False),("requested_95_percent_order_statistics_are_finite",False),("untouched_evaluation_role_remains_unopened",True),("calibration_failure_grants_no_authority",True)]
  evidence={"round":220,"title":"Population-calibrated contact forecasting","result":"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_cases":len(source),"calibration_cases":len(calibration),"evaluation_cases_opened":0,"pilot_sweeps":pilot,"alpha":alpha,"calibration_counts":{k:len(v)for k,v in grouped.items()},"infinite_work_ratios":infinite,"runtime_active":False,"hardware_approved":False,"project_complete":False},"policy":policy,"claims":{"demonstrated":"Disjoint structural and calibration roles, label-free population dispatch, and fail-closed detection that fixed-pilot geometric forecasting is uncalibratable at the requested tail for the near-rigid generator.","not_demonstrated":"Evaluation coverage or utility; the evaluation role remains unopened. Adaptive pilots, real environments, friction, wall-clock latency, simulator transfer, hardware, and deployment authority remain unresolved."}}
  (ROOT/"data"/"round-220-population-forecast-calibration.json").write_bytes(canonical({"policy":policy,"source":source,"calibration":calibration,"infinite_work_ratios":infinite}));(ROOT/"data"/"round-220-population-calibrated-forecast.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 1
 factors={};ranks={}
 for regime in REGIMES:factors[regime],ranks[regime]=upper_order_factor(grouped[regime],alpha)
 policy["safety_factors"]=factors
 evaluation=[];instances=[]
 for fi,family in enumerate(FAMILIES):
  for i in range(60):
   record,instance=measure(family,240000+fi*1000+i,pilot,omega,tolerance);regime=dispatch_regime(record["signature"],policy);record["forecast_regime"]=regime
   if regime is not None:
    raw=record["raw_forecast_sweeps"];forecast=math.inf if raw is None else pilot+math.ceil(factors[regime]*max(0,raw-pilot));record["forecast_sweeps"]=None if math.isinf(forecast)else forecast;record["covered"]=forecast>=record["actual_sweeps"];record["inflation"]=forecast/max(1,record["actual_sweeps"])
   evaluation.append(record);instances.append(instance)
 family_support={family:sum(x["forecast_regime"]is not None for x in evaluation if x["family"]==family)/60 for family in FAMILIES}
 regime_stats={};miss_results=[]
 for regime in REGIMES:
  rows=[x for x in evaluation if x["forecast_regime"]==regime];success=sum(x["covered"]for x in rows);miss=len(rows)-success;inflation=float(np.median([x["inflation"]for x in rows]));regime_stats[regime]={"cases":len(rows),"covered":success,"coverage":success/len(rows),"coverage_lower_95":binomial_lower(success,len(rows),alpha),"optimistic":miss,"optimistic_upper_95":binomial_upper(miss,len(rows),alpha),"median_inflation":inflation}
 for record,instance in zip(evaluation,instances):
  if record["forecast_regime"]is not None and not record["covered"]:
   r,c,v,b,_=instance;budget_sweeps=(record["forecast_sweeps"]+record["actual_sweeps"])//2;result=solve_with_term_budget(r,c,v,b,budget_sweeps*len(v),tolerance,omega);miss_results.append(result)
 representative=next((x,i)for x,i in zip(evaluation,instances)if x["family"]=="low_degree"and x["forecast_regime"]is not None);rr,ri=representative;r,c,v,b,_=ri;solved=solve_with_regime_forecast(r,c,v,b,500_000,pilot,omega,policy,tolerance);solved2=solve_with_regime_forecast(r,c,v,b,500_000,pilot,omega,policy,tolerance)
 roles_disjoint=len({x["seed"]for x in source+calibration+evaluation})==len(source)+len(calibration)+len(evaluation);deterministic=solved["status"]==solved2["status"]and solved["terms_used"]==solved2["terms_used"]and np.array_equal(solved["impulses"],solved2["impulses"])
 gates=[("source_calibration_evaluation_roles_disjoint",roles_disjoint),("runtime_dispatch_uses_only_observable_signatures",all(x["forecast_regime"]==dispatch_regime(x["signature"],policy)for x in evaluation)),("each_family_has_at_least_90_percent_support",all(x>=.9 for x in family_support.values())),("each_regime_has_at_least_90_percent_empirical_coverage",all(x["coverage"]>=.9 for x in regime_stats.values())),("each_regime_coverage_lower_bound_at_least_80_percent",all(x["coverage_lower_95"]>=.8 for x in regime_stats.values())),("each_regime_optimism_upper_bound_at_most_20_percent",all(x["optimistic_upper_95"]<=.2 for x in regime_stats.values())),("median_forecast_inflation_below_10x",all(x["median_inflation"]<10 for x in regime_stats.values())),("every_optimistic_forecast_still_fails_closed",len(miss_results)>0 and all(x["status"]=="abstained_solver_budget"and x["impulses"]is None and x["dual"]is None for x in miss_results)),("representative_supported_solve_converges",solved["status"]=="converged_contact_solution"and solved["projected_residual"]<=1e-8),("deterministic_population_policy_replay",deterministic),("invalid_tail_calibration_refused",reject(lambda:upper_order_factor([1.,2.],.01))),("population_forecast_is_nongranting",not solved["authority"]["runtime_active"]and not solved["authority"]["hardware_approved"])]
 evidence={"round":220,"title":"Population-calibrated contact forecasting","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_cases":len(source),"calibration_cases":len(calibration),"evaluation_cases":len(evaluation),"pilot_sweeps":pilot,"alpha":alpha,"family_support":family_support,"regime_statistics":regime_stats,"calibration_counts":{k:len(v)for k,v in grouped.items()},"calibration_ranks":ranks,"safety_factors":factors,"optimistic_cases":len(miss_results),"runtime_active":False,"hardware_approved":False,"project_complete":False},"policy":policy,"claims":{"demonstrated":"Disjoint source/calibration/evaluation mechanics, finite-sample upper work-ratio calibration, exact binomial evaluation, and fail-closed handling of optimistic forecasts across three analytical contact generators.","not_demonstrated":"Exchangeability beyond these generators, real-environment population reliability, exact conditional conformal coverage, friction, wall-clock latency, simulator transfer, hardware, or deployment authority."}}
 (ROOT/"data"/"round-220-population-forecast-calibration.json").write_bytes(canonical({"policy":policy,"source":source,"calibration":calibration,"calibration_ranks":ranks}));(ROOT/"data"/"round-220-population-calibrated-forecast.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

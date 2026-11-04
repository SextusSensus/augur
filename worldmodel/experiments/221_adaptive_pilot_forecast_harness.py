"""Round 221 adaptive residual-pilot population Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.adaptive_residual_forecast import adaptive_pilot_trace,solve_with_adaptive_forecast
from src.condition_supported_forecast import condition_signature
from src.contracts import ContractValidationError
from src.deadline_contact_solver import solve_with_term_budget
from src.population_forecast_calibration import binomial_lower,binomial_upper,required_remaining_factor,upper_order_factor
from src.regime_conditional_forecast import REGIMES,dispatch_regime,fit_regime_policy
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
FAMILIES=("low_degree","cyclic_compliant","cyclic_near_rigid");CHECKPOINTS=(40,80,160,320)
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def graph(family,seed):
 rng=np.random.default_rng(seed);n=16
 if family=="low_degree":bodies=n;edges=[(None,0)]+[((i-1)//2,i)for i in range(1,bodies)];compliance=0.
 else:
  side=4;bodies=16;pool=[]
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
def measure(family,seed,omega,tolerance):
 r,c,v,b=graph(family,seed);complete=solve_with_term_budget(r,c,v,b,5_000_000,tolerance,omega);pilot=adaptive_pilot_trace(r,c,v,b,CHECKPOINTS,omega,tolerance)
 if complete["status"]!="converged_contact_solution":raise RuntimeError("adaptive population reference did not converge")
 return{"family":family,"seed":seed,"signature":condition_signature(r,c,v),"actual_sweeps":complete["sweeps_used"],"pilot_status":pilot["status"],"selected_sweeps":pilot["selected_sweeps"],"raw_forecast_sweeps":pilot["raw_forecast_sweeps"],"nnz":len(v)},(r,c,v,b)
def main():
 omega=1.6;tolerance=1e-10;alpha=.05
 source=[]
 for fi,family in enumerate(FAMILIES):
  for i in range(12):source.append(measure(family,220000+fi*1000+i,omega,tolerance)[0])
 policy=fit_regime_policy(source,1.,.1,40,"two_cluster_sse")
 calibration=[]
 for fi,family in enumerate(FAMILIES):
  for i in range(40):calibration.append(measure(family,230000+fi*1000+i,omega,tolerance)[0])
 grouped={name:[]for name in REGIMES}
 for record in calibration:
  regime=dispatch_regime(record["signature"],policy);ratio=required_remaining_factor(record["actual_sweeps"],record["raw_forecast_sweeps"],record["selected_sweeps"])
  if regime is not None:grouped[regime].append(ratio)
 finite=all(np.isfinite(values).all()for values in grouped.values());factors={};ranks={}
 if finite:
  for regime in REGIMES:factors[regime],ranks[regime]=upper_order_factor(grouped[regime],alpha)
 else:
  evidence={"round":221,"title":"Adaptive residual-pilot forecasting","result":"FAIL","summary":{"source_cases":len(source),"calibration_cases":len(calibration),"evaluation_cases_opened":0,"finite_calibration":False,"runtime_active":False,"hardware_approved":False,"project_complete":False}};(ROOT/"data"/"round-221-adaptive-pilot-forecast.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2));return 1
 policy["safety_factors"]=factors;evaluation=[];instances=[]
 for fi,family in enumerate(FAMILIES):
  for i in range(60):
   record,instance=measure(family,240000+fi*1000+i,omega,tolerance);regime=dispatch_regime(record["signature"],policy);record["forecast_regime"]=regime
   if regime is not None:
    raw=record["raw_forecast_sweeps"];forecast=math.inf if raw is None else record["selected_sweeps"]+math.ceil(factors[regime]*max(0,raw-record["selected_sweeps"]));record["forecast_sweeps"]=None if math.isinf(forecast)else forecast;record["covered"]=forecast>=record["actual_sweeps"];record["inflation"]=forecast/max(1,record["actual_sweeps"])
   evaluation.append(record);instances.append(instance)
 family_support={family:sum(x["forecast_regime"]is not None for x in evaluation if x["family"]==family)/60 for family in FAMILIES};regime_stats={};miss_results=[]
 for regime in REGIMES:
  rows=[x for x in evaluation if x["forecast_regime"]==regime];success=sum(x["covered"]for x in rows);miss=len(rows)-success;regime_stats[regime]={"cases":len(rows),"covered":success,"coverage":success/len(rows),"coverage_lower_95":binomial_lower(success,len(rows),alpha),"optimistic":miss,"optimistic_upper_95":binomial_upper(miss,len(rows),alpha),"median_inflation":float(np.median([x["inflation"]for x in rows])),"checkpoint_counts":{str(p):sum(x["selected_sweeps"]==p for x in rows)for p in CHECKPOINTS}}
 for record,instance in zip(evaluation,instances):
  if record["forecast_regime"]is not None and not record["covered"]:
   r,c,v,b=instance;budget_sweeps=(record["forecast_sweeps"]+record["actual_sweeps"])//2;miss_results.append(solve_with_term_budget(r,c,v,b,budget_sweeps*len(v),tolerance,omega))
 early={regime:[x for x in evaluation if x["forecast_regime"]==regime and x["selected_sweeps"]<x["actual_sweeps"]]for regime in REGIMES}
 sample_index=next(i for i,x in enumerate(evaluation)if x["forecast_regime"]=="low_degree");r,c,v,b=instances[sample_index];solved=solve_with_adaptive_forecast(r,c,v,b,500_000,CHECKPOINTS,omega,policy,tolerance);solved2=solve_with_adaptive_forecast(r,c,v,b,500_000,CHECKPOINTS,omega,policy,tolerance)
 roles=source+calibration+evaluation;deterministic=solved["status"]==solved2["status"]and solved["terms_used"]==solved2["terms_used"]and np.array_equal(solved["impulses"],solved2["impulses"])
 gates=[("all_role_seeds_are_disjoint",len({x["seed"]for x in roles})==len(roles)),("adaptive_calibration_quantiles_are_finite",finite and all(np.isfinite(x)for x in factors.values())),("deterministic_checkpoints_resolve_every_evaluation_trace",all(x["raw_forecast_sweeps"]is not None for x in evaluation)),("each_family_has_at_least_90_percent_support",all(x>=.9 for x in family_support.values())),("each_regime_has_at_least_90_percent_coverage",all(x["coverage"]>=.9 for x in regime_stats.values())),("each_regime_coverage_lower_bound_at_least_80_percent",all(x["coverage_lower_95"]>=.8 for x in regime_stats.values())),("each_regime_optimism_upper_bound_at_most_20_percent",all(x["optimistic_upper_95"]<=.2 for x in regime_stats.values())),("median_forecast_inflation_below_10x",all(x["median_inflation"]<10 for x in regime_stats.values())),("early_forecast_is_nonvacuous_in_every_regime",all(len(x)>0 and all(y["selected_sweeps"]<y["actual_sweeps"]for y in x)for x in early.values())),("every_optimistic_miss_still_fails_closed",len(miss_results)>0 and all(x["status"]=="abstained_solver_budget"and x["impulses"]is None and x["dual"]is None for x in miss_results)),("adaptive_runtime_solve_is_bounded_and_deterministic",solved["status"]=="converged_contact_solution"and solved["projected_residual"]<=1e-8 and deterministic),("invalid_checkpoint_policy_refused",reject(lambda:adaptive_pilot_trace(r,c,v,b,(80,40),omega,tolerance))),("adaptive_forecast_is_nongranting",not solved["authority"]["runtime_active"]and not solved["authority"]["hardware_approved"])]
 evidence={"round":221,"title":"Adaptive residual-pilot forecasting","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_cases":len(source),"calibration_cases":len(calibration),"evaluation_cases":len(evaluation),"family_support":family_support,"regime_statistics":regime_stats,"calibration_counts":{k:len(v)for k,v in grouped.items()},"calibration_ranks":ranks,"safety_factors":factors,"optimistic_cases":len(miss_results),"runtime_active":False,"hardware_approved":False,"project_complete":False},"policy":policy,"claims":{"demonstrated":"Cumulative metered adaptive pilots, disjoint finite-sample work calibration, exact binomial population evaluation, and fail-closed optimistic misses across three analytical contact generators.","not_demonstrated":"Exchangeability beyond these generators, exact conditional conformal coverage, real environments, friction, wall-clock latency, simulator transfer, hardware, or deployment authority."}}
 (ROOT/"data"/"round-221-adaptive-pilot-calibration.json").write_bytes(canonical({"policy":policy,"source":source,"calibration":calibration,"ranks":ranks}));(ROOT/"data"/"round-221-adaptive-pilot-forecast.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

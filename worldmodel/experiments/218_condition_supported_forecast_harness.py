"""Round 218 condition-supported residual forecast Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.condition_supported_forecast import condition_signature,fit_support_envelope,signature_supported,solve_with_condition_support
from src.contracts import ContractValidationError
from src.deadline_contact_solver import solve_with_term_budget
from src.residual_progress_forecast import pilot_trace,raw_sweep_forecast
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def graph(contacts,kind,seed,mass_low=.3,mass_high=2.5,compliance=None):
 rng=np.random.default_rng(seed)
 if kind=="tree":bodies=contacts;edges=[(None,0)]+[((i-1)//2,i)for i in range(1,bodies)];regularizer=0. if compliance is None else compliance
 elif kind=="grid":
  side=math.ceil(math.sqrt(contacts));bodies=side*side;pool=[]
  for y in range(side):
   for x in range(side):
    i=y*side+x
    if x+1<side:pool.append((i,i+1))
    if y+1<side:pool.append((i,i+side))
  edges=[(None,0)]+pool[:contacts-1];regularizer=1e-5 if compliance is None else compliance
 else:raise ValueError("unknown graph")
 j=np.zeros((contacts,bodies))
 for row,(a,b)in enumerate(edges):
  if a is not None:j[row,a]=-1
  j[row,b]=1
 masses=rng.uniform(mass_low,mass_high,bodies);matrix=.02*j@np.diag(1/masses)@j.T+regularizer*np.eye(contacts);rhs=rng.uniform(-.04,.06,contacts);return(*dense_to_csr(matrix),rhs)
def star(contacts,seed):
 rng=np.random.default_rng(seed);j=np.zeros((contacts,contacts+1));j[0,0]=1
 for i in range(1,contacts):j[i,0]=-1;j[i,i]=1
 matrix=.02*j@j.T+1e-5*np.eye(contacts);return(*dense_to_csr(matrix),rng.uniform(-.04,.06,contacts))
def main():
 omega=1.6;tolerance=1e-10;pilot=20;source=[];signatures=[];ratios=[]
 designs=((16,"tree",.3,2.5,None),(16,"grid",.3,2.5,1e-4),(16,"grid",.3,2.5,1e-5),(32,"tree",.3,2.5,None),(32,"grid",.3,2.5,1e-4),(32,"grid",.3,2.5,1e-5))
 for index,(n,kind,lo,hi,comp)in enumerate(designs):
  r,c,v,b=graph(n,kind,21810+index,lo,hi,comp);signature=condition_signature(r,c,v);complete=solve_with_term_budget(r,c,v,b,2_000_000,tolerance,omega);_,trace=pilot_trace(r,c,v,b,pilot,omega);raw=raw_sweep_forecast(trace,tolerance);ratio=1. if complete["status"]!="converged_contact_solution"or math.isinf(raw)or raw<=pilot else max(0.,(complete["sweeps_used"]-pilot)/(raw-pilot));ratios.append(ratio);signatures.append(signature);source.append({"design":designs[index],"signature":signature,"actual_sweeps":complete["sweeps_used"],"raw_forecast_sweeps":None if math.isinf(raw)else raw,"remaining_work_ratio":ratio})
 envelope=fit_support_envelope(signatures,.1);factor=max(1.,1.1*max(ratios));source_safe=all(pilot+math.ceil(factor*(x["raw_forecast_sweeps"]-pilot))>=x["actual_sweeps"]for x in source if x["raw_forecast_sweeps"]is not None)
 er,ec,ev,eb=graph(16,"tree",21850,.4,2.2,None);easy=solve_with_condition_support(er,ec,ev,eb,100_000,pilot,omega,factor,envelope,tolerance);easy2=solve_with_condition_support(er,ec,ev,eb,100_000,pilot,omega,factor,envelope,tolerance)
 hr,hc,hv,hb=graph(32,"grid",21851,.4,2.2,5e-5);tight=solve_with_condition_support(hr,hc,hv,hb,20_000,pilot,omega,factor,envelope,tolerance);recovered=solve_with_condition_support(hr,hc,hv,hb,2_000_000,pilot,omega,factor,envelope,tolerance)
 sr,sc,sv,sb=star(16,21852);unsupported_degree=solve_with_condition_support(sr,sc,sv,sb,100_000,pilot,omega,factor,envelope,tolerance)
 dr,dc,dv,db=graph(16,"tree",21853,.3,2.5,None);dv2=dv.copy();row=0;diag=np.flatnonzero(dc[dr[row]:dr[row+1]]==row)[0]+dr[row];dv2[diag]*=1000;unsupported_spread=solve_with_condition_support(dr,dc,dv2,db,100_000,pilot,omega,factor,envelope,tolerance)
 accepted=[easy,recovered];max_res=max(max(x["projected_residual"],x["primal_violation"],x["dual_violation"],x["complementarity_residual"])for x in accepted)if all(x["status"]=="converged_contact_solution"for x in accepted)else math.inf
 deterministic=easy["condition_signature"]==easy2["condition_signature"]and easy["status"]==easy2["status"]and easy["terms_used"]==easy2["terms_used"]and np.array_equal(easy["impulses"],easy2["impulses"])
 gates=[("source_signatures_inside_frozen_envelope",all(signature_supported(x,envelope)for x in signatures)),("zero_source_forecast_underestimation",source_safe),("supported_heldout_easy_case_converges",easy["status"]=="converged_contact_solution"and easy["condition_supported"]),("supported_heldout_hard_case_refuses_tight_budget",tight["status"]=="abstained_predicted_budget"),("supported_hard_case_recovers_with_more_terms",recovered["status"]=="converged_contact_solution"),("unsupported_high_degree_graph_refused_before_pilot",unsupported_degree["status"]=="abstained_unsupported_condition"and unsupported_degree["terms_used"]==0),("unsupported_diagonal_spread_refused_before_pilot",unsupported_spread["status"]=="abstained_unsupported_condition"and unsupported_spread["terms_used"]==0),("all_abstentions_expose_no_contact_state",all(x["impulses"]is None and x["dual"]is None for x in(tight,unsupported_degree,unsupported_spread))),("accepted_constraint_residuals_bounded",max_res<=1e-8),("term_accounting_exact_and_bounded",all(x["terms_used"]<=x["term_budget"]for x in(easy,tight,recovered,unsupported_degree,unsupported_spread))),("deterministic_signature_and_replay",deterministic),("invalid_support_envelope_refused",reject(lambda:solve_with_condition_support(er,ec,ev,eb,100_000,pilot,omega,factor,{"bad":{}},tolerance))),("condition_support_is_nongranting",all(not x["authority"]["runtime_active"]and not x["authority"]["hardware_approved"]for x in(easy,tight,recovered,unsupported_degree,unsupported_spread)))]
 evidence={"round":218,"title":"Condition-supported residual forecasting","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_graphs":len(source),"support_margin":.1,"safety_factor":factor,"easy_terms":easy["terms_used"],"tight_terms":tight["terms_used"],"tight_budget":tight["term_budget"],"recovery_terms":recovered["terms_used"],"unsupported_degree":unsupported_degree["condition_signature"],"unsupported_spread":unsupported_spread["condition_signature"],"maximum_accepted_constraint_residual":max_res,"runtime_active":False,"hardware_approved":False,"project_complete":False},"support_envelope":envelope,"calibration":source,"claims":{"demonstrated":"Observable dimensionless CSR condition support, source-only forecast calibration, held-out in-support budget behavior, and zero-work no-state refusal for two explicit out-of-support shifts.","not_demonstrated":"That the box interior guarantees convergence, calibrated deadline probabilities, arbitrary condition shifts, friction, wall-clock real time, simulator transfer, hardware, or deployment authority."}}
 (ROOT/"data"/"round-218-condition-support-calibration.json").write_bytes(canonical({"support_envelope":envelope,"safety_factor":factor,"source":source}));(ROOT/"data"/"round-218-condition-supported-forecast.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

"""Round 216 deadline-aware sparse contact solver Gauntlet."""
import json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.deadline_contact_solver import solve_with_term_budget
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
 masses=rng.uniform(.4,1.8,bodies);a=.02*j@np.diag(1/masses)@j.T+compliance*np.eye(contacts);rhs=rng.uniform(-.04,.06,contacts);return(*dense_to_csr(a),rhs)
def main():
 candidates=[1.,1.2,1.4,1.6,1.8];calibration=[]
 for omega in candidates:
  records=[]
  for index,(n,kind)in enumerate(((16,"tree"),(16,"grid"),(32,"tree"),(32,"grid"))):
   r,c,v,b=graph(n,kind,21610+index);result=solve_with_term_budget(r,c,v,b,2_000_000,omega=omega);records.append({"contacts":n,"kind":kind,"status":result["status"],"sweeps":result["sweeps_used"],"residual":result["projected_residual"]})
  calibration.append({"omega":omega,"all_converged":all(x["status"]=="converged_contact_solution"for x in records),"total_sweeps":sum(x["sweeps"]for x in records),"worst_sweeps":max(x["sweeps"]for x in records),"records":records})
 eligible=[x for x in calibration if x["all_converged"]];selected=min(eligible,key=lambda x:(x["worst_sweeps"],x["total_sweeps"],x["omega"]));omega=selected["omega"]
 er,ec,ev,eb=graph(32,"tree",21650);easy=solve_with_term_budget(er,ec,ev,eb,200_000,omega=omega);easy_repeat=solve_with_term_budget(er,ec,ev,eb,200_000,omega=omega)
 hr,hc,hv,hb=graph(64,"grid",21651);hard=solve_with_term_budget(hr,hc,hv,hb,100_000,omega=omega);recovered=solve_with_term_budget(hr,hc,hv,hb,20_000_000,omega=omega)
 perturbed=hb+1e-4*np.random.default_rng(21652).normal(size=len(hb));cold=solve_with_term_budget(hr,hc,hv,perturbed,20_000_000,omega=omega);warm=solve_with_term_budget(hr,hc,hv,perturbed,20_000_000,omega=omega,initial=recovered["impulses"])
 accepted=[easy,recovered,cold,warm];max_constraint=max(max(x["projected_residual"],x["primal_violation"],x["dual_violation"],x["complementarity_residual"])for x in accepted)
 deterministic=easy["status"]==easy_repeat["status"]and easy["sweeps_used"]==easy_repeat["sweeps_used"]and easy["terms_used"]==easy_repeat["terms_used"]and easy["projected_residual"]==easy_repeat["projected_residual"]and np.array_equal(easy["impulses"],easy_repeat["impulses"])
 gates=[("relaxation_selected_on_calibration_graphs_only",selected in calibration and omega in candidates),("easy_heldout_graph_converges_within_budget",easy["status"]=="converged_contact_solution"),("hard_heldout_graph_abstains_under_tight_budget",hard["status"]=="abstained_solver_budget"),("abstention_exposes_no_partial_contact_state",hard["impulses"]is None and hard["dual"]is None),("larger_budget_recovers_same_hard_case",recovered["status"]=="converged_contact_solution"),("all_accepted_constraints_bounded",max_constraint<=1e-8),("term_accounting_never_exceeds_budget",all(x["terms_used"]<=x["term_budget"]for x in[easy,hard,recovered,cold,warm])),("deterministic_budgeted_replay",deterministic),("warm_start_is_compatible_and_not_slower",warm["status"]=="converged_contact_solution"and warm["sweeps_used"]<=cold["sweeps_used"]),("invalid_and_subsweep_budgets_refused",reject(lambda:solve_with_term_budget(er,ec,ev,eb,0,omega=omega))and reject(lambda:solve_with_term_budget(er,ec,ev,eb,len(ev)-1,omega=omega))),("budgeted_solver_is_nongranting",all(not x["authority"]["runtime_active"]and not x["authority"]["hardware_approved"]for x in[easy,hard,recovered]))]
 evidence={"round":216,"title":"Deadline-aware contact solver","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"selected_omega":omega,"easy_terms_used":easy["terms_used"],"easy_budget":easy["term_budget"],"hard_tight_terms_used":hard["terms_used"],"hard_tight_budget":hard["term_budget"],"hard_tight_residual":hard["projected_residual"],"hard_recovery_terms_used":recovered["terms_used"],"hard_recovery_budget":recovered["term_budget"],"hard_recovery_residual":recovered["projected_residual"],"cold_sweeps":cold["sweeps_used"],"warm_sweeps":warm["sweeps_used"],"maximum_accepted_constraint_residual":max_constraint,"runtime_active":False,"hardware_approved":False,"project_complete":False},"calibration":calibration,"claims":{"demonstrated":"Calibration-only relaxation selection, deterministic sparse-term deadlines, safe no-partial-state abstention, budget-monotone recovery, accepted residual bounds, exact accounting, warm starts, and nongranting outputs.","not_demonstrated":"Wall-clock deadlines, scheduler isolation, real-time robotics latency, universal graph convergence, friction, simulator transfer, hardware, or deployment authority."}}
 (ROOT/"data"/"round-216-deadline-calibration.json").write_bytes(canonical({"candidates":calibration,"selected_omega":omega}));(ROOT/"data"/"round-216-deadline-aware-contact-solver.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

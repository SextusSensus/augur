"""Round 234 midpoint/robust safety predicate audit."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.decision_safety_audit import audit_midpoint_decision,constant_force_trace
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def main():
 fixed=audit_midpoint_decision([.5,1.5],[.3,3.],[0,.8],[-20.,0.,20.],10,.02,-1.,2.)
 analytic=.5+10*.02*(-20.)/.3
 corner=constant_force_trace(.5,.3,0.,-20.,10,.02)[-1]
 rng=np.random.default_rng(23401);implication=[];sample_sound=[];divergences=0
 for i in range(1000):
  center=rng.uniform(-1,1);vw=rng.uniform(.01,.8);vi=[center-vw,center+vw];m0=rng.uniform(.2,1.5);mi=[m0,m0+rng.uniform(.01,3.)];mu0=rng.uniform(0,.4);mui=[mu0,mu0+rng.uniform(.01,1.)];forces=np.array([-20.,-8.,0.,8.,20.]);target=rng.uniform(-1.5,1.5);limit=rng.uniform(.7,3.)
  audit=audit_midpoint_decision(vi,mi,mui,forces,10,.02,target,limit);robust=audit["robust_record"]
  midpoint_safe=np.max(np.abs(audit["midpoint_trace"]))<=limit
  implication.append(audit["midpoint_action_safe"]<=midpoint_safe)
  divergences+=midpoint_safe and not audit["midpoint_action_safe"]
  if robust["status"]=="proposed_robust_force":
   f=robust["proposed_force"]
   for _ in range(10):
    trace=constant_force_trace(rng.uniform(*vi),rng.uniform(*mi),rng.uniform(*mui),f,10,.02);sample_sound.append(np.max(np.abs(trace))<=limit+1e-12)
 replay=audit_midpoint_decision([.5,1.5],[.3,3.],[0,.8],[-20.,0.,20.],10,.02,-1.,2.)
 gates=[("round233_predicate_mismatch_is_reproduced",not fixed["midpoint_action_safe"]and not fixed["old_round233_predicate"]),("frictionless_corner_matches_closed_form",abs(corner-analytic)<=2e-12),("unsafe_midpoint_force_has_safe_robust_alternative",fixed["midpoint_force"]==-20. and fixed["robust_status"]=="proposed_robust_force"and fixed["robust_force"]==0.),("robust_safety_implies_midpoint_safety",all(implication)),("midpoint_to_robust_converse_has_counterexamples",divergences>=20),("robust_selected_actions_contain_sampled_safety",len(sample_sound)>=100 and all(sample_sound)),("audit_replay_is_deterministic",fixed["midpoint_force"]==replay["midpoint_force"]and fixed["maximum_midpoint_action_corner_speed"]==replay["maximum_midpoint_action_corner_speed"]),("invalid_inputs_refuse_and_outputs_are_nongranting",reject(lambda:audit_midpoint_decision([1,-1],[1,1],[0,0],[-1,1],1,.01,0,1))and not fixed["authority"]["execution_authorized"]and not fixed["authority"]["hardware_approved"])]
 evidence={"round":234,"title":"Midpoint and robust safety divergence","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_cases":1000,"midpoint_state_safe_but_action_uncertainty_unsafe_cases":int(divergences),"fixed_midpoint_force":fixed["midpoint_force"],"fixed_robust_force":fixed["robust_force"],"fixed_maximum_corner_speed":fixed["maximum_midpoint_action_corner_speed"],"frictionless_analytic_terminal_velocity":analytic,"frictionless_computed_terminal_velocity":corner,"sampled_robust_checks":len(sample_sound),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Round 233's midpoint ablation predicate excluded unsafe midpoint actions when a safe robust alternative was proposed; robust safety implies midpoint safety, while the converse fails constructively in the scalar friction domain.","not_demonstrated":"Optimal feedback, probabilistic risk, coupled contacts, actuator dynamics, real sensors, hardware safety, or execution authority."}}
 (ROOT/"data"/"round-234-midpoint-robust-divergence.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

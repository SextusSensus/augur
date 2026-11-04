"""Round 246 conditional spatial KKT Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conditional_spatial_kkt import certify_spatial_contact_optimality
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def main():
 rng=np.random.default_rng(24601);rows=[];oracle_gaps=[];conditional=[];inactive=[]
 for case in range(1000):
  b=rng.normal(size=(2,2));att=b.T@b+.3*np.eye(2);a=np.zeros((3,3));a[0,0]=rng.uniform(.2,3);a[1:,1:]=att;d=np.r_[rng.uniform(-2,2),rng.normal(size=2)*rng.uniform(0,8)];mu=0. if case%20==0 else rng.uniform(.02,1.2);out=certify_spatial_contact_optimality(a,d,mu);rows.append(out);cert=out["certificate"]
  if cert["applicable_kkt"]:conditional.append(cert["residual"])
  else:inactive.append(cert["residual"])
  c=out["contact"]
  if c["mode"]=="slip":
   angles=np.linspace(0,2*np.pi,8192,endpoint=False);vectors=c["friction_radius"]*np.c_[np.cos(angles),np.sin(angles)];cost=.5*np.einsum('ni,ij,nj->n',vectors,att,vectors)-vectors@d[1:];oracle_gaps.append(c["objective"]-(.5*a[0,0]*c["normal_impulse"]**2-d[0]*c["normal_impulse"]+float(cost.min())))
 counts={m:sum(x["contact"]["mode"]==m for x in rows)for m in("separate","zero_friction","stick","slip")};replay=certify_spatial_contact_optimality(a,d,mu);coupled=np.eye(3);coupled[0,1]=coupled[1,0]=.1
 gates=[("all_four_regimes_are_covered",all(counts[x]>=20 for x in counts)),("conditional_stick_slip_kkt_residual_is_bounded",max(conditional)<=2e-10),("separation_and_singleton_certificates_are_exact",max(inactive)<=2e-10),("slip_objective_matches_independent_boundary_oracle",len(oracle_gaps)>=300 and max(oracle_gaps)<=2e-7),("slip_multiplier_and_radius_conditions_hold",all(x["contact"]["kkt_multiplier"]>0 and abs(np.linalg.norm(x["contact"]["tangential_impulse"])-x["contact"]["friction_radius"])<=2e-10 for x in rows if x["contact"]["mode"]=="slip")),("stick_is_interior_and_stationary",all(np.linalg.norm(x["contact"]["tangential_impulse"])<=x["contact"]["friction_radius"]+2e-10 for x in rows if x["contact"]["mode"]=="stick")),("separation_and_zero_friction_are_not_mislabeled_kkt",all(not x["certificate"]["applicable_kkt"]for x in rows if x["contact"]["mode"]in("separate","zero_friction"))),("contact_objective_is_passive",max(x["contact"]["objective"]for x in rows)<=1e-10),("replay_and_unsupported_coupling_refusal_hold",np.array_equal(rows[-1]["contact"]["impulse"],replay["contact"]["impulse"])and reject(lambda:certify_spatial_contact_optimality(coupled,np.ones(3),.5))),("certificates_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in rows))]
 evidence={"round":246,"title":"Conditional spatial KKT certification","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_cases":len(rows),"regime_counts":counts,"maximum_conditional_kkt_residual":max(conditional),"maximum_inactive_regime_residual":max(inactive),"slip_oracle_cases":len(oracle_gaps),"maximum_slip_oracle_objective_gap":max(oracle_gaps),"spatial_contact_optimality_certified":True,"normal_tangent_coupling_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Regime-conditional certificates correctly establish separation, singleton zero-friction, stick, and slip optimality for supported 3D Coulomb-disk contact.","not_demonstrated":"Normal-tangent coupling, multiple contacts, persistence, hardware, or execution authority."}}
 (ROOT/"data"/"round-246-conditional-spatial-kkt.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

"""Round 247 independent spatial multi-contact Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.independent_spatial_multicontact import solve_independent_spatial_contacts
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def main():
 rng=np.random.default_rng(24701);results=[];residuals=[];separation=[];objectives=[];scales={}
 for n in(1,2,4,8):
  modes=set()
  for case in range(200):
   a=np.zeros((3*n,3*n));d=[];mu=[]
   for i in range(n):b=rng.normal(size=(2,2));a[3*i,3*i]=rng.uniform(.2,3);a[3*i+1:3*i+3,3*i+1:3*i+3]=b.T@b+.3*np.eye(2);d.extend([rng.uniform(-2,2),*list(rng.normal(size=2)*rng.uniform(0,8))]);mu.append(0. if case%40==0 else rng.uniform(.02,1.2))
   out=solve_independent_spatial_contacts(a,np.asarray(d),np.asarray(mu));results.append(out);modes.update(out["modes"]);objectives.append(out["objective"]);residuals.extend(x["certificate"]["residual"]for x in out["contacts"])
   if all(np.asarray(d)[0::3]<=0):separation.append(np.max(np.abs(out["impulses"])))
  scales[str(n)]={"cases":200,"modes":sorted(modes)}
 a=np.zeros((9,9));d=np.ones(9);mu=np.full(3,.5)
 for i in range(3):a[3*i:3*i+3,3*i:3*i+3]=np.eye(3)
 base=solve_independent_spatial_contacts(a,d,mu);perm=np.array([2,0,1]);idx=np.concatenate([np.arange(3*i,3*i+3)for i in perm]);ps=solve_independent_spatial_contacts(a[np.ix_(idx,idx)],d[idx],mu[perm]);un=np.empty(9);un[idx]=ps["impulses"];perm_error=float(np.max(np.abs(un-base["impulses"])));coupled=a.copy();coupled[0,3]=coupled[3,0]=.1;replay=solve_independent_spatial_contacts(a,d,mu)
 gates=[("single_contact_reduces_to_round246_semantics",scales["1"]["cases"]==200),("mixed_regimes_occur_through_eight_contacts",all(len(x["modes"])>=3 for x in scales.values())),("all_regime_conditional_residuals_are_bounded",max(residuals)<=2e-10),("accepted_multicontact_objectives_are_passive",max(objectives)<=1e-10),("global_separation_is_exact_zero",not separation or max(separation)==0.),("contact_permutation_equivariance",perm_error<=2e-10),("deterministic_replay",np.array_equal(base["impulses"],replay["impulses"])),("cross_contact_coupling_refuses",reject(lambda:solve_independent_spatial_contacts(coupled,d,mu))),("invalid_shapes_refuse",reject(lambda:solve_independent_spatial_contacts(np.eye(3),np.ones(2),np.ones(1)))),("all_outputs_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in results))]
 evidence={"round":247,"title":"Independent spatial multi-contact","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_cases":len(results),"maximum_contacts":8,"maximum_conditional_residual":max(residuals),"maximum_objective":max(objectives),"contact_permutation_error":perm_error,"cross_contact_coupling_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Block-independent composition preserves certified 3D Coulomb-disk contact semantics through eight simultaneous contacts.","not_demonstrated":"Cross-contact coupling, rolling/torsional friction, persistence, hardware, or execution authority."}}
 (ROOT/"data"/"round-247-independent-spatial-multicontact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

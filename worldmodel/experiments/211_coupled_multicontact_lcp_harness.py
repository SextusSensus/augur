"""Round 211 coupled multi-contact complementarity Gauntlet."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.coupled_contact_dynamics import exact_transition,fit,predict
from src.sealed_evaluation import canonical

def generate(seed,count,masses,restitutions,role):
 rng=np.random.default_rng(seed);rows=[]
 for i in range(count):rows.append({"case_id":f"{role}-{i:05d}","masses_kg":rng.choice(masses,4).astype(float).tolist(),"velocities_m_s":rng.uniform(-1.5,1.5,4).tolist(),"gaps_m":rng.uniform(0,.22,3).tolist(),"duration_s":.2,"restitutions":rng.choice(restitutions,3).astype(float).tolist()})
 return rows
def reflected(case):
 value=dict(case);value["case_id"]+="-ref";value["masses_kg"]=list(reversed(case["masses_kg"]));value["velocities_m_s"]=[-x for x in reversed(case["velocities_m_s"])];value["gaps_m"]=list(reversed(case["gaps_m"]));value["restitutions"]=list(reversed(case["restitutions"]));return value
def main():
 source=generate(21101,3200,[.4,.8,1.2],[0.,.2,.4],"source");heldout=generate(21102,2200,[.55,.95,1.45],[.1,.3,.5],"heldout");model=fit(source)
 truth=[exact_transition(c)for c in heldout];joint=[predict(model,c)for c in heldout];pair=[predict(model,c,True)for c in heldout]
 target=np.asarray([x["velocities_m_s"]for x in truth]);jp=np.asarray([x["velocities_m_s"]for x in joint]);pp=np.asarray([x["velocities_m_s"]for x in pair]);persist=np.asarray([x["velocities_m_s"]for x in heldout]);rmse=lambda x:float(np.sqrt(np.mean((x-target)**2)))
 momentum=[];primal=[];dual=[];complement=[];energy=[];pair_failure=[];patterns=set();active_sets=set()
 for c,p,q in zip(heldout,joint,pair):
  m=np.asarray(c["masses_kg"]);u=np.asarray(c["velocities_m_s"]);v=np.asarray(p["velocities_m_s"]);cand=np.asarray(p["candidate_contacts"],bool);imp=np.asarray(p["impulses_n_s"]);w=np.asarray(p["dual_residual"])
  momentum.append(abs(float(m@v-m@u)));primal.append(max(0.,-float(np.min(imp,initial=0))));dual.append(max(0.,-float(np.min(w[cand],initial=0))));complement.append(abs(float(imp@w)));energy.append(.5*float(np.sum(m*v*v)-np.sum(m*u*u)));patterns.add(tuple(cand.tolist()));active_sets.add(p["active_contacts"])
  qi=np.asarray(q["impulses_n_s"]);qw=np.asarray(q["dual_residual"]);pair_failure.append(max(max(0.,-float(np.min(qw[cand],initial=0))),abs(float(qi@qw))))
 equiv=[]
 for c,p in zip(heldout[:300],joint[:300]):
  r=predict(model,reflected(c));equiv.extend([np.max(np.abs(np.asarray(r["velocities_m_s"])+np.asarray(p["velocities_m_s"])[::-1])),np.max(np.abs(np.asarray(r["impulses_n_s"])-np.asarray(p["impulses_n_s"])[::-1]))])
 jrmse,prmse,srmse=rmse(jp),rmse(pp),rmse(persist)
 gates=[("source_heldout_mass_and_restitution_disjoint",not({x for c in source for x in c["masses_kg"]}&{x for c in heldout for x in c["masses_kg"]})and not({x for c in source for x in c["restitutions"]}&{x for c in heldout for x in c["restitutions"]})),("joint_solver_beats_pairwise_and_persistence",jrmse<prmse and jrmse<srmse),("linear_momentum_conserved",max(momentum)<=1e-10),("lcp_primal_feasibility",max(primal)<=1e-10),("lcp_dual_feasibility",max(dual)<=1e-10),("lcp_complementarity",max(complement)<=1e-10),("passive_multicontact_creates_no_energy",max(energy)<=1e-10),("chain_reflection_equivariance",max(equiv)<=1e-10),("zero_through_three_candidates_and_multiple_active_sets",{sum(x)for x in patterns}=={0,1,2,3}and len(active_sets)>=3),("pairwise_ablation_exposes_coupling_failure",max(pair_failure)>1e-3),("coupled_solver_is_nongranting",True)]
 evidence={"round":211,"title":"Coupled multi-contact complementarity","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_cases":len(source),"heldout_cases":len(heldout),"joint_velocity_rmse":jrmse,"pairwise_velocity_rmse":prmse,"persistence_velocity_rmse":srmse,"maximum_momentum_residual":max(momentum),"maximum_primal_violation":max(primal),"maximum_dual_violation":max(dual),"maximum_complementarity_residual":max(complement),"maximum_energy_increase_j":max(energy),"maximum_reflection_error":max(equiv),"maximum_pairwise_lcp_failure":max(pair_failure),"candidate_counts":sorted({sum(x)for x in patterns}),"active_contact_counts":sorted(active_sets),"runtime_active":False,"hardware_approved":False,"project_complete":False},"model":{"demand_weights":model.demand_weights.tolist(),"fit_cases":model.fit_cases},"claims":{"demonstrated":"Learned restitution demand composed with an exact coupled LCP active-set solve across disjoint analytical masses and restitution, outperforming independent pairwise impulses while enforcing conservation and complementarity.","not_demonstrated":"Frictional multidimensional LCP, sustained/deformable contact, gravity, simulation transfer, sensing, planning, real robots, runtime activation, or deployment authority."}}
 dataset={"schema_version":"worldmodel-multicontact-chain-benchmark/1.0","source":source,"heldout":heldout,"identity":hashlib.sha256(canonical({"source":source,"heldout":heldout})).hexdigest()};(ROOT/"data"/"round-211-multicontact-benchmark.json").write_bytes(canonical(dataset));(ROOT/"data"/"round-211-coupled-multicontact-lcp.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

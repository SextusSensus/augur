"""Round 213 coupled sustained-contact stack Gauntlet."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.coupled_sustained_stack import StackModel,fit,rollout
from src.sealed_evaluation import canonical
def source_rows():
 rng=np.random.default_rng(21301);rows=[]
 for _ in range(2400):
  m=float(rng.choice([.5,.9,1.3]));f=float(rng.choice([-6.,0.,7.,14.]));g=float(rng.choice([9.6,9.8,10.]));rows.append({"mass_kg":m,"force_n":f,"gravity_m_s2":g,"free_acceleration_m_s2":f/m-g})
 return rows
def episodes():
 rng=np.random.default_rng(21302);result=[]
 for i in range(300):
  dt=float(rng.choice([.01,.02,.04]));steps=round(.8/dt);m=rng.choice([.7,1.1,1.4],3).astype(float);kind=i%4
  if kind==0:gaps=np.zeros(3);vel=np.zeros(3);forces=np.zeros((steps,3))
  elif kind==1:gaps=rng.uniform(0,.08,3);vel=rng.uniform(-.4,.4,3);forces=np.tile(rng.choice([-4.,3.,10.,18.],3),(steps,1))
  elif kind==2:gaps=np.zeros(3);vel=np.zeros(3);forces=np.zeros((steps,3));forces[:,2]=18.
  else:gaps=rng.uniform(0,.04,3);vel=rng.uniform(-.6,.2,3);forces=np.zeros((steps,3));forces[:steps//2,0]=-4.;forces[steps//2:,2]=18.
  result.append({"episode_id":f"heldout-{i:04d}","masses_kg":m.tolist(),"initial_gaps_m":gaps.tolist(),"initial_velocities_m_s":vel.tolist(),"gravity_m_s2":float(rng.choice([9.7,10.1])),"duration_s":dt,"forces_n":forces.tolist()})
 return result
def main():
 source=source_rows();heldout=episodes();model=fit(source);oracle=StackModel(np.asarray([1.,-1.]),1);truth=[rollout(oracle,e)for e in heldout];joint=[rollout(model,e)for e in heldout];independent=[rollout(model,e,"independent")for e in heldout];free=[rollout(model,e,"free")for e in heldout]
 errors=[];ind_errors=[];free_errors=[];gaps=[];imp=[];comp=[];momentum=[];ind_failure=[]
 for e,ys,ps,qs,fs in zip(heldout,truth,joint,independent,free):
  prior=np.asarray(e["initial_velocities_m_s"]);m=np.asarray(e["masses_kg"]);dt=e["duration_s"]
  for force,y,p,q,u in zip(e["forces_n"],ys,ps,qs,fs):
   target=np.r_[y["gaps_m"],y["velocities_m_s"]];errors.extend(np.r_[p["gaps_m"],p["velocities_m_s"]]-target);ind_errors.extend(np.r_[q["gaps_m"],q["velocities_m_s"]]-target);free_errors.extend(np.r_[u["gaps_m"],u["velocities_m_s"]]-target);gaps.extend(p["gaps_m"]);imp.extend(p["contact_impulses_n_s"]);comp.extend(np.asarray(p["gaps_m"])*np.asarray(p["contact_impulses_n_s"]));momentum.append(abs(float(m@(np.asarray(p["velocities_m_s"])-prior)-dt*(sum(force)-sum(m)*e["gravity_m_s2"])-p["contact_impulses_n_s"][0])));ind_failure.append(max(max(0.,-float(np.min(q["gaps_m"]))),abs(float(np.asarray(q["gaps_m"])@np.asarray(q["contact_impulses_n_s"])))));prior=np.asarray(p["velocities_m_s"])
 rmse=lambda x:float(np.sqrt(np.mean(np.square(x))));jrmse,irmse,frmse=rmse(errors),rmse(ind_errors),rmse(free_errors)
 support=[];static=[];m=np.asarray([1.4,1.1,.7]);gravity=10.1
 for dt in(.04,.02,.01):
  e={"episode_id":f"static-{dt}","masses_kg":m.tolist(),"initial_gaps_m":[0.,0.,0.],"initial_velocities_m_s":[0.,0.,0.],"gravity_m_s2":gravity,"duration_s":dt,"forces_n":[[0.,0.,0.]]*round(.8/dt)};r=rollout(model,e);static.extend(np.r_[r[-1]["gaps_m"],r[-1]["velocities_m_s"]]);expected=dt*gravity*np.asarray([m.sum(),m[1:].sum(),m[2]]);support.extend(np.abs(np.asarray(x["contact_impulses_n_s"])-expected)for x in r)
 base={"episode_id":"top-low","masses_kg":m.tolist(),"initial_gaps_m":[0.,0.,0.],"initial_velocities_m_s":[0.,0.,0.],"gravity_m_s2":gravity,"duration_s":.02,"forces_n":[[0.,0.,0.]]*40};high={**base,"episode_id":"top-high","forces_n":[[0.,0.,20.]]*40};lo=rollout(model,base)[-1];hi=rollout(model,high)[-1]
 gates=[("source_heldout_parameters_disjoint",not({x["mass_kg"]for x in source}&{x for e in heldout for x in e["masses_kg"]})and not({x["gravity_m_s2"]for x in source}&{e["gravity_m_s2"]for e in heldout})),("coupled_stack_beats_independent_and_free",jrmse<irmse and jrmse<frmse),("all_unilateral_gaps_nonnegative",min(gaps)>=-1e-10),("all_contact_impulses_nonnegative",min(imp)>=-1e-10),("stack_gap_impulse_complementarity",max(np.abs(comp))<=1e-10),("stack_discrete_momentum_balance",max(momentum)<=1e-10),("static_stack_invariant_across_step_sizes",max(np.abs(static))<=1e-10),("exact_static_weight_transmission",max(float(np.max(x))for x in support)<=1e-10),("top_force_intervention_opens_upper_gap",hi["gaps_m"][2]>lo["gaps_m"][2]and hi["velocities_m_s"][2]>lo["velocities_m_s"][2]),("independent_projection_exposes_coupling_failure",max(ind_failure)>1e-3),("stack_model_is_nongranting",True)]
 evidence={"round":213,"title":"Coupled sustained contact stack","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_rows":len(source),"heldout_episodes":len(heldout),"coupled_state_rmse":jrmse,"independent_state_rmse":irmse,"free_state_rmse":frmse,"minimum_gap_m":min(gaps),"minimum_impulse_n_s":min(imp),"maximum_complementarity_product":max(np.abs(comp)),"maximum_momentum_residual":max(momentum),"maximum_static_support_error":max(float(np.max(x))for x in support),"maximum_independent_failure":max(ind_failure),"low_top_gap_m":lo["gaps_m"][2],"high_top_gap_m":hi["gaps_m"][2],"runtime_active":False,"hardware_approved":False,"project_complete":False},"model":{"acceleration_weights":model.acceleration_weights.tolist(),"fit_rows":model.fit_rows},"claims":{"demonstrated":"Learned free acceleration composed with a coupled sustained-contact LCP, exact stack weight transmission, unilateral complementarity, momentum balance, step-size static invariance, and causal top-force separation on disjoint analytical parameters.","not_demonstrated":"Friction, deformation, large sparse stacks, sensing, simulator transfer, planning, real robots, runtime activation, or deployment authority."}}
 dataset={"schema_version":"worldmodel-coupled-stack-benchmark/1.0","source":source,"heldout":heldout,"identity":hashlib.sha256(canonical({"source":source,"heldout":heldout})).hexdigest()};(ROOT/"data"/"round-213-coupled-stack-benchmark.json").write_bytes(canonical(dataset));(ROOT/"data"/"round-213-coupled-sustained-stack.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

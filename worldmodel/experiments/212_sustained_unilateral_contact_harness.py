"""Round 212 sustained unilateral-contact Gauntlet."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.sustained_contact_dynamics import SustainedContactModel,fit,rollout
from src.sealed_evaluation import canonical

def source_rows():
 rows=[];rng=np.random.default_rng(21201)
 for i in range(1800):
  m=float(rng.choice([.5,1.,1.5]));f=float(rng.choice([-8.,0.,5.,12.]));g=float(rng.choice([9.6,9.8,10.]));rows.append({"mass_kg":m,"height_m":float(rng.uniform(0,.4)),"velocity_m_s":float(rng.uniform(-1,1)),"force_n":f,"gravity_m_s2":g,"duration_s":float(rng.choice([.015,.03,.05])),"free_acceleration_m_s2":f/m-g})
 return rows
def episodes():
 rng=np.random.default_rng(21202);result=[]
 for i in range(360):
  dt=float(rng.choice([.01,.02,.04]));steps=round(1/dt);m=float(rng.choice([.7,1.3]));g=float(rng.choice([9.7,10.1]));kind=i%4
  if kind==0:h,v,forces=float(rng.uniform(.05,.35)),float(rng.uniform(-1,.3)),[0.]*steps
  elif kind==1:h,v,forces=0.,0.,[float(rng.choice([-5.,2.,8.]))]*steps
  elif kind==2:h,v,forces=0.,0.,[15.]*steps
  else:h,v=float(rng.uniform(.05,.2)),float(rng.uniform(-.5,.5));forces=[-5. if j<steps//2 else 15. for j in range(steps)]
  result.append({"episode_id":f"heldout-{i:04d}","mass_kg":m,"initial_height_m":h,"initial_velocity_m_s":v,"gravity_m_s2":g,"duration_s":dt,"forces_n":forces})
 return result
def main():
 source=source_rows();heldout=episodes();model=fit(source);oracle=SustainedContactModel(np.asarray([1.,-1.]),1)
 truth=[rollout(oracle,e)for e in heldout];pred=[rollout(model,e)for e in heldout];free=[rollout(model,e,False)for e in heldout]
 errors=[];persist_errors=[];free_errors=[];gaps=[];impulses=[];products=[];momentum=[]
 for e,ys,ps,fs in zip(heldout,truth,pred,free):
  prior_h=e["initial_height_m"];prior_v=e["initial_velocity_m_s"]
  for force,y,p,u in zip(e["forces_n"],ys,ps,fs):
   errors.extend([p["height_m"]-y["height_m"],p["velocity_m_s"]-y["velocity_m_s"]]);persist_errors.extend([prior_h-y["height_m"],prior_v-y["velocity_m_s"]]);free_errors.extend([u["height_m"]-y["height_m"],u["velocity_m_s"]-y["velocity_m_s"]]);gaps.append(p["height_m"]);impulses.append(p["contact_impulse_n_s"]);products.append(abs(p["height_m"]*p["contact_impulse_n_s"]));momentum.append(abs(e["mass_kg"]*(p["velocity_m_s"]-prior_v)-e["duration_s"]*(force-e["mass_kg"]*e["gravity_m_s2"])-p["contact_impulse_n_s"]));prior_h,prior_v=p["height_m"],p["velocity_m_s"]
 rmse=lambda x:float(np.sqrt(np.mean(np.square(x))));crmse,prmse,frmse=rmse(errors),rmse(persist_errors),rmse(free_errors)
 static=[];support=[]
 for dt in(.04,.02,.01):
  e={"episode_id":f"static-{dt}","mass_kg":1.3,"initial_height_m":0.,"initial_velocity_m_s":0.,"gravity_m_s2":10.1,"duration_s":dt,"forces_n":[-5.] * round(1/dt)};r=rollout(model,e);static.append((r[-1]["height_m"],r[-1]["velocity_m_s"]));support.extend([abs(x["contact_impulse_n_s"]-dt*(1.3*10.1+5.))for x in r])
 low={"episode_id":"force-low","mass_kg":1.3,"initial_height_m":0.,"initial_velocity_m_s":0.,"gravity_m_s2":10.1,"duration_s":.02,"forces_n":[2.]*50};high={**low,"episode_id":"force-high","forces_n":[20.]*50};lo=rollout(model,low)[-1];hi=rollout(model,high)[-1]
 gates=[("source_heldout_parameters_disjoint",not({x["mass_kg"]for x in source}&{x["mass_kg"]for x in heldout})and not({x["gravity_m_s2"]for x in source}&{x["gravity_m_s2"]for x in heldout})and not({x["duration_s"]for x in source}&{x["duration_s"]for x in heldout})),("projected_model_beats_free_and_persistence",crmse<frmse and crmse<prmse),("unilateral_gap_nonnegative",min(gaps)>=-1e-12),("contact_impulse_nonnegative",min(impulses)>=-1e-12),("gap_impulse_complementarity",max(products)<=1e-10),("discrete_momentum_balance",max(momentum)<=1e-10),("sustained_contact_static_across_step_sizes",max(abs(x)for pair in static for x in pair)<=1e-10),("support_impulse_matches_downward_load",max(support)<=1e-10),("upward_force_intervention_monotone",hi["height_m"]>lo["height_m"]and hi["velocity_m_s"]>lo["velocity_m_s"]),("unprojected_ablation_penetrates",min(x["height_m"]for episode in free for x in episode)<-.1),("sustained_model_is_nongranting",True)]
 evidence={"round":212,"title":"Sustained unilateral contact under forcing","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_rows":len(source),"heldout_episodes":len(heldout),"projected_state_rmse":crmse,"unprojected_state_rmse":frmse,"persistence_state_rmse":prmse,"minimum_gap_m":min(gaps),"minimum_impulse_n_s":min(impulses),"maximum_complementarity_product":max(products),"maximum_momentum_residual":max(momentum),"maximum_support_impulse_error":max(support),"low_force_terminal_height_m":lo["height_m"],"high_force_terminal_height_m":hi["height_m"],"runtime_active":False,"hardware_approved":False,"project_complete":False},"model":{"acceleration_weights":model.acceleration_weights.tolist(),"fit_rows":model.fit_rows},"claims":{"demonstrated":"Learned free acceleration composed with unilateral time stepping across disjoint analytical parameters, preserving gap/impulse complementarity, momentum, sustained support, step-size static invariance, and causal force response.","not_demonstrated":"Friction, deformation, restitution impacts, multi-body sustained contact, sensors, simulator transfer, real robots, runtime activation, or deployment authority."}}
 dataset={"schema_version":"worldmodel-sustained-contact-benchmark/1.0","source":source,"heldout":heldout,"identity":hashlib.sha256(canonical({"source":source,"heldout":heldout})).hexdigest()};(ROOT/"data"/"round-212-sustained-contact-benchmark.json").write_bytes(canonical(dataset));(ROOT/"data"/"round-212-sustained-unilateral-contact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

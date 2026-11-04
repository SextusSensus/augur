"""Round 227 speed-supported PyBullet native parity Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.engine_parity_support import assess_speed_support,calibrate_speed_support
from src.pybullet_native_contact import native_pybullet_sphere_contact,predict_normal_first_sphere_contact
from src.sealed_evaluation import canonical
DTS=(1/120,1/240,1/480);TARGET=.005
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def classification(impulse,mu,tol=1e-8):
 n,t=impulse
 if n<=tol:return"separation"
 return"slip"if abs(abs(t)-mu*n)<=tol else"stick"
def main():
 source=[]
 for di,dt in enumerate(DTS):
  rng=np.random.default_rng(22700+di)
  for i,speed in enumerate(np.linspace(.1,2.,40)):
   mass=rng.uniform(.5,2.);radius=rng.uniform(.35,.8);native=native_pybullet_sphere_contact(mass,radius,-speed,0.,.5,timestep=dt);source.append({"role":"source","seed":22700+di,"index":i,"timestep_seconds":dt,"residual_normal_speed":abs(native["linear_velocity_tangent_normal"][1])})
 policy=calibrate_speed_support(source,TARGET,.05);evaluation=[]
 for di,dt in enumerate(DTS):
  rng=np.random.default_rng(22800+di)
  for i,speed in enumerate(np.linspace(.1,2.,60)):
   mass=rng.uniform(.5,2.);radius=rng.uniform(.35,.8);mu=rng.uniform(.15,.9);mode=i%3;normal=mass*speed;att=3.5/mass
   if mode==0:vt=0.;expected="stick"
   elif mode==1:vt=(-1 if i%2 else 1)*.45*mu*normal*att;expected="stick"
   else:vt=(-1 if i%2 else 1)*1.8*mu*normal*att;expected="slip"
   model=predict_normal_first_sphere_contact(mass,radius,-speed,vt,mu);native=native_pybullet_sphere_contact(mass,radius,-speed,vt,mu,timestep=dt);assessment=assess_speed_support(speed,dt,policy);normal_error=abs(native["normal_impulse"]-model["normal_impulse"])/model["normal_impulse"];full_error=float(np.linalg.norm(native["impulse"]-model["impulse"])/np.linalg.norm(model["impulse"]));surface=max(np.max(np.abs(native["linear_velocity_tangent_normal"]-model["linear_velocity_tangent_normal"])),radius*abs(native["angular_velocity_y"]-model["angular_velocity_y"]))/max(speed,abs(vt),1e-9);evaluation.append({"role":"evaluation","seed":22800+di,"index":i,"timestep_seconds":dt,"speed":speed,"expected":expected,"model_class":classification(model["impulse"],mu),"native_class":classification(native["impulse"],mu),"normal_error":normal_error,"full_error":full_error,"surface_error":float(surface),"residual_speed":abs(native["linear_velocity_tangent_normal"][1]),"assessment":assessment})
 by_dt={};supported=[];unsupported=[]
 for dt in DTS:
  rows=[x for x in evaluation if x["timestep_seconds"]==dt];yes=[x for x in rows if x["assessment"]["parity_supported"]];no=[x for x in rows if not x["assessment"]["parity_supported"]];supported.extend(yes);unsupported.extend(no);entry=next(x for x in policy["timesteps"].values()if x["timestep_seconds"]==dt);by_dt[repr(dt)]={"cases":len(rows),"supported":len(yes),"support_fraction":len(yes)/len(rows),"minimum_closing_speed":entry["minimum_closing_speed"],"residual_upper":entry["residual_speed_upper"],"maximum_supported_normal_error":max(x["normal_error"]for x in yes),"maximum_supported_full_error":max(x["full_error"]for x in yes),"maximum_supported_surface_error":max(x["surface_error"]for x in yes),"maximum_all_residual_speed":max(x["residual_speed"]for x in rows)}
 ratios=[x["minimum_closing_speed"]/x["timestep_seconds"]for x in policy["timesteps"].values()];deterministic=all(assess_speed_support(x["speed"],x["timestep_seconds"],policy)==x["assessment"]for x in evaluation);roles_disjoint={x["seed"]for x in source}.isdisjoint({x["seed"]for x in evaluation})
 gates=[("source_and_evaluation_roles_are_disjoint",roles_disjoint),("at_least_half_of_each_timestep_population_is_supported",all(x["support_fraction"]>=.5 for x in by_dt.values())),("all_supported_normal_full_and_surface_errors_bounded",all(x["normal_error"]<=TARGET and x["full_error"]<=TARGET and x["surface_error"]<=TARGET for x in supported)),("unsupported_cases_expose_no_parity_record",len(unsupported)>0 and all(x["assessment"]["status"]=="abstained_native_parity_unsupported"and x["assessment"]["parity_record"]is None for x in unsupported)),("source_residual_bounds_cover_all_evaluation_residuals",all(x["maximum_all_residual_speed"]<=x["residual_upper"] for x in by_dt.values())),("model_and_native_regime_classification_are_exact",all(x["model_class"]==x["expected"]and x["native_class"]==x["expected"]for x in evaluation)),("support_threshold_scales_with_timestep",max(ratios)/min(ratios)<=1.01),("support_dispatch_is_deterministic",deterministic),("unknown_timestep_and_invalid_calibration_refused",reject(lambda:assess_speed_support(1.,1/100,policy))and reject(lambda:calibrate_speed_support([],TARGET,.05))),("support_layer_is_nongranting",all(not x["assessment"]["authority"]["runtime_active"]and not x["assessment"]["authority"]["hardware_approved"]for x in evaluation))]
 evidence={"round":227,"title":"Speed-supported PyBullet native parity","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_cases":len(source),"evaluation_cases":len(evaluation),"supported_cases":len(supported),"unsupported_cases":len(unsupported),"target_relative_error":TARGET,"per_timestep":by_dt,"threshold_timestep_ratio_spread":max(ratios)/min(ratios),"maximum_supported_normal_error":max(x["normal_error"]for x in supported),"maximum_supported_full_error":max(x["full_error"]for x in supported),"maximum_supported_surface_error":max(x["surface_error"]for x in supported),"runtime_active":False,"hardware_approved":False,"project_complete":False},"policy":policy,"claims":{"demonstrated":"A source-frozen timestep/speed support contract converts PyBullet's absolute residual resolution into conditional native-parity claims while leaving the normal-first physical model unchanged and withholding unsupported comparison records.","not_demonstrated":"Probabilistic coverage, other PyBullet settings/builds, multi-contact parity, other engines, real-time latency, hardware, or deployment authority."}}
 (ROOT/"data"/"round-227-speed-support-calibration.json").write_bytes(canonical({"policy":policy,"source":source}));(ROOT/"data"/"round-227-speed-supported-native-parity.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

"""Round 228 dimensioned PyBullet displacement-resolution support Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.engine_parity_support import assess_displacement_support,calibrate_displacement_support
from src.pybullet_native_contact import native_pybullet_sphere_contact,predict_normal_first_sphere_contact
from src.sealed_evaluation import canonical
DTS=(1/120,1/240,1/480);TARGET=.005
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def classify(impulse,mu,tol=1e-8):
 return"slip"if impulse[0]>tol and abs(abs(impulse[1])-mu*impulse[0])<=tol else"stick"
def main():
 source=[]
 for di,dt in enumerate(DTS):
  rng=np.random.default_rng(22700+di)
  for i,speed in enumerate(np.linspace(.1,2.,40)):
   native=native_pybullet_sphere_contact(rng.uniform(.5,2.),rng.uniform(.35,.8),-speed,0.,.5,timestep=dt);source.append({"seed":22700+di,"index":i,"timestep_seconds":dt,"residual_normal_speed":abs(native["linear_velocity_tangent_normal"][1])})
 policy=calibrate_displacement_support(source,TARGET,.05);source_delta=[x["residual_normal_speed"]*x["timestep_seconds"]for x in source];evaluation=[]
 for di,dt in enumerate(DTS):
  rng=np.random.default_rng(22900+di)
  for i,speed in enumerate(np.linspace(.1,2.,60)):
   mass=rng.uniform(.5,2.);radius=rng.uniform(.35,.8);mu=rng.uniform(.15,.9);normal=mass*speed;att=3.5/mass;mode=i%3;vt=0. if mode==0 else(-1 if i%2 else 1)*(.45 if mode==1 else 1.8)*mu*normal*att;expected="slip"if mode==2 else"stick";model=predict_normal_first_sphere_contact(mass,radius,-speed,vt,mu);native=native_pybullet_sphere_contact(mass,radius,-speed,vt,mu,timestep=dt);assessment=assess_displacement_support(speed,dt,policy);normal_error=abs(native["normal_impulse"]-model["normal_impulse"])/model["normal_impulse"];full_error=float(np.linalg.norm(native["impulse"]-model["impulse"])/np.linalg.norm(model["impulse"]));surface=max(np.max(np.abs(native["linear_velocity_tangent_normal"]-model["linear_velocity_tangent_normal"])),radius*abs(native["angular_velocity_y"]-model["angular_velocity_y"]))/max(speed,abs(vt),1e-9);evaluation.append({"seed":22900+di,"index":i,"dt":dt,"speed":speed,"expected":expected,"model_class":classify(model["impulse"],mu),"native_class":classify(native["impulse"],mu),"normal_error":normal_error,"full_error":full_error,"surface_error":float(surface),"residual_displacement":abs(native["linear_velocity_tangent_normal"][1])*dt,"assessment":assessment})
 supported=[x for x in evaluation if x["assessment"]["parity_supported"]];unsupported=[x for x in evaluation if not x["assessment"]["parity_supported"]];per_dt={}
 for dt in DTS:
  rows=[x for x in evaluation if x["dt"]==dt];yes=[x for x in rows if x["assessment"]["parity_supported"]];per_dt[repr(dt)]={"cases":60,"supported":len(yes),"support_fraction":len(yes)/60,"minimum_closing_speed":rows[0]["assessment"]["minimum_closing_speed"],"maximum_supported_error":max(max(x["normal_error"],x["full_error"],x["surface_error"])for x in yes),"maximum_residual_displacement":max(x["residual_displacement"]for x in rows)}
 products=[x["assessment"]["minimum_closing_speed"]*x["dt"]for x in evaluation];deterministic=all(assess_displacement_support(x["speed"],x["dt"],policy)==x["assessment"]for x in evaluation)
 gates=[("source_and_new_evaluation_seeds_are_disjoint",{x["seed"]for x in source}.isdisjoint({x["seed"]for x in evaluation})),("source_residual_displacement_is_invariant_within_one_percent",max(source_delta)/min(source_delta)<=1.01),("at_least_half_of_each_timestep_population_supported",all(x["support_fraction"]>=.5 for x in per_dt.values())),("all_supported_parity_errors_below_target",all(max(x["normal_error"],x["full_error"],x["surface_error"])<=TARGET for x in supported)),("unsupported_cases_withhold_parity_records",len(unsupported)>0 and all(x["assessment"]["parity_record"]is None for x in unsupported)),("source_displacement_bound_covers_new_evaluation",all(x["residual_displacement"]<=policy["residual_displacement_upper"]for x in evaluation)),("model_and_native_regimes_are_exact",all(x["model_class"]==x["expected"]and x["native_class"]==x["expected"]for x in evaluation)),("threshold_has_correct_inverse_timestep_scaling",max(products)/min(products)<=1.01),("dimensioned_dispatch_is_deterministic",deterministic),("unknown_timestep_empty_calibration_and_bad_units_refused",reject(lambda:assess_displacement_support(1.,1/100,policy))and reject(lambda:calibrate_displacement_support([],TARGET,.05))),("dimensioned_support_is_nongranting",all(not x["assessment"]["authority"]["runtime_active"]and not x["assessment"]["authority"]["hardware_approved"]for x in evaluation))]
 evidence={"round":228,"title":"Displacement-resolution native support","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"source_cases":len(source),"new_evaluation_cases":len(evaluation),"supported_cases":len(supported),"unsupported_cases":len(unsupported),"residual_displacement_upper_m":policy["residual_displacement_upper"],"source_displacement_ratio":max(source_delta)/min(source_delta),"threshold_dt_product_ratio":max(products)/min(products),"maximum_supported_error":max(max(x["normal_error"],x["full_error"],x["surface_error"])for x in supported),"per_timestep":per_dt,"runtime_active":False,"hardware_approved":False,"project_complete":False},"policy":policy,"claims":{"demonstrated":"A dimensioned per-step displacement-resolution contract yields correct inverse-timestep native-parity support and bounds disjoint PyBullet comparison errors without changing physical predictions.","not_demonstrated":"Probabilistic coverage, other builds/settings, multi-contact parity, other engines, real-time latency, hardware, or deployment authority."}}
 (ROOT/"data"/"round-228-displacement-support-calibration.json").write_bytes(canonical({"policy":policy,"source":source}));(ROOT/"data"/"round-228-displacement-resolution-support.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

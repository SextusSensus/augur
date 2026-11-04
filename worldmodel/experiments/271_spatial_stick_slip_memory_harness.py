"""Round 271 spatial stick/slip temporal-memory sealed Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.radially_polished_cone_certificate import derive_radially_polished_cone_friction
from src.sealed_evaluation import canonical
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.spatial_stick_slip_memory import initialize_spatial_stick_slip_memory,update_spatial_stick_slip_memory

def basis(n):
 ref=np.eye(3)[int(np.argmin(np.abs(n)))];a=np.cross(n,ref);a/=np.linalg.norm(a);return np.column_stack((a,np.cross(n,a)))
def instant(normals,velocities,normal_impulses=None,slacks=None,mus=None,status="derived_fixture"):
 n=np.asarray(normals,float);v=np.asarray(velocities,float);m=len(n);bs=np.asarray([basis(x/np.linalg.norm(x))for x in n]);g=np.concatenate([bs[k].T@v[k]for k in range(m)])
 return{"status":status,"contact_impulses_normal":np.ones(m)if normal_impulses is None else np.asarray(normal_impulses,float),"tangent_bases_world":bs,"tangent_mobility":np.eye(2*m),"tangent_slip_after_normal":g,"tangent_coordinates":np.zeros(2*m),"cone_slack":np.ones(m)if slacks is None else np.asarray(slacks,float),"friction_coefficients":np.ones(m)if mus is None else np.asarray(mus,float)}
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def population(rng,n):
 b=[];m=[];i=[]
 for _ in range(n):b.append(initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),rng.normal(size=3),rng.normal(size=3)));m.append(rng.uniform(.4,5));x=rng.normal(size=(3,3));i.append(x.T@x+.7*np.eye(3))
 return b,np.asarray(m),np.asarray(i)
def contact(rng,n):
 a,b=rng.choice(n,2,replace=False);return{"body_a":int(a),"body_b":int(b),"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"friction_coefficient":float(rng.uniform(0,1.2))}
def main():
 ids=("c",);z=np.array([[0.,0.,1.]]);state=initialize_spatial_stick_slip_memory(ids);state=update_spatial_stick_slip_memory(state,ids,z,instant(z,[[1e-6,0,0]]),1.);initial_norm=np.linalg.norm(state["contacts"][0]["tangent_displacement_world"]);transport_tangent=[];transport_norm=[]
 for angle in np.linspace(np.pi/200,np.pi/2,100):
  n=np.array([[np.sin(angle),0.,np.cos(angle)]]);state=update_spatial_stick_slip_memory(state,ids,n,instant(n,[[0.,0.,0.]]),.01);d=state["contacts"][0]["tangent_displacement_world"];transport_tangent.append(abs(d@n[0]));transport_norm.append(abs(np.linalg.norm(d)-initial_norm))
 noisy=initialize_spatial_stick_slip_memory(ids);events=[];regimes=[]
 for speed in [1e-6]+[2e-5,8e-6]*50+[4e-5]:
  noisy=update_spatial_stick_slip_memory(noisy,ids,z,instant(z,[[speed,0,0]]),.01);events.append(noisy["contacts"][0]["event"]);regimes.append(noisy["contacts"][0]["regime"])
 slip=initialize_spatial_stick_slip_memory(ids);slip=update_spatial_stick_slip_memory(slip,ids,z,instant(z,[[.1,0,0]],slacks=[0.]),1.);slip=update_spatial_stick_slip_memory(slip,ids,z,instant(z,[[-.1,0,0]],slacks=[0.]),1.);reversal_disp=np.linalg.norm(slip["contacts"][0]["tangent_displacement_world"]);reversal_distance=slip["contacts"][0]["cumulative_slip_distance"]
 zero_friction=update_spatial_stick_slip_memory(initialize_spatial_stick_slip_memory(ids),ids,z,instant(z,[[.1,0,0]],mus=[0.]),.1)
 release=update_spatial_stick_slip_memory(slip,ids,z,instant(z,[[0,0,0]],normal_impulses=[0.]),.1);reenter=update_spatial_stick_slip_memory(release,ids,z,instant(z,[[0,0,0]]),.1);reset=np.linalg.norm(reenter["contacts"][0]["tangent_displacement_world"])
 zi=update_spatial_stick_slip_memory(initialize_spatial_stick_slip_memory(("a","b")),("a","b"),np.repeat(z,2,axis=0),instant(np.repeat(z,2,axis=0),[[1e-6,0,0],[.1,0,0]],slacks=[1.,0.]),.1);perm=np.array([1,0]);pi=instant(np.repeat(z,2,axis=0)[perm],np.array([[1e-6,0,0],[.1,0,0]])[perm],slacks=np.array([1.,0.])[perm]);zp=update_spatial_stick_slip_memory(initialize_spatial_stick_slip_memory(("a","b")),("b","a"),np.repeat(z,2,axis=0)[perm],pi,.1);pm={x:y for x,y in zip(zp["contact_ids"],zp["contacts"])};permutation=max(np.max(np.abs(pm[x]["tangent_displacement_world"]-zi["contacts"][k]["tangent_displacement_world"]))for k,x in enumerate(zi["contact_ids"]))
 rng=np.random.default_rng(27101);counts={x:0 for x in("separate","zero_friction","stick","slip")};real=[]
 for case in range(300):
  nb=int(rng.integers(2,6));b,m,i=population(rng,nb);nc=int(rng.integers(1,min(8,5*nb)+1));c=[contact(rng,nb)for _ in range(nc)];o=derive_radially_polished_cone_friction(b,m,i,c,.5);cid=tuple(f"{case}:{k}"for k in range(nc));normals=np.asarray([x["normal_b_to_a"] for x in c]);memory=update_spatial_stick_slip_memory(initialize_spatial_stick_slip_memory(cid),cid,normals,o,.01);real.append(memory)
  for x in memory["contacts"]:counts[x["regime"]]+=1
 replay=initialize_spatial_stick_slip_memory(ids)
 for speed in [1e-6,2e-5,2e-5,4e-5,.1,-.1]:replay=update_spatial_stick_slip_memory(replay,ids,z,instant(z,[[speed,0,0]],slacks=[1. if speed<4e-5 else 0.]),.1)
 replay2=initialize_spatial_stick_slip_memory(ids)
 for speed in [1e-6,2e-5,2e-5,4e-5,.1,-.1]:replay2=update_spatial_stick_slip_memory(replay2,ids,z,instant(z,[[speed,0,0]],slacks=[1. if speed<4e-5 else 0.]),.1)
 replay_equal=replay["step"]==replay2["step"]and replay["time"]==replay2["time"]and replay["contacts"][0]["regime"]==replay2["contacts"][0]["regime"]and replay["contacts"][0]["event"]==replay2["contacts"][0]["event"]and replay["contacts"][0]["cumulative_slip_distance"]==replay2["contacts"][0]["cumulative_slip_distance"]and np.array_equal(replay["contacts"][0]["tangent_displacement_world"],replay2["contacts"][0]["tangent_displacement_world"])
 engaged=update_spatial_stick_slip_memory(initialize_spatial_stick_slip_memory(ids),ids,z,instant(z,[[0,0,0]]),.1);antipodal=reject(lambda:update_spatial_stick_slip_memory(engaged,ids,-z,instant(-z,[[0,0,0]]),.1));badid=reject(lambda:update_spatial_stick_slip_memory(engaged,("other",),z,instant(z,[[0,0,0]]),.1));abstain=update_spatial_stick_slip_memory(engaged,ids,z,{"status":"abstained","contact_impulses_normal":None},.1);nongrant=all(x["impulses"]is None and not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in real)
 gates=[("minimum_rotation_transport_preserves_tangency_and_norm",max(transport_tangent)<=2e-15 and max(transport_norm)<=2e-15),("stick_speed_hysteresis_prevents_noisy_chatter",regimes[:-1].count("stick")==101 and regimes[-1]=="slip" and sum("to_slip"in x for x in events)==1),("slip_reversal_zero_friction_and_distance_are_distinct",reversal_disp<=2e-15 and abs(reversal_distance-.2)<=2e-15 and zero_friction["contacts"][0]["regime"]=="zero_friction"and np.max(np.abs(zero_friction["contacts"][0]["tangent_displacement_world"]))==0.),("release_and_reentry_reset_tangent_memory",release["contacts"][0]["event"]=="release"and reenter["contacts"][0]["event"]=="enter"and reenter["contacts"][0]["age_steps"]==1 and reset==0.),("contact_identity_permutation_is_equivariant",permutation==0.),("three_hundred_real_product_cone_outputs_compose",len(real)==300 and counts["stick"]>=20 and counts["slip"]>=20 and counts["separate"]>=20),("sequence_replay_time_age_and_state_are_exact",replay["step"]==6 and abs(replay["time"]-.6)<=2e-16 and replay_equal),("malformed_identity_antipodal_transport_and_solver_abstention_refuse",badid and antipodal and abstain["next_state"]is None and abstain["impulses"]is None),("memory_never_invents_an_impulse_or_execution_authority",nongrant),("regime_state_is_observational_not_hardware_authority",all(not x["authority"]["runtime_active"]for x in real))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":271,"title":"Spatial stick-slip memory","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"transport_steps":100,"maximum_transport_tangency":float(max(transport_tangent)),"maximum_transport_norm_error":float(max(transport_norm)),"noisy_observations":len(regimes),"reversal_displacement":float(reversal_disp),"reversal_cumulative_distance":float(reversal_distance),"real_solver_outputs":len(real),"real_regime_counts":counts,"contact_permutation_error":float(permutation),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Validated 3D tangent-memory transport and hysteretic stick/slip state compose with certified product-cone friction outputs.","not_demonstrated":"Memory feedback into forces, compliance, persistent normal loads, identity discovery, hardware, or authority."}}
 (ROOT/"data"/"round-271-spatial-stick-slip-memory.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

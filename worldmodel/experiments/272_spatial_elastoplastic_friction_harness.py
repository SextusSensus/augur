"""Round 272 spatial elastoplastic friction sealed Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
from src.spatial_elastoplastic_friction import initialize_spatial_elastoplastic_friction,update_spatial_elastoplastic_friction
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body

def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def bodies(rng,n):return[initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),np.zeros(3),np.zeros(3))for _ in range(n)]
def contact(cid,a,b,p,n):return{"contact_id":cid,"body_a":a,"body_b":b,"point_world":np.asarray(p,float),"normal_b_to_a":np.asarray(n,float)}
def update(s,b,c,nf,ds,k,mu,dt=1.):return update_spatial_elastoplastic_friction(s,b,c,nf,ds,k,mu,dt)
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def main():
 rng=np.random.default_rng(27201);b=bodies(rng,2);c=[contact("c",0,1,np.zeros(3),[0,0,1])];s=initialize_spatial_elastoplastic_friction(("c",));stick=update(s,b,c,[10],[[.001,0,0]],[100],[1]);stick_force=np.max(np.abs(stick["contact_tractions_world"][0]-np.array([-.1,0,0])));slip=update(s,b,c,[10],[[.2,0,0]],[100],[1]);slip_force=abs(np.linalg.norm(slip["contact_tractions_world"][0])-10);zero=update(s,b,c,[10],[[.2,0,0]],[100],[0]);release=update(stick,b,c,[0],[[.2,0,0]],[100],[1])
 one=update(s,b,c,[10],[[.2,0,0]],[100],[1]);many=s
 for _ in range(20):many=update(many,b,c,[10],[[.01,0,0]],[100],[1],.05)
 partition=np.max(np.abs(one["contacts"][0]["elastic_displacement_world"]-many["contacts"][0]["elastic_displacement_world"]));plastic_partition=abs(one["contacts"][0]["cumulative_plastic_slip"]-many["contacts"][0]["cumulative_plastic_slip"])
 reverse=update(one,b,c,[10],[[-.4,0,0]],[100],[1]);reverse_elastic=np.max(np.abs(reverse["contacts"][0]["elastic_displacement_world"]-np.array([-.1,0,0])));reverse_plastic=abs(reverse["contacts"][0]["cumulative_plastic_slip"]-.3)
 rotating=stick;transport=[]
 for angle in np.linspace(np.pi/200,np.pi/2,100):
  n=np.array([np.sin(angle),0,np.cos(angle)]);cc=[contact("c",0,1,np.zeros(3),n)];rotating=update(rotating,b,cc,[100],[[0,0,0]],[100],[1],.01);e=rotating["contacts"][0]["elastic_displacement_world"];transport.append(max(abs(e@n),abs(np.linalg.norm(e)-.001)))
 rows=[];counts={x:0 for x in("separate","zero_friction","stick","slip")};mind=[];balance=[];cone=[];tangent=[];linear=[];torque=[]
 for case in range(500):
  nb=int(rng.integers(2,7));bb=bodies(rng,nb);nc=int(rng.integers(1,9));ids=tuple(f"{case}:{j}"for j in range(nc));cc=[]
  for j in range(nc):
   a,d=rng.choice(nb,2,replace=False);cc.append(contact(ids[j],int(a),int(d),rng.normal(size=3),rng.normal(size=3)))
  nf=rng.uniform(0,20,size=nc);nf[rng.random(nc)<.2]=0;kk=rng.uniform(10,500,size=nc);mu=rng.uniform(0,1.5,size=nc);mu[rng.random(nc)<.1]=0;ds=rng.normal(scale=.1,size=(nc,3));o=update(initialize_spatial_elastoplastic_friction(ids),bb,cc,nf,ds,kk,mu,.01);rows.append((o,bb,cc,nf,ds,kk,mu));mind.append(float(np.min(o["dissipation"])));balance.append(float(np.max(np.abs(o["dissipation"]-(o["absorbed_work"]-o["stored_energy_change"])))));linear.append(np.max(np.abs(o["body_linear_forces_world"].sum(axis=0))));net=np.zeros(3)
  for j,body in enumerate(bb):net+=np.cross(body["pose"]["position"],o["body_linear_forces_world"][j])+body["pose"]["rotation"]@o["body_angular_forces_body"][j]
  torque.append(np.max(np.abs(net)))
  for j,x in enumerate(o["contacts"]):
   counts[x["regime"]]+=1;n=cc[j]["normal_b_to_a"]/np.linalg.norm(cc[j]["normal_b_to_a"]);t=o["contact_tractions_world"][j];cone.append(max(0.,np.linalg.norm(t)-mu[j]*nf[j]));tangent.append(abs(t@n))
 o,bb,cc,nf,ds,kk,mu=rows[0];perm=np.arange(len(cc))[::-1];po=update(initialize_spatial_elastoplastic_friction(tuple(cc[j]["contact_id"]for j in perm)),bb,[cc[j]for j in perm],nf[perm],ds[perm],kk[perm],mu[perm],.01);un=np.empty_like(po["contact_tractions_world"]);un[perm]=po["contact_tractions_world"];contact_error=np.max(np.abs(un-o["contact_tractions_world"]));bp=np.arange(len(bb))[::-1];inv=np.empty(len(bb),int);inv[bp]=np.arange(len(bb));pc=[{**x,"body_a":int(inv[x["body_a"]]),"body_b":int(inv[x["body_b"]])}for x in cc];bo=update(initialize_spatial_elastoplastic_friction(tuple(x["contact_id"]for x in pc)),[bb[j]for j in bp],pc,nf,ds,kk,mu,.01);body_error=np.max(np.abs(bo["contact_tractions_world"]-o["contact_tractions_world"]));q=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(q@x["pose"]["position"]+origin,q@x["pose"]["rotation"],np.zeros(3),np.zeros(3))for x in bb];wc=[{**x,"point_world":q@x["point_world"]+origin,"normal_b_to_a":q@x["normal_b_to_a"]}for x in cc];wo=update(initialize_spatial_elastoplastic_friction(tuple(x["contact_id"]for x in wc)),wb,wc,nf,ds@q.T,kk,mu,.01);world_error=np.max(np.abs(wo["contact_tractions_world"]-o["contact_tractions_world"]@q.T))
 replay=initialize_spatial_elastoplastic_friction(("c",));replay2=initialize_spatial_elastoplastic_friction(("c",))
 for inc in([.01,0,0],[.2,0,0],[-.3,0,0]):replay=update(replay,b,c,[10],[inc],[100],[1],.1);replay2=update(replay2,b,c,[10],[inc],[100],[1],.1)
 replay_equal=np.array_equal(replay["contacts"][0]["elastic_displacement_world"],replay2["contacts"][0]["elastic_displacement_world"])and replay["contacts"][0]["cumulative_plastic_slip"]==replay2["contacts"][0]["cumulative_plastic_slip"]and replay["time"]==replay2["time"]
 anti=reject(lambda:update(stick,b,[contact("c",0,1,np.zeros(3),[0,0,-1])],[10],[[0,0,0]],[100],[1]));bad=reject(lambda:update(s,b,c,[-1],[[0,0,0]],[100],[1]));nongrant=all(x[0]["impulses"]is None and x[0]["forces"]=="constitutive_only"and not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows)
 gates=[("hookean_stick_and_coulomb_slip_reduce_exactly",stick_force<=2e-15 and slip_force<=2e-15),("zero_friction_yields_and_zero_load_releases",zero["contacts"][0]["regime"]=="zero_friction"and np.max(np.abs(zero["contact_tractions_world"]))==0. and release["contacts"][0]["regime"]=="separate"and release["contacts"][0]["stored_energy"]==0.),("monotone_partition_has_the_same_elastic_and_plastic_state",partition<=2e-15 and plastic_partition<=2e-15),("slip_reversal_tracks_elastic_return_and_plastic_distance",reverse_elastic<=2e-15 and reverse_plastic<=2e-15),("rotating_normal_transport_preserves_elastic_tangency_and_norm",max(transport)<=2e-15),("five_hundred_populations_cover_all_regimes_and_pass_energy_balance",len(rows)==500 and all(counts[x]>=20 for x in counts)and min(mind)>=-2e-12 and max(balance)<=2e-12),("tractions_are_tangent_coulomb_bounded_and_internal",max(cone)<=2e-12 and max(tangent)<=2e-12 and max(linear)<=2e-12 and max(torque)<=2e-11),("contact_body_and_world_equivariance_hold",contact_error<=2e-12 and body_error<=2e-12 and world_error<=2e-12),("replay_refusal_and_antipodal_policy_are_deterministic",replay["step"]==3 and abs(replay["time"]-.3)<=2e-16 and replay_equal and anti and bad),("constitutive_force_is_nongranting_and_never_an_impulse",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":272,"title":"Spatial elastoplastic friction","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_populations":len(rows),"regime_counts":counts,"minimum_dissipation":float(min(mind)),"maximum_energy_balance_residual":float(max(balance)),"maximum_cone_violation":float(max(cone)),"maximum_tangency_residual":float(max(tangent)),"maximum_internal_linear_residual":float(max(linear)),"maximum_internal_torque_residual":float(max(torque)),"maximum_transport_error":float(max(transport)),"partition_elastic_error":float(partition),"partition_plastic_error":float(plastic_partition),"contact_permutation_error":float(contact_error),"body_permutation_error":float(body_error),"world_frame_error":float(world_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Transported spatial memory now produces passive elastoplastic Coulomb-bounded internal tractions across supplied persistent contacts.","not_demonstrated":"Normal-force solution, body integration, damping, identity discovery, hardware, or authority."}}
 (ROOT/"data"/"round-272-spatial-elastoplastic-friction.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

"""Joint backward-Euler normal complementarity and elastoplastic tangent contact."""
from __future__ import annotations
import numpy as np
from scipy.optimize import least_squares
from .contracts import ContractValidationError
from .expansion_lie_group_pose import advance_expansion_spatial_pose
from .persistent_normal_moreau_step import step_persistent_normal_contact
from .spatial_elastoplastic_friction import _transport
from .single_contact_regime_audit import audit_single_contact_operator
from .multicontact_block_regime_seed import construct_block_regime_seed

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _skew(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def _basis(n):
 ref=np.eye(3)[int(np.argmin(np.abs(n)))];a=np.cross(n,ref);a/=np.linalg.norm(a);return np.column_stack((a,np.cross(n,a)))
def _abstain(status,required,budget,normal=None):return{"schema_version":"worldmodel-joint-implicit-elastoplastic-contact/1.0","status":status,"next_bodies":None,"next_elastoplastic":None,"normal_impulses":None,"required_modes":required,"mode_budget":budget,"normal_reference":normal,"authority":_authority()}

def step_joint_implicit_elastoplastic_contact(bodies,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt,
        mode_budget=32,tolerance=1e-10,certificate_tolerance=2e-7,max_nonlinear_evaluations=4000,
        exact_single_contact_assistance=True,exact_multicontact_assistance=True,
        multicontact_seed_sweeps=12):
 nc=len(contacts)if isinstance(contacts,list)else 0;required=1<<nc
 if nc==0 or required>mode_budget:return _abstain("abstained_mode_budget"if nc else"abstained_population",required,mode_budget)
 if not isinstance(max_nonlinear_evaluations,int)or isinstance(max_nonlinear_evaluations,bool)or max_nonlinear_evaluations<=0 or certificate_tolerance<=0:raise ContractValidationError("joint contact solver policy differs")
 if not isinstance(multicontact_seed_sweeps,int)or isinstance(multicontact_seed_sweeps,bool)or multicontact_seed_sweeps<=0:raise ContractValidationError("multicontact seed sweep policy differs")
 normal=step_persistent_normal_contact(bodies,masses,body_inertias,external_forces_world,external_torques_body,contacts,gaps,dt,mode_budget,tolerance)
 if normal["normal_impulses"]is None:return _abstain("abstained_normal_reference",required,mode_budget,normal)
 ids=tuple(x.get("contact_id")for x in contacts);prev_ids=tuple(previous_elastoplastic.get("contact_ids",()))if isinstance(previous_elastoplastic,dict)else()
 if previous_elastoplastic.get("schema_version")!="worldmodel-spatial-elastoplastic-friction/1.0"or len(set(ids))!=nc or set(ids)!=set(prev_ids):raise ContractValidationError("joint elastoplastic identities differ")
 nb=len(bodies);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float);kappa=np.asarray(stiffness,float);mu=np.asarray(friction,float);gap=np.asarray(gaps,float)
 if kappa.shape!=(nc,)or mu.shape!=(nc,)or np.any(kappa<=0)or np.any(mu<0)or not np.isfinite(kappa).all()or not np.isfinite(mu).all():raise ContractValidationError("joint elastoplastic material differs")
 minv=np.zeros((6*nb,6*nb));gmass=np.zeros_like(minv);jn=np.zeros((nc,6*nb));gmat=np.zeros((3*nc,6*nb));bases=[];geometry=[]
 for k in range(nb):
  inv=np.linalg.inv(inertia[k]);minv[6*k:6*k+3,6*k:6*k+3]=np.eye(3)/mass[k];minv[6*k+3:6*k+6,6*k+3:6*k+6]=inv;gmass[6*k:6*k+3,6*k:6*k+3]=mass[k]*np.eye(3);gmass[6*k+3:6*k+6,6*k+3:6*k+6]=inertia[k]
 for j,x in enumerate(contacts):
  a=x["body_a"];b=x["body_b"];point=np.asarray(x["point_world"],float);n=np.asarray(x["normal_b_to_a"],float);n=n/np.linalg.norm(n);pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);block=np.zeros((3,6*nb));block[:,6*a:6*a+3]=np.eye(3);block[:,6*a+3:6*a+6]=-_skew(point-pa)@ra
  if b>=0:
   pb=np.asarray(bodies[b]["pose"]["position"],float);rb=np.asarray(bodies[b]["pose"]["rotation"],float);block[:,6*b:6*b+3]=-np.eye(3);block[:,6*b+3:6*b+6]=_skew(point-pb)@rb
  gmat[3*j:3*j+3]=block;jn[j]=n@block;bases.append(_basis(n));geometry.append((a,b,point,n,ra,None if b<0 else rb))
 bmat=np.zeros((2*nc,6*nb))
 for j in range(nc):bmat[2*j:2*j+2]=bases[j].T@gmat[3*j:3*j+3]
 oldmap=dict(zip(prev_ids,previous_elastoplastic["contacts"]));e0=np.zeros(2*nc);u0=np.zeros(nc);plastic0=np.zeros(nc)
 for j,cid in enumerate(ids):
  old=oldmap[cid];plastic0[j]=float(old.get("cumulative_plastic_slip",0.));u0[j]=float(old.get("stored_energy",0.))
  if old.get("regime")!="separate":
   oldn=np.asarray(old["normal_world"],float);olde=np.asarray(old["elastic_displacement_world"],float);n=geometry[j][3]
   if old.get("stiffness")is None or abs(float(old["stiffness"])-kappa[j])>tolerance*max(1.,kappa[j]):raise ContractValidationError("joint elastoplastic material history differs")
   transported=_transport(olde,oldn/np.linalg.norm(oldn),n,tolerance);e0[2*j:2*j+2]=bases[j].T@transported
 qfree=np.asarray(normal["free_generalized_velocity"],float);ann=jn@minv@jn.T;ant=jn@minv@bmat.T;atn=ant.T;att=bmat@minv@bmat.T;un=jn@qfree+gap/dt;ut=bmat@qfree;normal_seed=np.asarray(normal["normal_impulses"],float);candidates=[];exact_witnesses=[]
 if exact_single_contact_assistance and nc==1:
  audit=audit_single_contact_operator(float(un[0]),ut[:2],float(ann[0,0]),ant[0,:2],att[:2,:2],e0[:2],kappa[0],mu[0],dt,max(tolerance,1e-9))
  exact_witnesses=audit["solutions"]
 def evaluate(mask):
  active=np.asarray([j for j in range(nc)if mask>>j&1],int);s=len(active)
  def unpack(z):
   lam=np.zeros(nc)
   if s:lam[active]=z[:s]
   return lam,z[s:]
  def state(z):
   lam,e=unpack(z);force=-np.repeat(kappa,2)*e;y=dt*force;q1=qfree+minv@(jn.T@lam+bmat.T@y);w=jn@q1+gap/dt;vt=bmat@q1;trial=e0+dt*vt;proj=np.zeros_like(e)
   for j in range(nc):
    radius=mu[j]*lam[j]/(dt*kappa[j]);block=trial[2*j:2*j+2];norm=np.linalg.norm(block);proj[2*j:2*j+2]=block if norm<=radius else(radius*block/norm if norm>0 else 0.)
   return lam,e,force,y,q1,w,vt,trial,proj
  def residual(z):
   lam,e,force,y,q1,w,vt,trial,proj=state(z);return np.r_[w[active],e-proj]
  zzero=np.zeros(s+2*nc)
  if s:zzero[:s]=np.maximum(normal_seed[active],1e-12)
  z0=zzero.copy()
  seed_lam=np.zeros(nc)
  if s:seed_lam[active]=z0[:s]
  seed_trial=e0+dt*(bmat@np.asarray(normal["next_generalized_velocity"],float))
  for j in range(nc):
   radius=mu[j]*seed_lam[j]/(dt*kappa[j]);block=seed_trial[2*j:2*j+2];norm=np.linalg.norm(block);z0[s+2*j:s+2*j+2]=block if norm<=radius else(radius*block/norm if norm>0 else 0.)
  lo=np.r_[np.zeros(s),np.full(2*nc,-np.inf)];hi=np.full(s+2*nc,np.inf)
  starts=[zzero,z0]
  for witness in exact_witnesses:
   witness_active=witness["regime"]!="inactive"
   if witness_active==bool(s):starts.append(np.r_[[witness["normal_impulse"]]if s else[],witness["elastic_coordinates"]])
  if exact_multicontact_assistance and nc>1:
   initial_lam=np.zeros(nc)
   if s:initial_lam[active]=z0[:s]
   for order in("forward","reverse"):
    seed=construct_block_regime_seed(un,ut,ann,ant,att,e0,kappa,mu,dt,mask,initial_lam,z0[s:],order,multicontact_seed_sweeps,max(tolerance,1e-9))
    starts.append(np.r_[seed["normal_impulses"][active],seed["elastic_coordinates"]])
  for start in starts:
   res=least_squares(residual,start,bounds=(lo,hi),xtol=1e-13,ftol=1e-13,gtol=1e-13,max_nfev=max_nonlinear_evaluations);lam,e,force,y,q1,w,vt,trial,proj=state(res.x);radial=float(np.max(np.abs(e-proj)));comp=float(np.max(np.abs(lam*w)));feasible=max(radial,comp,max(0.,-float(np.min(lam))),max(0.,-float(np.min(w))))
   if feasible<=certificate_tolerance:candidates.append((feasible,float(.5*q1@gmass@q1),mask,res.nfev,lam,e,force,y,q1,w,vt,trial))
   res=least_squares(residual,start,method="lm",xtol=1e-13,ftol=1e-13,gtol=1e-13,max_nfev=max_nonlinear_evaluations);lam,e,force,y,q1,w,vt,trial,proj=state(res.x);radial=float(np.max(np.abs(e-proj)));comp=float(np.max(np.abs(lam*w)));feasible=max(radial,comp,max(0.,-float(np.min(lam))),max(0.,-float(np.min(w))))
   if feasible<=certificate_tolerance:candidates.append((feasible,float(.5*q1@gmass@q1),mask,res.nfev,lam,e,force,y,q1,w,vt,trial))
 for mask in range(required):evaluate(mask)
 if not candidates:return _abstain("abstained_joint_certificate",required,mode_budget,normal)
 selected_residual,_,mask,nfev,lam,e,force,y,q1,w,vt,trial=min(candidates,key=lambda z:(z[0],z[1],z[2]));ds=dt*vt;g1=gap+dt*(jn@q1);tractions=np.asarray([bases[j]@force[2*j:2*j+2]for j in range(nc)]);elastic=np.asarray([bases[j]@e[2*j:2*j+2]for j in range(nc)]);plastic_coord=trial-e;plastic=np.asarray([bases[j]@plastic_coord[2*j:2*j+2]for j in range(nc)]);du=.5*kappa*np.sum(elastic*elastic,axis=1)-u0;absorbed=-np.sum(tractions*np.asarray([bases[j]@ds[2*j:2*j+2]for j in range(nc)]),axis=1);diss=absorbed-du;dv=q1-qfree;dtkin=float(.5*q1@gmass@q1-.5*qfree@gmass@qfree);combined=float(dtkin+np.sum(du));numerical=.5*float(dv@gmass@dv);predicted=float(-numerical-lam@gap/dt-np.sum(diss));identity=abs(combined-predicted)
 if max(0.,-np.min(g1),-np.min(diss),combined,identity)>certificate_tolerance:return _abstain("abstained_energy_or_gap_certificate",required,mode_budget,normal)
 next_contacts=[]
 for j in range(nc):
  regime="separate"if lam[j]<=tolerance else("zero_friction"if mu[j]<=tolerance else("stick"if np.linalg.norm(plastic[j])<=tolerance else"slip"));old=oldmap[ids[j]];next_contacts.append({"regime":regime,"age_steps":0 if regime=="separate"else(old.get("age_steps",0)+1 if old.get("regime")!="separate"else 1),"normal_world":None if regime=="separate"else geometry[j][3].copy(),"elastic_displacement_world":np.zeros(3)if regime=="separate"else elastic[j],"cumulative_plastic_slip":plastic0[j]+(0. if regime=="separate"else float(np.linalg.norm(plastic[j]))),"plastic_increment_world":np.zeros(3)if regime=="separate"else plastic[j],"stiffness":None if regime=="separate"else float(kappa[j]),"stored_energy":0. if regime=="separate"else float(.5*kappa[j]*elastic[j]@elastic[j]),"event":"joint_update"})
 next_bodies=[]
 for k,body in enumerate(bodies):
  pose=advance_expansion_spatial_pose(body["pose"],q1[6*k:6*k+3],q1[6*k+3:6*k+6],dt);next_bodies.append({"schema_version":"worldmodel-spatial-rigid-body/1.0","status":"advanced_joint_implicit_contact_body","step":body["step"]+1,"time":float(body["time"]+dt),"pose":pose,"linear_velocity_world":q1[6*k:6*k+3].copy(),"angular_velocity_body":q1[6*k+3:6*k+6].copy(),"authority":_authority()})
 state={"schema_version":"worldmodel-spatial-elastoplastic-friction/1.0","status":"updated_joint_implicit_elastoplastic_friction","step":previous_elastoplastic["step"]+1,"time":float(previous_elastoplastic["time"]+dt),"contact_ids":ids,"contacts":next_contacts,"forces":"joint_implicit_constitutive","impulses":None,"authority":_authority()}
 momentum=gmass@dv-jn.T@lam-bmat.T@y;cone=max((np.linalg.norm(tractions[j])-mu[j]*lam[j]/dt for j in range(nc)),default=0.);tangency=max((abs(tractions[j]@geometry[j][3])for j in range(nc)),default=0.)
 return{"schema_version":"worldmodel-joint-implicit-elastoplastic-contact/1.0","status":"accepted_joint_implicit_elastoplastic_step","next_bodies":next_bodies,"next_elastoplastic":state,"normal_impulses":lam,"normal_forces":lam/dt,"contact_tractions_world":tractions,"next_gaps":np.maximum(g1,0.),"next_generalized_velocity":q1,"free_generalized_velocity":qfree,"normal_residual":w,"joint_certificate_residual":float(selected_residual),"complementarity_residual":float(np.max(np.abs(lam*w))),"maximum_gap_penetration":float(max(0.,-np.min(g1))),"maximum_cone_violation":float(max(0.,cone)),"maximum_tangency_residual":float(tangency),"momentum_residual":float(np.max(np.abs(momentum))),"kinetic_energy_change":dtkin,"stored_energy_change":float(np.sum(du)),"combined_energy_change":combined,"constitutive_dissipation":float(np.sum(diss)),"backward_euler_numerical_dissipation":numerical,"energy_identity_residual":float(identity),"active_mask":mask,"nonlinear_evaluations":nfev,"exact_single_contact_witnesses":len(exact_witnesses),"exact_multicontact_assistance":bool(exact_multicontact_assistance and nc>1),"required_modes":required,"modes_evaluated":required,"mode_budget":mode_budget,"normal_reference":normal,"authority":_authority()}

__all__=["step_joint_implicit_elastoplastic_contact"]

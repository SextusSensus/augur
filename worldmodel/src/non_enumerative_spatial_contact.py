"""Fail-closed spatial rigid-body step using the non-enumerative contact operator."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .expansion_lie_group_pose import advance_expansion_spatial_pose
from .non_enumerative_contact_operator import solve_non_enumerative_contact_operator
from .spatial_elastoplastic_friction import _transport

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _skew(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def _basis(n):ref=np.eye(3)[int(np.argmin(np.abs(n)))];a=np.cross(n,ref);a/=np.linalg.norm(a);return np.column_stack((a,np.cross(n,a)))
def _abstain(status,n,operator=None):return{"schema_version":"worldmodel-non-enumerative-spatial-contact/1.0","status":status,"next_bodies":None,"next_elastoplastic":None,"normal_impulses":None,"contact_count":n,"operator_result":operator,"authority":_authority()}

def step_non_enumerative_spatial_contact(bodies,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt,
        tolerance=1e-10,certificate_tolerance=2e-7,max_nonlinear_evaluations=3000):
    if not isinstance(bodies,list)or not bodies or not isinstance(contacts,list)or not contacts or dt<=0:return _abstain("abstained_population",len(contacts)if isinstance(contacts,list)else 0)
    nb=len(bodies);nc=len(contacts);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float);forces=np.asarray(external_forces_world,float);torques=np.asarray(external_torques_body,float);gap=np.asarray(gaps,float);kappa=np.asarray(stiffness,float);mu=np.asarray(friction,float)
    if mass.shape!=(nb,)or inertia.shape!=(nb,3,3)or forces.shape!=(nb,3)or torques.shape!=(nb,3)or gap.shape!=(nc,)or kappa.shape!=(nc,)or mu.shape!=(nc,)or np.any(mass<=0)or np.any(gap<0)or np.any(kappa<=0)or np.any(mu<0):raise ContractValidationError("non-enumerative spatial physics differs")
    minv=np.zeros((6*nb,6*nb));gmass=np.zeros_like(minv);q=np.zeros(6*nb);qfree=np.zeros(6*nb)
    for j,body in enumerate(bodies):
        inv=np.linalg.inv(inertia[j]);v=np.asarray(body["linear_velocity_world"],float);w=np.asarray(body["angular_velocity_body"],float);q[6*j:6*j+3]=v;q[6*j+3:6*j+6]=w;qfree[6*j:6*j+3]=v+dt*forces[j]/mass[j];qfree[6*j+3:6*j+6]=w+dt*inv@(torques[j]-np.cross(w,inertia[j]@w));minv[6*j:6*j+3,6*j:6*j+3]=np.eye(3)/mass[j];minv[6*j+3:6*j+6,6*j+3:6*j+6]=inv;gmass[6*j:6*j+3,6*j:6*j+3]=mass[j]*np.eye(3);gmass[6*j+3:6*j+6,6*j+3:6*j+6]=inertia[j]
    jn=np.zeros((nc,6*nb));gmat=np.zeros((3*nc,6*nb));bases=[];normals=[]
    for j,c in enumerate(contacts):
        a=int(c["body_a"]);b=int(c["body_b"]);point=np.asarray(c["point_world"],float);n=np.asarray(c["normal_b_to_a"],float);n/=np.linalg.norm(n);pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);block=np.zeros((3,6*nb));block[:,6*a:6*a+3]=np.eye(3);block[:,6*a+3:6*a+6]=-_skew(point-pa)@ra
        if b>=0:
            pb=np.asarray(bodies[b]["pose"]["position"],float);rb=np.asarray(bodies[b]["pose"]["rotation"],float);block[:,6*b:6*b+3]=-np.eye(3);block[:,6*b+3:6*b+6]=_skew(point-pb)@rb
        gmat[3*j:3*j+3]=block;jn[j]=n@block;bases.append(_basis(n));normals.append(n)
    bmat=np.zeros((2*nc,6*nb))
    for j in range(nc):bmat[2*j:2*j+2]=bases[j].T@gmat[3*j:3*j+3]
    ids=tuple(c.get("contact_id")for c in contacts);prev_ids=tuple(previous_elastoplastic.get("contact_ids",()))
    if previous_elastoplastic.get("schema_version")!="worldmodel-spatial-elastoplastic-friction/1.0"or len(set(ids))!=nc or set(ids)!=set(prev_ids):raise ContractValidationError("non-enumerative spatial history differs")
    oldmap=dict(zip(prev_ids,previous_elastoplastic["contacts"]));e0=np.zeros(2*nc);u0=np.zeros(nc);plastic0=np.zeros(nc)
    for j,cid in enumerate(ids):
        old=oldmap[cid];u0[j]=float(old.get("stored_energy",0.));plastic0[j]=float(old.get("cumulative_plastic_slip",0.))
        if old.get("regime")!="separate":
            if old.get("stiffness")is None or abs(float(old["stiffness"])-kappa[j])>tolerance*max(1.,kappa[j]):raise ContractValidationError("non-enumerative spatial material history differs")
            oldn=np.asarray(old["normal_world"],float);olde=np.asarray(old["elastic_displacement_world"],float);e0[2*j:2*j+2]=bases[j].T@_transport(olde,oldn/np.linalg.norm(oldn),normals[j],tolerance)
    ann=jn@minv@jn.T;ant=jn@minv@bmat.T;att=bmat@minv@bmat.T;un=jn@qfree+gap/dt;ut=bmat@qfree
    try:operator=solve_non_enumerative_contact_operator(un,ut,ann,ant,att,e0,kappa,mu,dt,certificate_tolerance,max_nonlinear_evaluations)
    except ContractValidationError:return _abstain("abstained_operator_domain",nc)
    if operator["normal_impulses"]is None:return _abstain("abstained_operator_certificate",nc,operator)
    lam=np.asarray(operator["normal_impulses"]);e=np.asarray(operator["elastic_coordinates"]);force=-np.repeat(kappa,2)*e;y=dt*force;q1=qfree+minv@(jn.T@lam+bmat.T@y);w=jn@q1+gap/dt;vt=bmat@q1;trial=e0+dt*vt;g1=gap+dt*(jn@q1);tractions=np.asarray([bases[j]@force[2*j:2*j+2]for j in range(nc)]);elastic=np.asarray([bases[j]@e[2*j:2*j+2]for j in range(nc)]);plastic_coord=trial-e;plastic=np.asarray([bases[j]@plastic_coord[2*j:2*j+2]for j in range(nc)]);du=.5*kappa*np.sum(elastic*elastic,axis=1)-u0;ds=dt*vt;absorbed=-np.sum(tractions*np.asarray([bases[j]@ds[2*j:2*j+2]for j in range(nc)]),axis=1);diss=absorbed-du;dv=q1-qfree;dtkin=float(.5*q1@gmass@q1-.5*qfree@gmass@qfree);combined=float(dtkin+np.sum(du));numerical=.5*float(dv@gmass@dv);predicted=float(-numerical-lam@gap/dt-np.sum(diss));identity=abs(combined-predicted);momentum=gmass@dv-jn.T@lam-bmat.T@y;cone=max((np.linalg.norm(tractions[j])-mu[j]*lam[j]/dt for j in range(nc)),default=0.);tangency=max(abs(tractions[j]@normals[j])for j in range(nc));cert=max(operator["certificate_residual"],max(0.,-float(np.min(g1))),max(0.,cone),float(np.max(np.abs(momentum))),max(0.,-float(np.min(diss))),max(0.,combined),identity)
    if cert>certificate_tolerance:return _abstain("abstained_spatial_certificate",nc,operator)
    next_contacts=[]
    for j,cid in enumerate(ids):
        regime="separate"if lam[j]<=tolerance else("zero_friction"if mu[j]<=tolerance else("stick"if np.linalg.norm(plastic[j])<=tolerance else"slip"));old=oldmap[cid];next_contacts.append({"regime":regime,"age_steps":0 if regime=="separate"else(old.get("age_steps",0)+1 if old.get("regime")!="separate"else 1),"normal_world":None if regime=="separate"else normals[j].copy(),"elastic_displacement_world":np.zeros(3)if regime=="separate"else elastic[j],"cumulative_plastic_slip":plastic0[j]+(0. if regime=="separate"else float(np.linalg.norm(plastic[j]))),"plastic_increment_world":np.zeros(3)if regime=="separate"else plastic[j],"stiffness":None if regime=="separate"else float(kappa[j]),"stored_energy":0. if regime=="separate"else float(.5*kappa[j]*elastic[j]@elastic[j]),"event":"non_enumerative_joint_update"})
    next_bodies=[]
    for j,body in enumerate(bodies):
        pose=advance_expansion_spatial_pose(body["pose"],q1[6*j:6*j+3],q1[6*j+3:6*j+6],dt);next_bodies.append({"schema_version":"worldmodel-spatial-rigid-body/1.0","status":"advanced_non_enumerative_contact_body","step":body["step"]+1,"time":float(body["time"]+dt),"pose":pose,"linear_velocity_world":q1[6*j:6*j+3].copy(),"angular_velocity_body":q1[6*j+3:6*j+6].copy(),"authority":_authority()})
    state={"schema_version":"worldmodel-spatial-elastoplastic-friction/1.0","status":"updated_non_enumerative_elastoplastic_friction","step":previous_elastoplastic["step"]+1,"time":float(previous_elastoplastic["time"]+dt),"contact_ids":ids,"contacts":next_contacts,"forces":"non_enumerative_joint_constitutive","impulses":None,"authority":_authority()}
    return{"schema_version":"worldmodel-non-enumerative-spatial-contact/1.0","status":"accepted_non_enumerative_spatial_step","next_bodies":next_bodies,"next_elastoplastic":state,"normal_impulses":lam,"normal_forces":lam/dt,"contact_tractions_world":tractions,"next_gaps":np.maximum(g1,0.),"next_generalized_velocity":q1,"free_generalized_velocity":qfree,"normal_residual":w,"operator_certificate_residual":operator["certificate_residual"],"maximum_gap_penetration":float(max(0.,-np.min(g1))),"maximum_cone_violation":float(max(0.,cone)),"maximum_tangency_residual":float(tangency),"momentum_residual":float(np.max(np.abs(momentum))),"combined_energy_change":combined,"constitutive_dissipation":float(np.sum(diss)),"energy_identity_residual":float(identity),"active_masks_enumerated":0,"operator_result":operator,"authority":_authority()}

__all__=["step_non_enumerative_spatial_contact"]

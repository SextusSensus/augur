"""Complete algebraic regime audit for one elastoplastic point contact."""
from __future__ import annotations
import numpy as np
from numpy.polynomial import Polynomial as P
from .contracts import ContractValidationError
from .persistent_normal_moreau_step import step_persistent_normal_contact
from .spatial_elastoplastic_friction import _transport


def _authority():
    return {"runtime_active": False, "hardware_approved": False, "execution_authorized": False}


def _solution(regime, lam, e, un, ut, ann, ant, att, e0, k, mu, dt):
    e=np.asarray(e,float); z=np.zeros(2) if np.linalg.norm(e)==0 else e/np.linalg.norm(e)
    w=float(un+ann*lam-dt*k*ant@e)
    vt=ut+ant*lam-dt*k*att@e; trial=e0+dt*vt
    radius=mu*lam/(dt*k); n=np.linalg.norm(trial)
    projection=trial if n<=radius else (radius*trial/n if n else np.zeros(2))
    residual=max(abs(min(lam,w)),max(0.,-lam),max(0.,-w),float(np.linalg.norm(e-projection)))
    return {"regime":regime,"normal_impulse":float(lam),"elastic_coordinates":e.tolist(),
            "tangent_impulse_coordinates":(-dt*k*e).tolist(),"normal_residual":w,
            "radial_return_residual":float(np.linalg.norm(e-projection)),
            "certificate_residual":float(residual),"direction":z.tolist()}


def audit_single_contact_operator(un,ut,ann,ant,att,e0,stiffness,friction,dt,tolerance=1e-9):
    """Enumerate every inactive, stick, and slip regime in a local contact frame."""
    ut=np.asarray(ut,float); ant=np.asarray(ant,float); att=np.asarray(att,float); e0=np.asarray(e0,float)
    k=float(stiffness); mu=float(friction); un=float(un); ann=float(ann); dt=float(dt)
    if ut.shape!=(2,) or ant.shape!=(2,) or att.shape!=(2,2) or e0.shape!=(2,):
        raise ContractValidationError("single-contact audit dimensions differ")
    local=np.block([[np.array([[ann]]),ant[None,:]],[ant[:,None],att]])
    if not np.isfinite(local).all() or np.min(np.linalg.eigvalsh((local+local.T)/2))<=0 or k<=0 or mu<0 or dt<=0 or tolerance<=0:
        raise ContractValidationError("single-contact audit contract differs")
    solutions=[]
    if un>=-tolerance:
        solutions.append(_solution("inactive",0.,np.zeros(2),un,ut,ann,ant,att,e0,k,mu,dt))
    # Active stick is a linear system in (lambda, e_x, e_y).
    h=np.eye(2)+dt*dt*k*att
    matrix=np.block([[np.array([[ann]]),(-dt*k*ant)[None,:]],[-dt*ant[:,None],h]])
    rhs=np.r_[-un,e0+dt*ut]
    try:
        x=np.linalg.solve(matrix,rhs); lam=float(x[0]); e=x[1:]; radius=mu*lam/(dt*k)
        candidate=_solution("stick",lam,e,un,ut,ann,ant,att,e0,k,mu,dt)
        if lam>=-tolerance and np.linalg.norm(e)<=radius+tolerance and candidate["certificate_residual"]<=20*tolerance:
            solutions.append(candidate)
    except np.linalg.LinAlgError:
        pass
    # Slip alignment becomes a quartic after t=tan(theta/2).
    t=P([0.,1.]); den=P([1.,0.,1.]); cx=P([1.,0.,-1.]); sy=P([0.,2.]);
    zx=(cx,sy); zpx=(-sy,cx)
    dot=lambda a,b:a[0]*b[0]+a[1]*b[1]
    dnum=ann*den-mu*(ant[0]*cx+ant[1]*sy)
    zpa=zpx[0]*e0[0]+zpx[1]*e0[1]+dt*(zpx[0]*ut[0]+zpx[1]*ut[1])
    zplant=zpx[0]*ant[0]+zpx[1]*ant[1]
    attz=(att[0,0]*zx[0]+att[0,1]*zx[1],att[1,0]*zx[0]+att[1,1]*zx[1])
    zpattz=dot(zpx,attz)
    poly=dnum*zpa-un*dt*zplant*den+un*dt*mu*zpattz
    roots=[]
    if np.max(np.abs(poly.coef))>1e-15:
        roots=[float(r.real) for r in poly.roots() if abs(r.imag)<=1e-8*(1+abs(r.real))]
    angles=[2*np.arctan(r) for r in roots]+[np.pi]
    for theta in angles:
        z=np.array([np.cos(theta),np.sin(theta)]); denom=ann-mu*ant@z
        if abs(denom)<=tolerance: continue
        lam=-un/denom
        if lam<=tolerance: continue
        radius=mu*lam/(dt*k); trial=e0+dt*(ut+ant*lam-dt*k*att@(radius*z))
        alignment=abs(float(np.cross(z,trial))); candidate=_solution("slip",lam,radius*z,un,ut,ann,ant,att,e0,k,mu,dt)
        if z@trial>=radius-tolerance and alignment<=50*tolerance and candidate["certificate_residual"]<=100*tolerance:
            if not any(abs(lam-s["normal_impulse"])<=20*tolerance and np.linalg.norm(radius*z-np.asarray(s["elastic_coordinates"]))<=50*tolerance for s in solutions):
                solutions.append(candidate)
    solutions.sort(key=lambda s:(s["certificate_residual"],s["regime"],s["normal_impulse"]))
    return {"schema_version":"worldmodel-single-contact-regime-audit/1.0",
            "status":"supported_regimes" if solutions else "certified_no_classical_regime",
            "solutions":solutions,"slip_polynomial_coefficients":poly.coef.tolist(),
            "real_finite_slip_roots":len(roots),"scope":"one_contact_spd_delassus",
            "authority":_authority()}


def audit_single_contact_spatial(bodies,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt,
        mode_budget=2,tolerance=1e-9):
    """Assemble the local operator and run the exact audit; never advances state."""
    if not isinstance(contacts,list) or len(contacts)!=1:
        raise ContractValidationError("single-contact spatial audit requires one contact")
    normal=step_persistent_normal_contact(bodies,masses,body_inertias,external_forces_world,
            external_torques_body,contacts,gaps,dt,mode_budget,tolerance)
    if normal["normal_impulses"] is None:
        return {"schema_version":"worldmodel-single-contact-regime-audit/1.0",
                "status":"normal_reference_abstained","solutions":[],"normal_reference":normal,
                "scope":"one_contact_spd_delassus","authority":_authority()}
    nb=len(bodies); minv=np.zeros((6*nb,6*nb)); g=np.zeros((3,6*nb)); c=contacts[0]
    for i in range(nb):
        minv[6*i:6*i+3,6*i:6*i+3]=np.eye(3)/float(masses[i])
        minv[6*i+3:6*i+6,6*i+3:6*i+6]=np.linalg.inv(np.asarray(body_inertias[i],float))
    def skew(x): return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
    a=int(c["body_a"]); b=int(c["body_b"]); point=np.asarray(c["point_world"],float)
    n=np.asarray(c["normal_b_to_a"],float); n=n/np.linalg.norm(n)
    pa=np.asarray(bodies[a]["pose"]["position"],float); ra=np.asarray(bodies[a]["pose"]["rotation"],float)
    g[:,6*a:6*a+3]=np.eye(3); g[:,6*a+3:6*a+6]=-skew(point-pa)@ra
    if b>=0:
        pb=np.asarray(bodies[b]["pose"]["position"],float); rb=np.asarray(bodies[b]["pose"]["rotation"],float)
        g[:,6*b:6*b+3]=-np.eye(3); g[:,6*b+3:6*b+6]=skew(point-pb)@rb
    ref=np.eye(3)[int(np.argmin(np.abs(n)))]; t1=np.cross(n,ref); t1/=np.linalg.norm(t1)
    basis=np.column_stack((t1,np.cross(n,t1))); jn=n@g; bt=basis.T@g; qfree=np.asarray(normal["free_generalized_velocity"],float)
    cid=c.get("contact_id"); ids=tuple(previous_elastoplastic.get("contact_ids",()))
    if previous_elastoplastic.get("schema_version")!="worldmodel-spatial-elastoplastic-friction/1.0" or ids!=(cid,):
        raise ContractValidationError("single-contact audit history differs")
    old=previous_elastoplastic["contacts"][0]; e0=np.zeros(2)
    if old.get("regime")!="separate":
        if old.get("stiffness") is None or abs(float(old["stiffness"])-float(stiffness[0]))>tolerance*max(1.,float(stiffness[0])):
            raise ContractValidationError("single-contact audit material history differs")
        oldn=np.asarray(old["normal_world"],float); olde=np.asarray(old["elastic_displacement_world"],float)
        e0=basis.T@_transport(olde,oldn/np.linalg.norm(oldn),n,tolerance)
    result=audit_single_contact_operator(float(jn@qfree+float(gaps[0])/dt),bt@qfree,
            float(jn@minv@jn.T),(jn@minv@bt.T).reshape(2),bt@minv@bt.T,e0,
            float(stiffness[0]),float(friction[0]),dt,tolerance)
    result["tangent_basis_world"]=basis.tolist(); result["normal_world"]=n.tolist()
    result["normal_reference_status"]=normal["status"]
    for s in result["solutions"]:
        s["tangent_impulse_world"]=(basis@np.asarray(s["tangent_impulse_coordinates"])).tolist()
        s["elastic_displacement_world"]=(basis@np.asarray(s["elastic_coordinates"])).tolist()
    return result

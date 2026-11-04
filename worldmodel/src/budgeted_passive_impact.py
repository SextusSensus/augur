"""Certified budgeted backend for globally passive simultaneous normal impact."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .deadline_contact_solver import solve_with_term_budget
from .sparse_graph_contact_solver import dense_to_csr

def _authority():
    return {"runtime_active":False,"hardware_approved":False,"execution_authorized":False}

def _abstention(status,term_budget,extra=None):
    out={"schema_version":"worldmodel-budgeted-passive-impact/1.0","status":status,
         "contact_impulses":None,"body_velocity_after":None,"term_budget":term_budget,
         "authority":_authority()}
    if extra:out.update(extra)
    return out

def derive_budgeted_passive_impulses(bodies,masses,body_inertias,contacts,restitution,
        term_budget=10_000_000,tolerance=1e-11,certificate_tolerance=1e-8,omega=1.0):
    if (not isinstance(bodies,list) or not bodies or not isinstance(contacts,list) or
        not contacts or not np.isfinite(restitution) or not 0<=restitution<=1 or
        isinstance(term_budget,bool) or not isinstance(term_budget,int) or term_budget<=0 or
        not np.isfinite(tolerance) or tolerance<=0 or not np.isfinite(certificate_tolerance) or
        certificate_tolerance<=0 or not np.isfinite(omega) or not 0<omega<2):
        raise ContractValidationError("budgeted passive-impact population differs")
    n=len(bodies);count=len(contacts);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float)
    if (mass.shape!=(n,) or inertia.shape!=(n,3,3) or not np.isfinite(mass).all() or
        np.any(mass<=0) or not np.isfinite(inertia).all()):
        raise ContractValidationError("budgeted passive-impact physics differs")
    q=np.zeros(6*n);minv=np.zeros((6*n,6*n));j=np.zeros((count,6*n));poses=[]
    for k,body in enumerate(bodies):
        try:
            p=np.asarray(body["pose"]["position"],float);r=np.asarray(body["pose"]["rotation"],float)
            v=np.asarray(body["linear_velocity_world"],float);w=np.asarray(body["angular_velocity_body"],float)
        except (KeyError,TypeError) as error:
            raise ContractValidationError("budgeted passive-impact body differs") from error
        if (p.shape!=(3,) or r.shape!=(3,3) or v.shape!=(3,) or w.shape!=(3,) or
            not all(np.isfinite(x).all() for x in (p,r,v,w)) or
            not np.allclose(inertia[k],inertia[k].T,rtol=0,atol=1e-12)):
            raise ContractValidationError("budgeted passive-impact body values differ")
        try:
            np.linalg.cholesky(inertia[k]);inv=np.linalg.inv(inertia[k])
        except np.linalg.LinAlgError as error:
            raise ContractValidationError("budgeted passive-impact inertia is not SPD") from error
        poses.append((p,r));q[6*k:6*k+3]=v;q[6*k+3:6*k+6]=w
        minv[6*k:6*k+3,6*k:6*k+3]=np.eye(3)/mass[k]
        minv[6*k+3:6*k+6,6*k+3:6*k+6]=inv
    normalized=[]
    for k,x in enumerate(contacts):
        if (not isinstance(x,dict) or isinstance(x.get("body_a"),bool) or
            isinstance(x.get("body_b"),bool) or not isinstance(x.get("body_a"),int) or
            not isinstance(x.get("body_b"),int)):
            raise ContractValidationError("budgeted passive-impact contact differs")
        a=x["body_a"];b=x["body_b"];point=np.asarray(x.get("point_world"),float)
        normal=np.asarray(x.get("normal_b_to_a"),float)
        if (a<0 or b<0 or a>=n or b>=n or a==b or point.shape!=(3,) or normal.shape!=(3,) or
            not np.isfinite(point).all() or not np.isfinite(normal).all() or np.linalg.norm(normal)<=1e-15):
            raise ContractValidationError("budgeted passive-impact contact geometry differs")
        normal=normal/np.linalg.norm(normal);pa,ra=poses[a];pb,rb=poses[b]
        j[k,6*a:6*a+3]=normal;j[k,6*a+3:6*a+6]=ra.T@np.cross(point-pa,normal)
        j[k,6*b:6*b+3]=-normal;j[k,6*b+3:6*b+6]=-rb.T@np.cross(point-pb,normal)
        normalized.append((a,b,point,normal))
    u=j@q;aop=j@minv@j.T;row,col,val=dense_to_csr(aop,tolerance=1e-15)
    try:solved=solve_with_term_budget(row,col,val,-u,term_budget,tolerance,omega)
    except ContractValidationError as error:
        if term_budget<len(val):return _abstention("abstained_solver_budget",term_budget,{"matrix_terms_per_sweep":len(val)})
        raise error
    common={"matrix_terms_per_sweep":len(val),"matrix_nonzeros":len(val),
            "sweeps_used":solved["sweeps_used"],"terms_used":solved["terms_used"]}
    if solved["impulses"] is None:
        return _abstention("abstained_solver_budget",term_budget,{**common,"projected_residual":solved["projected_residual"]})
    lc=solved["impulses"];dual=aop@lc+u;z=aop@lc;work_identity=float(abs(u@lc+lc@aop@lc))
    compression_post=u+z
    residuals={"projected_residual":float(solved["projected_residual"]),
               "primal_violation":max(0.,-float(np.min(lc))),
               "dual_violation":max(0.,-float(np.min(dual))),
               "complementarity_residual":float(np.max(np.abs(lc*dual))),
               "compression_work_identity_residual":work_identity}
    if max(residuals.values())>certificate_tolerance:
        return _abstention("abstained_numerical_certificate",term_budget,{**common,**residuals})
    target=1+float(restitution);caps=[-u[k]/z[k] for k in range(count) if z[k]<-tolerance]
    minimum=min(caps,default=target)
    if minimum<1-certificate_tolerance:
        return _abstention("abstained_numerical_certificate",term_budget,{**common,**residuals})
    alpha=float(min(target,max(1.,minimum)));lam=alpha*lc;post=u+aop@lam
    quadratic=float(lc@aop@lc);analytic=float(.5*alpha*(alpha-2)*quadratic)
    direct=float(u@lam+.5*lam@aop@lam);energy_identity=abs(analytic-direct)
    if max(0.,-float(np.min(post)),direct,energy_identity)>certificate_tolerance:
        return _abstention("abstained_numerical_certificate",term_budget,
            {**common,**residuals,"energy_identity_residual":float(energy_identity)})
    delta=minv@j.T@lam;q1=q+delta;linear=np.zeros((n,3));angular=np.zeros((n,3))
    for k,(aa,bb,point,normal) in enumerate(normalized):
        impulse=lam[k]*normal;pa,ra=poses[aa];pb,rb=poses[bb]
        linear[aa]+=impulse;linear[bb]-=impulse
        angular[aa]+=ra.T@np.cross(point-pa,impulse)
        angular[bb]+=rb.T@np.cross(point-pb,-impulse)
    return {"schema_version":"worldmodel-budgeted-passive-impact/1.0",
        "status":"derived_certified_budgeted_passive_impact","contact_impulses":lam,
        "compression_impulses":lc,"compression_dual":dual,"pre_normal_velocity":u,
        "compression_post_normal_velocity":compression_post,"post_normal_velocity":post,
        "contact_mobility":aop,"generalized_velocity_before":q,"generalized_velocity_after":q1,
        "body_velocity_after":q1.reshape(n,6),"body_linear_impulses_world":linear,
        "body_angular_impulses_body":angular,"requested_restitution":float(restitution),
        "target_expansion_scale":target,"expansion_scale":alpha,"achieved_restitution":alpha-1.,
        "expansion_capped":bool(alpha<target-10*tolerance),"energy_change":analytic,
        "direct_energy_change":direct,"energy_identity_residual":float(energy_identity),
        **common,**residuals,"term_budget":term_budget,"certificate_tolerance":certificate_tolerance,
        "authority":_authority()}

__all__=["derive_budgeted_passive_impulses"]

"""Simultaneous non-enumerative complementarity/radial-return operator solve."""
from __future__ import annotations
import numpy as np
from scipy.optimize import least_squares
from .contracts import ContractValidationError


def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}


def solve_non_enumerative_contact_operator(un,ut,ann,ant,att,e0,stiffness,friction,dt,
        certificate_tolerance=2e-7,max_nonlinear_evaluations=3000):
    un=np.asarray(un,float);ut=np.asarray(ut,float);ann=np.asarray(ann,float);ant=np.asarray(ant,float);att=np.asarray(att,float);e0=np.asarray(e0,float);k=np.asarray(stiffness,float);mu=np.asarray(friction,float);n=len(un)
    if n==0 or ut.shape!=(2*n,)or ann.shape!=(n,n)or ant.shape!=(n,2*n)or att.shape!=(2*n,2*n)or e0.shape!=(2*n,)or k.shape!=(n,)or mu.shape!=(n,):raise ContractValidationError("non-enumerative operator dimensions differ")
    local=np.block([[ann,ant],[ant.T,att]]);sym=(local+local.T)/2
    locally_definite=all(np.min(np.linalg.eigvalsh(sym[np.ix_([j,n+2*j,n+2*j+1],[j,n+2*j,n+2*j+1])]))>1e-12 for j in range(n))
    if not np.isfinite(local).all()or np.max(np.abs(local-local.T))>1e-9 or np.min(np.linalg.eigvalsh(sym))< -1e-10 or not locally_definite or np.any(k<=0)or np.any(mu<0)or dt<=0 or certificate_tolerance<=0:raise ContractValidationError("non-enumerative operator contract differs")
    def state(z):
        lam=z[:n];e=z[n:];force=-np.repeat(k,2)*e;w=un+ann@lam+ant@(dt*force);vt=ut+ant.T@lam+att@(dt*force);trial=e0+dt*vt;proj=np.zeros(2*n)
        for j in range(n):
            radius=mu[j]*lam[j]/(dt*k[j]);v=trial[2*j:2*j+2];q=np.linalg.norm(v);proj[2*j:2*j+2]=v if q<=radius else(radius*v/q if q else 0.)
        return lam,e,w,trial,proj
    def residual(z):
        lam,e,w,trial,proj=state(z);fb=np.sqrt(lam*lam+w*w)-lam-w;return np.r_[fb,e-proj]
    lam=np.maximum(0.,-un/np.diag(ann));e=np.zeros(2*n)
    # Cheap projected Jacobi warm start; it is only initialization.
    for _ in range(8):
        force=-np.repeat(k,2)*e;w=un+ann@lam+ant@(dt*force);lam=np.maximum(0.,lam-w/np.diag(ann));trial=e0+dt*(ut+ant.T@lam+att@(dt*force))
        for j in range(n):
            radius=mu[j]*lam[j]/(dt*k[j]);v=trial[2*j:2*j+2];q=np.linalg.norm(v);e[2*j:2*j+2]=v if q<=radius else(radius*v/q if q else 0.)
    starts=[np.zeros(3*n),np.r_[lam,e]];candidates=[];evaluations=0
    lo=np.r_[np.zeros(n),np.full(2*n,-np.inf)];hi=np.full(3*n,np.inf)
    for start in starts:
        fit=least_squares(residual,start,bounds=(lo,hi),xtol=1e-12,ftol=1e-12,gtol=1e-12,max_nfev=max_nonlinear_evaluations);evaluations+=fit.nfev
        lam,e,w,trial,proj=state(fit.x);fb=np.sqrt(lam*lam+w*w)-lam-w
        cert=max(float(np.max(np.abs(fb))),float(np.max(np.abs(lam*w))),max(0.,-float(np.min(lam))),max(0.,-float(np.min(w))),float(np.max(np.abs(e-proj))))
        if cert<=certificate_tolerance:candidates.append((cert,float(np.linalg.norm(fit.fun)),lam,e,w,trial,fit.nfev))
    if not candidates:return{"schema_version":"worldmodel-non-enumerative-contact-operator/1.0","status":"abstained_operator_certificate","normal_impulses":None,"elastic_coordinates":None,"contact_count":n,"unknown_dimension":3*n,"active_masks_enumerated":0,"nonlinear_evaluations":evaluations,"authority":_authority()}
    cert,objective,lam,e,w,trial,nfev=min(candidates,key=lambda x:(x[0],x[1]));regimes=[]
    for j in range(n):
        radius=mu[j]*lam[j]/(dt*k[j]);regimes.append("inactive"if lam[j]<=certificate_tolerance else("stick"if np.linalg.norm(e[2*j:2*j+2])<radius-10*certificate_tolerance else"slip"))
    return{"schema_version":"worldmodel-non-enumerative-contact-operator/1.0","status":"accepted_non_enumerative_operator_solution","normal_impulses":lam,"elastic_coordinates":e,"normal_residual":w,"trial_coordinates":trial,"regimes":regimes,"certificate_residual":cert,"objective_residual":objective,"contact_count":n,"unknown_dimension":3*n,"active_masks_enumerated":0,"nonlinear_evaluations":nfev,"authority":_authority()}


__all__=["solve_non_enumerative_contact_operator"]

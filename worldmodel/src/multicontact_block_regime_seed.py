"""Conditional exact-contact sweeps for multicontact nonlinear starts."""
from __future__ import annotations
import numpy as np
from .single_contact_regime_audit import audit_single_contact_operator


def construct_block_regime_seed(un,ut,ann,ant,att,e0,stiffness,friction,dt,mask,
        initial_normal_impulses,initial_elastic,order="forward",max_sweeps=12,
        tolerance=1e-9):
    """Return a diagnostic seed, never an accepted physical transition."""
    un=np.asarray(un,float);ut=np.asarray(ut,float);ann=np.asarray(ann,float);ant=np.asarray(ant,float);att=np.asarray(att,float);e0=np.asarray(e0,float);k=np.asarray(stiffness,float);mu=np.asarray(friction,float)
    nc=len(un);lam=np.asarray(initial_normal_impulses,float).copy();e=np.asarray(initial_elastic,float).copy()
    active=np.array([bool(mask>>j&1)for j in range(nc)]);lam[~active]=0.
    indices=list(range(nc)) if order=="forward" else list(range(nc-1,-1,-1))
    history=[];conditional_failures=0
    for sweep in range(max_sweeps):
        old=np.r_[lam,e]
        for j in indices:
            block=slice(2*j,2*j+2)
            normal_cross=float(ann[j]@lam-ann[j,j]*lam[j]-dt*sum(k[l]*ant[j,2*l:2*l+2]@e[2*l:2*l+2]for l in range(nc)if l!=j))
            tangent_cross=ant[:,block].T@lam-ant[j,block]*lam[j]-dt*sum(k[l]*att[block,2*l:2*l+2]@e[2*l:2*l+2]for l in range(nc)if l!=j)
            audit=audit_single_contact_operator(un[j]+normal_cross,ut[block]+tangent_cross,
                    ann[j,j],ant[j,block],att[block,block],e0[block],k[j],mu[j],dt,tolerance)
            compatible=[x for x in audit["solutions"]if (x["regime"]!="inactive")==active[j]]
            if not compatible:
                conditional_failures+=1;continue
            chosen=min(compatible,key=lambda x:(x["certificate_residual"],x["regime"],x["normal_impulse"]))
            lam[j]=chosen["normal_impulse"];e[block]=chosen["elastic_coordinates"]
        change=float(np.linalg.norm(np.r_[lam,e]-old));history.append(change)
        if change<=tolerance*(1+np.linalg.norm(np.r_[lam,e])):break
    force=-np.repeat(k,2)*e
    w=un+ann@lam+ant@(dt*force)
    vt=ut+ant.T@lam+att@(dt*force);trial=e0+dt*vt;radial=0.
    for j in range(nc):
        radius=mu[j]*lam[j]/(dt*k[j]);v=trial[2*j:2*j+2];n=np.linalg.norm(v);proj=v if n<=radius else(radius*v/n if n else np.zeros(2));radial=max(radial,float(np.linalg.norm(e[2*j:2*j+2]-proj)))
    residual=max(radial,max(0.,-float(np.min(lam))),max(0.,-float(np.min(w))),float(np.max(np.abs(lam*w))))
    return {"normal_impulses":lam,"elastic_coordinates":e,"global_seed_residual":float(residual),
            "sweeps":len(history),"last_change":history[-1]if history else 0.,"change_history":history,
            "conditional_failures":conditional_failures,"order":order}


__all__=["construct_block_regime_seed"]

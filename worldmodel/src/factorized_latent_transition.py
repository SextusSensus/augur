"""Factorized continuous and class-balanced contact models for causal latents."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .latent_conditioned_transition import LATENT_DIM,observable_features

def features(row:Mapping[str,Any],latent:Sequence[float],conditioned:bool)->np.ndarray:
    base=observable_features(row);z=np.asarray(latent,float)
    if z.shape!=(LATENT_DIM,)or not np.isfinite(z).all():raise ContractValidationError('factorized latent differs')
    if not conditioned:return base
    context=np.r_[base[6:8],base[8:10],np.linalg.norm(base[4:6]),base[10]]
    return np.r_[base,z,np.outer(z,context).ravel()]

@dataclass(frozen=True,slots=True)
class LinearHead:
    conditioned:bool;ridge:float;x_mean:tuple[float,...];x_scale:tuple[float,...];y_mean:tuple[float,...];coef:tuple[tuple[float,...],...]
    def __post_init__(self):
        xm=np.asarray(self.x_mean,float);xs=np.asarray(self.x_scale,float);ym=np.asarray(self.y_mean,float);c=np.asarray(self.coef,float)
        if not math.isfinite(self.ridge)or self.ridge<=0 or xm.ndim!=1 or xs.shape!=xm.shape or ym.ndim!=1 or c.shape!=(len(xm),len(ym))or not np.isfinite(np.r_[xm,xs,ym,c.ravel()]).all()or np.any(xs<=0):raise ContractValidationError('linear head differs')
    def to_dict(self):return{'conditioned':self.conditioned,'ridge':self.ridge,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'y_mean':list(self.y_mean),'coef':[list(x)for x in self.coef]}

@dataclass(frozen=True,slots=True)
class ContactHead:
    conditioned:bool;ridge:float;threshold:float;x_mean:tuple[float,...];x_scale:tuple[float,...];coef:tuple[float,...]
    def __post_init__(self):
        xm=np.asarray(self.x_mean,float);xs=np.asarray(self.x_scale,float);c=np.asarray(self.coef,float)
        if not math.isfinite(self.ridge)or self.ridge<=0 or not 0<self.threshold<1 or xm.ndim!=1 or xs.shape!=xm.shape or c.shape!=(len(xm)+1,)or not np.isfinite(np.r_[xm,xs,c]).all()or np.any(xs<=0):raise ContractValidationError('contact head differs')
    def to_dict(self):return{'conditioned':self.conditioned,'ridge':self.ridge,'threshold':self.threshold,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'coef':list(self.coef)}

@dataclass(frozen=True,slots=True)
class FactorizedTransition:
    probe_identity:str;blend:float;baseline_continuous:LinearHead;latent_continuous:LinearHead;baseline_contact:ContactHead;contact:ContactHead
    def __post_init__(self):
        if not isinstance(self.probe_identity,str)or len(self.probe_identity)!=64 or self.blend not in(0.,.25,.5,.75,1.)or self.baseline_continuous.conditioned or not self.latent_continuous.conditioned or self.baseline_contact.conditioned or not self.contact.conditioned:raise ContractValidationError('factorized checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-factorized-latent-transition/1.0','probe_identity':self.probe_identity,'blend':self.blend,'baseline_continuous':self.baseline_continuous.to_dict(),'latent_continuous':self.latent_continuous.to_dict(),'baseline_contact':self.baseline_contact.to_dict(),'contact':self.contact.to_dict()}

def _linear_from_dict(v):return LinearHead(bool(v['conditioned']),float(v['ridge']),tuple(v['x_mean']),tuple(v['x_scale']),tuple(v['y_mean']),tuple(tuple(x)for x in v['coef']))
def _contact_from_dict(v):return ContactHead(bool(v['conditioned']),float(v['ridge']),float(v['threshold']),tuple(v['x_mean']),tuple(v['x_scale']),tuple(v['coef']))
def from_dict(value:Mapping[str,Any])->FactorizedTransition:
    if not isinstance(value,Mapping)or set(value)!={'schema_version','probe_identity','blend','baseline_continuous','latent_continuous','baseline_contact','contact'}or value.get('schema_version')!='worldmodel-factorized-latent-transition/1.0':raise ContractValidationError('factorized checkpoint schema differs')
    return FactorizedTransition(str(value['probe_identity']),float(value['blend']),_linear_from_dict(value['baseline_continuous']),_linear_from_dict(value['latent_continuous']),_contact_from_dict(value['baseline_contact']),_contact_from_dict(value['contact']))

def _matrix(rows,latents,conditioned):
    if not rows or len(rows)!=len(latents):raise ContractValidationError('factorized population differs')
    return np.asarray([features(r,z,conditioned)for r,z in zip(rows,latents)])
def fit_linear(rows,latents,y,ridge,conditioned):
    x=_matrix(rows,latents,conditioned);y=np.asarray(y,float)
    if y.ndim!=2 or y.shape[0]!=len(rows)or not np.isfinite(y).all():raise ContractValidationError('continuous targets differ')
    mean=x.mean(0);scale=np.where(x.std(0)<1e-9,1.,x.std(0));xn=(x-mean)/scale;ym=y.mean(0);coef=np.linalg.solve(xn.T@xn+ridge*np.eye(xn.shape[1]),xn.T@(y-ym));return LinearHead(conditioned,float(ridge),tuple(mean),tuple(scale),tuple(ym),tuple(tuple(v)for v in coef))
def predict_linear(head,rows,latents):
    x=_matrix(rows,latents,head.conditioned);return(x-np.asarray(head.x_mean))/np.asarray(head.x_scale)@np.asarray(head.coef)+np.asarray(head.y_mean)
def fit_contact(rows,latents,y,ridge,threshold,conditioned):
    x=_matrix(rows,latents,conditioned);y=np.asarray(y,float)
    if y.shape!=(len(rows),)or set(np.unique(y))!={0.,1.}:raise ContractValidationError('contact targets differ')
    mean=x.mean(0);scale=np.where(x.std(0)<1e-9,1.,x.std(0));xn=np.c_[np.ones(len(x)),(x-mean)/scale];n0=max(np.sum(y==0),1);n1=max(np.sum(y==1),1);w=np.where(y==1,len(y)/(2*n1),len(y)/(2*n0));beta=np.zeros(xn.shape[1]);reg=np.r_[0.,np.ones(xn.shape[1]-1)]
    for _ in range(40):
        p=1/(1+np.exp(-np.clip(xn@beta,-30,30)));v=np.maximum(w*p*(1-p),1e-8);h=xn.T@(v[:,None]*xn)+ridge*np.diag(reg);g=xn.T@(w*(p-y))+ridge*reg*beta;step=np.linalg.solve(h,g);beta-=step
        if np.linalg.norm(step)<1e-8:break
    return ContactHead(conditioned,float(ridge),float(threshold),tuple(mean),tuple(scale),tuple(beta))
def predict_contact(head,rows,latents):
    x=_matrix(rows,latents,head.conditioned);xn=np.c_[np.ones(len(x)),(x-np.asarray(head.x_mean))/np.asarray(head.x_scale)];return 1/(1+np.exp(-np.clip(xn@np.asarray(head.coef),-30,30)))

def predict(model:FactorizedTransition,rows,latents):
    base=predict_linear(model.baseline_continuous,rows,latents);latent=predict_linear(model.latent_continuous,rows,latents);continuous=base+model.blend*(latent-base);prob=predict_contact(model.contact,rows,latents);return[{'object_displacement_m':continuous[i,:2].tolist(),'next_object_velocity_m_s':continuous[i,2:4].tolist(),'normal_impulse_n_s':max(0.,float(continuous[i,4])),'contact_probability':float(prob[i]),'force_contact':bool(prob[i]>=model.contact.threshold)}for i in range(len(rows))]

def predict_baseline(model:FactorizedTransition,rows,latents):
    continuous=predict_linear(model.baseline_continuous,rows,latents);prob=predict_contact(model.baseline_contact,rows,latents);return[{'object_displacement_m':continuous[i,:2].tolist(),'next_object_velocity_m_s':continuous[i,2:4].tolist(),'normal_impulse_n_s':max(0.,float(continuous[i,4])),'contact_probability':float(prob[i]),'force_contact':bool(prob[i]>=model.baseline_contact.threshold)}for i in range(len(rows))]

__all__=['ContactHead','FactorizedTransition','LinearHead','features','fit_contact','fit_linear','from_dict','predict','predict_baseline','predict_contact','predict_linear']

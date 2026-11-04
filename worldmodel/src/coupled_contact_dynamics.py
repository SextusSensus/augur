"""Learned restitution demand with exact active-set multi-contact LCP solve."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError


def _case(value:Mapping)->dict:
    fields={"case_id","masses_kg","velocities_m_s","gaps_m","duration_s","restitutions"}
    if not isinstance(value,Mapping)or set(value)!=fields or not isinstance(value["case_id"],str)or not value["case_id"]:raise ContractValidationError("multicontact case fields differ")
    result=dict(value)
    for key,size in (("masses_kg",4),("velocities_m_s",4),("gaps_m",3),("restitutions",3)):
        x=np.asarray(value[key],dtype=float)
        if x.shape!=(size,)or not np.isfinite(x).all():raise ContractValidationError("multicontact vector differs")
        result[key]=x
    if np.any(result["masses_kg"]<=0)or np.any(result["gaps_m"]<0)or np.any((result["restitutions"]<0)|(result["restitutions"]>1))or isinstance(value["duration_s"],bool)or not isinstance(value["duration_s"],(int,float))or not math.isfinite(value["duration_s"])or value["duration_s"]<=0:raise ContractValidationError("multicontact physical domain differs")
    return result


def _system(c):
    closing=c["velocities_m_s"][:-1]-c["velocities_m_s"][1:];candidate=(closing>0)&(closing*c["duration_s"]>=c["gaps_m"]);indices=np.flatnonzero(candidate);j=np.zeros((len(indices),4))
    for row,index in enumerate(indices):j[row,index]=1.;j[row,index+1]=-1.
    a=j@np.diag(1/c["masses_kg"])@j.T
    return closing,candidate,indices,j,a


def solve_lcp(a,b,tolerance=1e-10):
    m=len(b)
    if m==0:return np.zeros(0),np.zeros(0),0
    solutions=[]
    for mask in range(1<<m):
        active=[i for i in range(m)if mask>>i&1];x=np.zeros(m)
        if active:
            try:x[active]=np.linalg.solve(a[np.ix_(active,active)],b[active])
            except np.linalg.LinAlgError:continue
        w=a@x-b
        if np.min(x,initial=0)>=-tolerance and np.min(w,initial=0)>=-tolerance and (not active or np.max(np.abs(w[active]),initial=0)<=tolerance):solutions.append((float(x@x),x,w,len(active)))
    if not solutions:raise ContractValidationError("multicontact LCP has no feasible active set")
    _,x,w,count=min(solutions,key=lambda item:(item[0],item[3]));x[np.abs(x)<tolerance]=0;w[np.abs(w)<tolerance]=0;return x,w,count


@dataclass(frozen=True,slots=True)
class CoupledContactModel:
    demand_weights:np.ndarray;fit_cases:int
    def __post_init__(self):
        if np.asarray(self.demand_weights).shape!=(2,)or not np.isfinite(self.demand_weights).all()or self.fit_cases<=0:raise ContractValidationError("multicontact model differs")


def exact_transition(case:Mapping):return _transition(_case(case),np.asarray([1.,1.]))
def _transition(c,weights,pairwise=False):
    closing,candidate,indices,j,a=_system(c);features=np.c_[closing[indices],closing[indices]*c["restitutions"][indices]] if len(indices)else np.zeros((0,2));b=features@weights
    if pairwise and len(indices):impulses=np.maximum(0,b/np.diag(a));w=a@impulses-b;active=int(np.sum(impulses>0))
    else:impulses,w,active=solve_lcp(a,b)
    velocity=c["velocities_m_s"]-(j.T@impulses)/c["masses_kg"] if len(indices)else c["velocities_m_s"].copy()
    full=np.zeros(3);full_w=np.zeros(3);full[indices]=impulses;full_w[indices]=w
    return{"velocities_m_s":velocity,"candidate_contacts":candidate,"impulses_n_s":full,"dual_residual":full_w,"active_contacts":active}
def fit(cases:Sequence[Mapping]):
    x=[];y=[]
    for case in cases:
        c=_case(case);closing,candidate,indices,_,_=_system(c)
        for i in indices:x.append([closing[i],closing[i]*c["restitutions"][i]]);y.append((1+c["restitutions"][i])*closing[i])
    if len(x)<2:raise ContractValidationError("multicontact fit support differs")
    matrix=np.asarray(x);weights=np.linalg.solve(matrix.T@matrix+1e-12*np.eye(2),matrix.T@np.asarray(y));return CoupledContactModel(weights,len(cases))
def predict(model:CoupledContactModel,case:Mapping,pairwise=False):return _transition(_case(case),model.demand_weights,pairwise)
__all__=["CoupledContactModel","exact_transition","fit","predict","solve_lcp"]

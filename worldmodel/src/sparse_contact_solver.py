"""Linear-per-sweep projected SOR for tridiagonal contact complementarity."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def tridiagonal_product(diagonal,off_diagonal,x):
 d=np.asarray(diagonal,float);o=np.asarray(off_diagonal,float);v=np.asarray(x,float)
 if d.ndim!=1 or v.shape!=d.shape or o.shape!=(max(0,len(d)-1),):raise ContractValidationError("tridiagonal LCP shape differs")
 y=d*v
 if len(o):y[:-1]+=o*v[1:];y[1:]+=o*v[:-1]
 return y
def solve_tridiagonal_lcp(diagonal,off_diagonal,b,tolerance=1e-10,max_iterations=200000,omega=1.9,initial=None):
 d=np.asarray(diagonal,float);o=np.asarray(off_diagonal,float);rhs=np.asarray(b,float)
 if d.ndim!=1 or len(d)==0 or rhs.shape!=d.shape or o.shape!=(len(d)-1,)or not np.isfinite(np.r_[d,o,rhs]).all()or np.any(d<=0)or tolerance<=0 or max_iterations<=0 or not 0<omega<2:raise ContractValidationError("sparse LCP inputs differ")
 x=np.zeros_like(d)if initial is None else np.asarray(initial,float).copy()
 if x.shape!=d.shape or np.any(x<0)or not np.isfinite(x).all():raise ContractValidationError("sparse LCP initial state differs")
 converged=False
 for iteration in range(1,max_iterations+1):
  for i in range(len(d)):
   sigma=(o[i-1]*x[i-1]if i else 0.)+(o[i]*x[i+1]if i<len(d)-1 else 0.);gauss=(rhs[i]-sigma)/d[i];x[i]=max(0.,x[i]+omega*(gauss-x[i]))
  w=tridiagonal_product(d,o,x)-rhs;projected=float(np.max(np.abs(x-np.maximum(0.,x-w/d))))
  if projected<=tolerance:converged=True;break
 if not converged:raise ContractValidationError("sparse LCP failed to converge")
 w=tridiagonal_product(d,o,x)-rhs
 return{"impulses":x,"dual":w,"iterations":iteration,"projected_residual":projected,"primal_violation":max(0.,-float(np.min(x))),"dual_violation":max(0.,-float(np.min(w))),"complementarity_residual":float(np.max(np.abs(x*w))),"matrix_terms_per_sweep":3*len(d)-2}
def stack_matrix(masses,dt):
 m=np.asarray(masses,float)
 if m.ndim!=1 or len(m)==0 or np.any(m<=0)or dt<=0:raise ContractValidationError("stack matrix inputs differ")
 inv=1/m;d=np.empty(len(m));d[0]=dt*inv[0]
 if len(m)>1:d[1:]=dt*(inv[:-1]+inv[1:])
 o=-dt*inv[:-1]
 return d,o
__all__=["solve_tridiagonal_lcp","stack_matrix","tridiagonal_product"]

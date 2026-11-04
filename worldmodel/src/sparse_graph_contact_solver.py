"""CSR diagonally preconditioned projected SOR for sparse contact graphs."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def csr_product(row_ptr,column_indices,values,x):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float);z=np.asarray(x,float);n=len(r)-1
 if n<=0 or r.shape!=(n+1,)or r[0]!=0 or r[-1]!=len(c)or len(c)!=len(v)or z.shape!=(n,):raise ContractValidationError("CSR product shape differs")
 out=np.empty(n)
 for i in range(n):out[i]=float(v[r[i]:r[i+1]]@z[c[r[i]:r[i+1]]])
 return out
def dense_to_csr(matrix,tolerance=0.):
 a=np.asarray(matrix,float)
 if a.ndim!=2 or a.shape[0]!=a.shape[1]or len(a)==0 or not np.isfinite(a).all()or not np.allclose(a,a.T,rtol=0,atol=1e-12):raise ContractValidationError("sparse contact matrix differs")
 row=[0];cols=[];vals=[]
 for i in range(len(a)):
  for j in np.flatnonzero(np.abs(a[i])>tolerance):cols.append(int(j));vals.append(float(a[i,j]))
  row.append(len(cols))
 return np.asarray(row),np.asarray(cols),np.asarray(vals)
def solve_csr_lcp(row_ptr,column_indices,values,b,tolerance=1e-10,max_iterations=200000,omega=1.4,initial=None):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float);rhs=np.asarray(b,float);n=len(rhs)
 if r.shape!=(n+1,)or r[0]!=0 or r[-1]!=len(c)or len(c)!=len(v)or np.any(c<0)or np.any(c>=n)or not np.isfinite(np.r_[v,rhs]).all()or tolerance<=0 or max_iterations<=0 or not 0<omega<2:raise ContractValidationError("CSR LCP inputs differ")
 diagonal=np.zeros(n)
 for i in range(n):
  hits=np.flatnonzero(c[r[i]:r[i+1]]==i)
  if len(hits)!=1:raise ContractValidationError("CSR diagonal differs")
  diagonal[i]=v[r[i]+hits[0]]
 if np.any(diagonal<=0):raise ContractValidationError("CSR diagonal is nonpositive")
 x=np.zeros(n)if initial is None else np.asarray(initial,float).copy()
 if x.shape!=(n,)or np.any(x<0)or not np.isfinite(x).all():raise ContractValidationError("CSR initial state differs")
 for iteration in range(1,max_iterations+1):
  for i in range(n):
   start,end=r[i],r[i+1];sigma=float(v[start:end]@x[c[start:end]])-diagonal[i]*x[i];gs=(rhs[i]-sigma)/diagonal[i];x[i]=max(0.,x[i]+omega*(gs-x[i]))
  w=csr_product(r,c,v,x)-rhs;projected=float(np.max(np.abs(x-np.maximum(0.,x-w/diagonal))))
  if projected<=tolerance:break
 else:raise ContractValidationError("CSR LCP failed to converge")
 w=csr_product(r,c,v,x)-rhs
 return{"impulses":x,"dual":w,"iterations":iteration,"projected_residual":projected,"primal_violation":max(0.,-float(np.min(x))),"dual_violation":max(0.,-float(np.min(w))),"complementarity_residual":float(np.max(np.abs(x*w))),"nonzeros":len(v),"matrix_terms_per_sweep":len(v)}
__all__=["csr_product","dense_to_csr","solve_csr_lcp"]

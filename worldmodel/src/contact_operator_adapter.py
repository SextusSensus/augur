"""Planar contact-scene adapters for analytic and impulse-response operators."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def validate_scene(scene):
 required={"masses","velocities","body_pairs","normals","tangents","friction","compliance"}
 if set(scene)!=required:raise ContractValidationError("contact scene schema differs")
 masses=np.asarray(scene["masses"],float);vel=np.asarray(scene["velocities"],float);pairs=np.asarray(scene["body_pairs"],int);normals=np.asarray(scene["normals"],float);tangents=np.asarray(scene["tangents"],float);mu=np.asarray(scene["friction"],float);eps=float(scene["compliance"]);bodies=len(masses);contacts=len(mu)
 if bodies==0 or vel.shape!=(bodies,2)or pairs.shape!=(contacts,2)or normals.shape!=(contacts,2)or tangents.shape!=(contacts,2)or not np.isfinite(masses).all()or np.any(masses<=0)or not np.isfinite(vel).all()or not np.isfinite(normals).all()or not np.isfinite(tangents).all()or not np.isfinite(mu).all()or np.any(mu<0)or not np.isfinite(eps)or eps<=0:raise ContractValidationError("contact scene values differ")
 if np.any(pairs< -1)or np.any(pairs>=bodies)or np.any(pairs[:,0]==pairs[:,1])or np.any(np.all(pairs==-1,axis=1)):raise ContractValidationError("contact scene bodies differ")
 if not np.allclose(np.linalg.norm(normals,axis=1),1,rtol=0,atol=1e-10)or not np.allclose(np.linalg.norm(tangents,axis=1),1,rtol=0,atol=1e-10)or not np.allclose(np.sum(normals*tangents,axis=1),0,rtol=0,atol=1e-10):raise ContractValidationError("contact frames are not orthonormal")
 if np.any(normals[:,0]*tangents[:,1]-normals[:,1]*tangents[:,0]<1-1e-10):raise ContractValidationError("contact frame orientation differs")
 return masses,vel,pairs,normals,tangents,mu,eps
def analytic_contact_operator(scene):
 masses,vel,pairs,normals,tangents,mu,eps=validate_scene(scene);contacts=len(mu);j=np.zeros((2*contacts,2*len(masses)))
 for i,(a,b)in enumerate(pairs):
  for body,sign in((a,-1),(b,1)):
   if body>=0:j[2*i,2*body:2*body+2]=sign*normals[i];j[2*i+1,2*body:2*body+2]=sign*tangents[i]
 matrix=j@np.diag(np.repeat(1/masses,2))@j.T+eps*np.eye(2*contacts);demand=-j@vel.reshape(-1);return{"matrix":matrix,"demand":demand,"friction":mu.copy(),"backend":"analytic_jacobian","probe_calls":0}
def _apply_impulses(masses,vel,pairs,normals,tangents,impulses):
 out=vel.copy()
 for i,(a,b)in enumerate(pairs):
  impulse=normals[i]*impulses[2*i]+tangents[i]*impulses[2*i+1]
  if a>=0:out[a]-=impulse/masses[a]
  if b>=0:out[b]+=impulse/masses[b]
 return out
def _observe_relative(vel,pairs,normals,tangents):
 observed=np.empty(2*len(pairs))
 for i,(a,b)in enumerate(pairs):
  relative=(vel[b]if b>=0 else 0)-(vel[a]if a>=0 else 0);observed[2*i]=normals[i]@relative;observed[2*i+1]=tangents[i]@relative
 return observed
def probe_contact_operator(scene):
 masses,vel,pairs,normals,tangents,mu,eps=validate_scene(scene);n=2*len(mu);zero=np.zeros(n);baseline=_observe_relative(_apply_impulses(masses,vel,pairs,normals,tangents,zero),pairs,normals,tangents);matrix=np.empty((n,n))
 for column in range(n):
  impulse=np.zeros(n);impulse[column]=1.;response=_observe_relative(_apply_impulses(masses,vel,pairs,normals,tangents,impulse),pairs,normals,tangents);matrix[:,column]=response-baseline;matrix[column,column]+=eps
 return{"matrix":matrix,"demand":-baseline,"friction":mu.copy(),"backend":"impulse_response_probe","probe_calls":n+1}
def validate_operator_transfer(reference,candidate,tolerance=1e-10):
 if tolerance<=0:raise ContractValidationError("operator transfer tolerance differs")
 authority={"runtime_active":False,"command_executed":False,"hardware_approved":False};keys=("matrix","demand","friction")
 try:
  arrays=[tuple(np.asarray(item[key],float)for key in keys)for item in(reference,candidate)];(ar,dr,mr),(ac,dc,mc)=arrays
  if ar.shape!=ac.shape or dr.shape!=dc.shape or mr.shape!=mc.shape or ar.shape!=(len(dr),len(dr))or len(dr)!=2*len(mr):raise ContractValidationError("operator transfer shapes differ")
  for matrix in(ar,ac):
   if not np.isfinite(matrix).all()or not np.allclose(matrix,matrix.T,rtol=0,atol=tolerance):raise ContractValidationError("operator transfer symmetry differs")
   np.linalg.cholesky(matrix)
  matrix_error=float(np.max(np.abs(ar-ac)));demand_error=float(np.max(np.abs(dr-dc)));friction_error=float(np.max(np.abs(mr-mc)))
 except(ContractValidationError,ValueError,np.linalg.LinAlgError):return{"status":"abstained_operator_mismatch","operator":None,"matrix_error":None,"demand_error":None,"friction_error":None,"authority":authority}
 if max(matrix_error,demand_error,friction_error)>tolerance:return{"status":"abstained_operator_mismatch","operator":None,"matrix_error":matrix_error,"demand_error":demand_error,"friction_error":friction_error,"authority":authority}
 return{"status":"validated_operator_transfer","operator":{"matrix":ac.copy(),"demand":dc.copy(),"friction":mc.copy()},"matrix_error":matrix_error,"demand_error":demand_error,"friction_error":friction_error,"authority":authority}
__all__=["validate_scene","analytic_contact_operator","probe_contact_operator","validate_operator_transfer"]

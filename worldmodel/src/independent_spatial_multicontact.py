"""Block-independent composition of certified spatial Coulomb contacts."""
from __future__ import annotations
import numpy as np
from .conditional_spatial_kkt import certify_spatial_contact_optimality
from .contracts import ContractValidationError
def solve_independent_spatial_contacts(operator,demand,friction,coupling_tolerance=1e-12):
 a=np.asarray(operator,float);d=np.asarray(demand,float);mu=np.asarray(friction,float);n=len(mu);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if n==0 or a.shape!=(3*n,3*n)or d.shape!=(3*n,)or not np.isfinite(a).all()or not np.isfinite(d).all()or not np.isfinite(mu).all()or np.any(mu<0):raise ContractValidationError("independent spatial multicontact inputs differ")
 mask=np.ones_like(a,bool)
 for i in range(n):mask[3*i:3*i+3,3*i:3*i+3]=False
 if np.max(np.abs(a[mask]),initial=0)>coupling_tolerance:raise ContractValidationError("cross-contact coupling unsupported")
 contacts=[certify_spatial_contact_optimality(a[3*i:3*i+3,3*i:3*i+3],d[3*i:3*i+3],mu[i],coupling_tolerance=coupling_tolerance)for i in range(n)];return{"schema_version":"worldmodel-independent-spatial-multicontact/1.0","status":"accepted_independent_spatial_contacts","impulses":np.concatenate([x["contact"]["impulse"]for x in contacts]),"contact_velocity":np.concatenate([x["contact"]["contact_velocity"]for x in contacts]),"modes":tuple(x["contact"]["mode"]for x in contacts),"contacts":contacts,"objective":sum(x["contact"]["objective"]for x in contacts),"authority":authority}
__all__=["solve_independent_spatial_contacts"]

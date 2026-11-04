"""Globally passive capped compression/expansion for simultaneous normal impact."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .simultaneous_frictionless_impact import derive_simultaneous_frictionless_impulses

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def derive_globally_passive_simultaneous_impulses(bodies,masses,body_inertias,contacts,restitution,mode_budget=256,tolerance=1e-10):
 if not np.isfinite(restitution)or restitution<0 or restitution>1:raise ContractValidationError("global restitution differs")
 compression_contacts=[]
 for x in contacts:
  if not isinstance(x,dict):raise ContractValidationError("global impact contact differs")
  y=dict(x);y["restitution"]=0.;compression_contacts.append(y)
 compression=derive_simultaneous_frictionless_impulses(bodies,masses,body_inertias,compression_contacts,mode_budget=mode_budget,tolerance=tolerance);authority=_authority()
 if compression["contact_impulses"]is None:return{"schema_version":"worldmodel-globally-passive-simultaneous-impact/1.0","status":compression["status"],"contact_impulses":None,"body_velocity_after":None,"compression":compression,"authority":authority}
 u=compression["pre_normal_velocity"];a=compression["contact_mobility"];lc=compression["contact_impulses"];z=a@lc;target=1+float(restitution);caps=[]
 for i in range(len(u)):
  if z[i]<-tolerance:caps.append((float(-u[i]/z[i]),i))
 minimum=min((x[0]for x in caps),default=target)
 if minimum<1-10*tolerance:return{"schema_version":"worldmodel-globally-passive-simultaneous-impact/1.0","status":"abstained_inconsistent_compression","contact_impulses":None,"body_velocity_after":None,"compression":compression,"authority":authority}
 alpha=float(min(target,max(1.,minimum)));lam=alpha*lc;q0=compression["generalized_velocity_before"];q1=q0+alpha*(compression["generalized_velocity_after"]-q0);post=u+alpha*z;linear=alpha*compression["body_linear_impulses_world"];angular=alpha*compression["body_angular_impulses_body"];quadratic=float(lc@a@lc);energy=float(.5*alpha*(alpha-2)*quadratic);direct=float(u@lam+.5*lam@a@lam);limiting=tuple(i for cap,i in caps if cap<=alpha+10*tolerance)
 return{"schema_version":"worldmodel-globally-passive-simultaneous-impact/1.0","status":"derived_globally_passive_simultaneous_impact","contact_impulses":lam,"compression_impulses":lc,"pre_normal_velocity":u,"compression_post_normal_velocity":compression["post_normal_velocity"],"post_normal_velocity":post,"contact_mobility":a,"generalized_velocity_before":q0,"generalized_velocity_after":q1,"body_linear_impulses_world":linear,"body_angular_impulses_body":angular,"requested_restitution":float(restitution),"target_expansion_scale":target,"expansion_scale":alpha,"achieved_restitution":alpha-1.,"expansion_capped":bool(alpha<target-10*tolerance),"limiting_contacts":limiting,"compression_complementarity_residual":compression["complementarity_residual"],"energy_change":energy,"direct_energy_change":direct,"energy_identity_residual":float(abs(energy-direct)),"required_modes":compression["required_modes"],"modes_evaluated":compression["modes_evaluated"],"compression":compression,"authority":authority}
__all__=["derive_globally_passive_simultaneous_impulses"]

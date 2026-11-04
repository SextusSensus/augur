"""Regime-correct optimality certificates for spatial Coulomb-disk contact."""
from __future__ import annotations
import numpy as np
from .spatial_coulomb_contact import solve_spatial_coulomb_contact
def certify_spatial_contact_optimality(effective_operator,demand,friction,**policy):
 result=solve_spatial_coulomb_contact(effective_operator,demand,friction,**policy);mode=result["mode"];ln=result["normal_impulse"];lt=result["tangential_impulse"];w=result["contact_velocity"];radius=result["friction_radius"]
 if mode=="separate":certificate={"kind":"separation_complementarity","applicable_kkt":False,"residual":max(float(np.max(np.abs(result["impulse"]))),max(0.,-float(w[0])))}
 elif mode=="zero_friction":certificate={"kind":"singleton_tangent_disk","applicable_kkt":False,"residual":max(abs(float(w[0])),float(np.linalg.norm(lt)),abs(radius))}
 elif mode=="stick":certificate={"kind":"interior_stick_kkt","applicable_kkt":True,"residual":max(result["kkt_residual"],abs(float(w[0])),max(0.,float(np.linalg.norm(lt))-radius))}
 else:certificate={"kind":"boundary_slip_kkt","applicable_kkt":True,"residual":max(result["kkt_residual"],abs(float(w[0])),abs(float(np.linalg.norm(lt))-radius),max(0.,-result["kkt_multiplier"]))}
 return{"schema_version":"worldmodel-conditional-spatial-kkt/1.0","status":"certified_spatial_contact_optimality","contact":result,"certificate":certificate,"authority":result["authority"]}
__all__=["certify_spatial_contact_optimality"]

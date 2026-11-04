"""Radially polished and fully recertified product-cone friction."""
from __future__ import annotations
from .product_cone_maximum_dissipation import derive_product_cone_maximum_dissipation

def derive_radially_polished_cone_friction(*args,**kwargs):
 kwargs["accept_complete_certificate_without_optimizer_success"]=True
 kwargs["radial_polish_unsuccessful_candidate"]=True
 out=derive_product_cone_maximum_dissipation(*args,**kwargs)
 out["schema_version"]="worldmodel-radially-polished-cone-certificate/1.0"
 if out.get("contact_impulses_normal")is not None:
  out["status"]=("derived_unchanged_optimizer_cone_solution"if out["optimizer_success"]else"derived_radially_polished_cone_solution")
  out["radial_polish_applied"]=not out["optimizer_success"]
 else:out["radial_polish_applied"]=False
 return out

__all__=["derive_radially_polished_cone_friction"]

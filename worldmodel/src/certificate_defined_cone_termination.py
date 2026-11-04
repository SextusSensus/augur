"""Certificate-defined termination for the convex product-cone friction solve."""
from __future__ import annotations
from .product_cone_maximum_dissipation import derive_product_cone_maximum_dissipation

def derive_certificate_defined_cone_friction(*args,**kwargs):
 kwargs["accept_complete_certificate_without_optimizer_success"]=True
 out=derive_product_cone_maximum_dissipation(*args,**kwargs)
 out["schema_version"]="worldmodel-certificate-defined-cone-termination/1.0"
 if out.get("contact_impulses_normal")is not None:
  out["status"]=("derived_optimizer_and_certificate_cone_solution"if out["optimizer_success"]else"derived_certificate_defined_cone_solution")
  out["accepted_by_complete_certificate"]=True
 else:out["accepted_by_complete_certificate"]=False
 return out

__all__=["derive_certificate_defined_cone_friction"]

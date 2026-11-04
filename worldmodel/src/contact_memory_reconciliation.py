"""Identity-based birth, retention, reordering, and death for contact memory."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _new_contact():return{"regime":"separate","age_steps":0,"normal_world":None,"elastic_displacement_world":np.zeros(3),"cumulative_plastic_slip":0.,"stiffness":None,"stored_energy":0.,"event":"birth"}

def empty_elastoplastic_memory(step=0,time=0.):
 return{"schema_version":"worldmodel-spatial-elastoplastic-friction/1.0","status":"empty_spatial_elastoplastic_friction","step":step,"time":float(time),"contact_ids":(),"contacts":[],"forces":None,"impulses":None,"authority":_authority()}

def reconcile_contact_memory(previous,contact_ids):
 ids=tuple(contact_ids)
 if len(set(ids))!=len(ids)or any(not isinstance(x,str)or not x for x in ids):raise ContractValidationError("temporal contact identities differ")
 if previous.get("schema_version")!="worldmodel-spatial-elastoplastic-friction/1.0"or len(previous.get("contact_ids",()))!=len(previous.get("contacts",[])):raise ContractValidationError("temporal contact memory differs")
 old_ids=tuple(previous["contact_ids"]);old=dict(zip(old_ids,previous["contacts"]));contacts=[old[x] if x in old else _new_contact()for x in ids]
 released=tuple(x for x in old_ids if x not in set(ids));released_energy=float(sum(float(old[x].get("stored_energy",0.))for x in released))
 return{"memory":{"schema_version":"worldmodel-spatial-elastoplastic-friction/1.0","status":"reconciled_spatial_elastoplastic_friction","step":previous["step"],"time":float(previous["time"]),"contact_ids":ids,"contacts":contacts,"forces":None,"impulses":None,"authority":_authority()},"born":tuple(x for x in ids if x not in old),"retained":tuple(x for x in ids if x in old),"released":released,"released_stored_energy":released_energy}

__all__=["empty_elastoplastic_memory","reconcile_contact_memory"]

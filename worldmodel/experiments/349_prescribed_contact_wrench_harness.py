"""Round 349 component regression: prescribed contact wrenches are validated, never replaced."""
import ctypes as C,importlib.util,json,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];DLL=R/'build/round349/Release/worldmodel_action_filter.dll'
spec=importlib.util.spec_from_file_location('r344',R/'experiments/344_floating_base_contact_feasibility_harness.py');v14=importlib.util.module_from_spec(spec);spec.loader.exec_module(v14)
def invoke(fn,local,c=None,q=None,prefill=0xA5):
 c=c or v14.contact(1);q=q or v14.req();b=v14.base();cs=(v14.Contact*1)(c);w=(v14.Out*1)();w[0].size=C.sizeof(v14.Out);w[0].abi=14;w[0].contact_id=c.contact_id;w[0].body_id=c.body_id;w[0].local=(C.c_double*6)(*local);s=v14.Sum();C.memset(C.byref(s),prefill,C.sizeof(s));before=bytes(w);rc=fn(C.byref(q),C.byref(b),cs,1,w,1,C.byref(s));return rc,w,s,before,bytes(w)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_prescribed_contact_wrenches;fn.restype=C.c_uint32;fn.argtypes=[C.POINTER(v14.Req),C.POINTER(v14.Base),C.POINTER(v14.Contact),C.c_uint32,C.POINTER(v14.Out),C.c_uint32,C.POINTER(v14.Sum)]
 _,exact,se,be,ae=invoke(fn,(0,0,98.1,0,0,0));_,deficit,sd,bd,ad=invoke(fn,(0,0,97,0,0,0));_,outside,so,bo,ao=invoke(fn,(60,0,98.1,0,0,0))
 no_substitution=be==ae and bd==ad and bo==ao
 # Nonzero angular acceleration independently exercises R I R^T moment balance.
 q=v14.req();q.alpha=(C.c_double*3)(1,2,3);required=np.array([0,0,98.1,1,2,3.]);_,angular,sa,ba,aa=invoke(fn,required,q=q)
 invalid=[]
 for field,value in [('stable',0),('mu',-1),('nmax',0)]:
  c=v14.contact(1);setattr(c,field,value);rc,w,s,b0,b1=invoke(fn,(0,0,98.1,0,0,0),c=c);invalid.append(rc!=0 and b0==b1)
 gates=[
  ('exact_static_prescribed_wrench_passes',se.feasible and se.residual<1e-10),
  ('balance_deficit_fails_without_substitution',not sd.feasible and abs(sd.residual-1.1)<1e-10 and no_substitution),
  ('cone_violation_fails_without_projection',not so.feasible and abs(so.cone-10.95)<1e-10 and no_substitution),
  ('nonzero_angular_inertia_balance',sa.feasible and sa.residual<1e-10),
  ('invalid_support_fails_without_wrench_write',all(invalid)),
 ]
 src=(R/'native/worldmodel_floating_contact.cpp').read_bytes();report={'round':349,'scope':'prescribed-wrench component regression; subsumed by sealed Round 349','result':'PASS' if all(x for _,x in gates) else 'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'exact_balance_residual':se.residual,'deficit_balance_residual':sd.residual,'cone_violation':so.cone,'angular_balance_residual':sa.residual,'prescribed_bytes_unchanged':no_substitution,'source_sha256':hashlib.sha256(src).hexdigest(),'canonical_round_evidence':'data/round-349-closed-loop-contact-load-propagation.json','project_complete':False}}
 (R/'data/round-349-prescribed-contact-wrench-component.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if all(x for _,x in gates)else 1
if __name__=='__main__':main()

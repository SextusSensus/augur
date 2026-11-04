"""Focused logical ABI107 robust calibrated affine transform verifier."""
import ctypes as C
import importlib.util
import json
import math
import pathlib
import subprocess

R=pathlib.Path(__file__).resolve().parents[1]; DLL=R/"build-round443/Release/worldmodel_action_filter.dll"; MAX=32
def load(name,filename):
 spec=importlib.util.spec_from_file_location(name,R/"experiments"/filename); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
p=load("r442_for_443","442_robust_embodiment_axis_mapping_harness.py"); Mapping=p.Cert

class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]
 _fields_ += [(z,C.c_uint64)for z in("evidence","calibration_id","provenance","schema","mapping_identity","candidate","embodiment","space")]
 _fields_ += [("axes",C.c_uint64*MAX),("source_units",C.c_uint32*MAX),("target_units",C.c_uint32*MAX),("gains",C.c_double*MAX),("offsets",C.c_double*MAX),("mapping",C.POINTER(Mapping))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","valid","abstained","revision","mode","count","reserved")]
 _fields_ += [(z,C.c_uint64)for z in("evidence","calibration_id","provenance","schema","mapping_identity","mapping_id","candidate","context_identity","embodiment","space","live_state_identity")]
 _fields_ += [("axes",C.c_uint64*MAX),("source_units",C.c_uint32*MAX),("target_units",C.c_uint32*MAX),("gains",C.c_double*MAX),("offsets",C.c_double*MAX),("values",C.c_double*MAX),("lowers",C.c_double*MAX),("uppers",C.c_double*MAX)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","valid","abstained","proposal","mode","count","controller","runtime","hardware","execution","policy","safety")]
 _fields_ += [(z,C.c_uint64)for z in("calibration_id","candidate","embodiment","space","live_state_identity")]

def identity(lib,x):return p.identity(lib,x)
def call(lib,mapping,gains=None,offsets=None,target_units=None,expected=None,candidate=None,embodiment=None,space=None,count=None,mutate=None):
 count=mapping.count if count is None else count; gains=gains if gains is not None else [1.]*count; offsets=offsets if offsets is not None else [0.]*count
 target_units=target_units if target_units is not None else list(mapping.units[:count]); expected=identity(lib,mapping)if expected is None else expected
 candidate=mapping.candidate if candidate is None else candidate; embodiment=mapping.target_embodiment if embodiment is None else embodiment; space=mapping.target_space if space is None else space
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),107,1,1,count;q.evidence,q.calibration_id,q.provenance,q.schema=44301,44302,44303,44304
 q.mapping_identity,q.candidate,q.embodiment,q.space=expected,candidate,embodiment,space
 for i in range(count):q.axes[i],q.source_units[i],q.target_units[i],q.gains[i],q.offsets[i]=mapping.target_axes[i],mapping.units[i],target_units[i],gains[i],offsets[i]
 q.mapping=C.pointer(mapping)
 if mutate:mutate(q)
 c,s=Cert(),Summary();C.memset(C.byref(c),0xA5,C.sizeof(c));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(c),bytes(s)
 rc=lib.wm_apply_robust_calibrated_axis_transform(C.byref(q),C.byref(c),C.byref(s));return rc,c,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def clone(x):return type(x).from_buffer_copy(bytes(x))

def main():
 lib=C.CDLL(str(DLL));lib.wm_apply_robust_calibrated_axis_transform.restype=C.c_uint32
 expectation,chance,cvar,tree,keep=p.p.r.f.p.f.p.r435.parents(lib);base_call=p.p.r.f.p.f.p.r435.call(lib,expectation,chance,cvar,tree);assert base_call[0]==0;base=base_call[1]
 best=p.p.r.f.p.f.p.candidate(base,1,(.1,.2),(.2,.3),4);worse=p.p.r.f.p.f.p.candidate(base,2,(.5,.6),(.7,.8),6)
 frontier=p.p.r.f.p.f.invoke(lib,[best,worse])[1];proposal=p.p.r.f.p.call(lib,frontier)[1];fresh=p.p.r.f.call(lib,proposal,(100,110,10))[1];live=p.p.r.call(lib,fresh)[1]
 stale_live=p.p.r.call(lib,p.p.r.f.call(lib,proposal,(100,111,10))[1])[1]
 fixtures=[(1,[1,2],[.1,-.2],[-1.,-1.],[1.,1.]),(2,[3,4],[.2,-.3],[-2.,-2.],[2.,2.]),(3,[5,5],[1.,-1.],[-5.,-5.],[5.,5.]),(4,[6],[.4],[0.],[1.])]
 actions=[p.p.call(lib,live,*x)[1]for x in fixtures];mappings=[p.call(lib,a,list(a.axes[:a.count]),[1]*a.count)[1]for a in actions]
 transforms=[]
 for m in mappings:
  cases=[([1.]*m.count,[0.]*m.count),([2.]*m.count,[0.]*m.count),([1.]*m.count,[.25]*m.count),([.5]*m.count,[.25]*m.count)]
  if m.mode==4:cases=[([1.],[0.]),([.5],[0.]),([.5],[.25]),([.25],[.25])]
  transforms.append([(g,b,call(lib,m,g,b))for g,b in cases])
 transform_ok=True
 for m,cases in zip(mappings,transforms):
  for gains,offsets,result in cases:
   transform_ok &= result[0]==0 and result[1].valid and result[1].candidate==m.candidate and result[1].mapping_identity==identity(lib,m)
   for i in range(m.count):
    transform_ok &= result[1].values[i]==gains[i]*m.values[i]+offsets[i]
    transform_ok &= result[1].lowers[i]<=result[1].values[i]<=result[1].uppers[i]
    transform_ok &= result[1].lowers[i]==gains[i]*m.lowers[i]+offsets[i] and result[1].uppers[i]==gains[i]*m.uppers[i]+offsets[i]
 abstain_action=p.p.call(lib,stale_live,0,candidate=0)[1];abstain_mapping=p.call(lib,abstain_action,[],[],candidate=0)[1];abstention=call(lib,abstain_mapping,candidate=0)
 abstention_ok=abstention[0]==0 and abstention[1].abstained and not abstention[1].count
 m=mappings[0]
 bad=[call(lib,m,expected=identity(lib,m)+1),call(lib,m,candidate=m.candidate+1),call(lib,m,embodiment=m.target_embodiment+1),call(lib,m,space=m.target_space+1),call(lib,m,count=1),
      call(lib,m,target_units=[5,5]),call(lib,m,gains=[0.,1.]),call(lib,m,gains=[-1.,1.]),call(lib,m,gains=[math.nan,1.]),call(lib,m,offsets=[math.inf,0.]),call(lib,m,gains=[1e308,1.],offsets=[1e308,0.]),call(lib,abstain_mapping,gains=[1.],offsets=[0.],candidate=0,count=1)]
 bad.append(call(lib,m,mutate=lambda q:q.axes.__setitem__(0,q.axes[0]+1)))
 bad.append(call(lib,m,mutate=lambda q:(q.axes.__setitem__(q.count,99),q.source_units.__setitem__(q.count,1),q.target_units.__setitem__(q.count,1),q.gains.__setitem__(q.count,1.))))
 gripper=mappings[3];bad.append(call(lib,gripper,gains=[1.],offsets=[-.1]))
 nonfinite=clone(m);nonfinite.values[0]=math.nan;bad.append(call(lib,nonfinite))
 malformed=clone(m);malformed.valid=0;bad.append(call(lib,malformed))
 refusal_codes=[x[0]for x in bad];refusal_ok=all(rejected(x)for x in bad)
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),107,1,1,m.count;q.evidence,q.calibration_id,q.provenance,q.schema=1,2,3,4;q.mapping_identity,q.candidate,q.embodiment,q.space=identity(lib,m),m.candidate,m.target_embodiment,m.target_space
 for i in range(m.count):q.axes[i],q.source_units[i],q.target_units[i],q.gains[i]=m.target_axes[i],m.units[i],m.units[i],1.
 q.mapping=C.pointer(m);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before_alias=bytes(shared);alias_rc=lib.wm_apply_robust_calibrated_axis_transform(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias_rc==7 and bytes(shared)==before_alias
 deterministic=bytes(transforms[0][0][2][1])==bytes(call(lib,mappings[0])[1]);authority=not any((transforms[0][0][2][2].controller,transforms[0][0][2][2].runtime,transforms[0][0][2][2].hardware,transforms[0][0][2][2].execution,transforms[0][0][2][2].policy,transforms[0][0][2][2].safety))
 metadata=json.loads((R/"build-round443/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round443"),"-C","Release","--output-on-failure"],capture_output=True,text=True);count=suite.stdout.count("   Passed")
 gates={"identity_scale_offset_combined_affine_all_modes":transform_ok,"upstream_abstention_is_structurally_empty":abstention_ok,"coverage_units_gain_output_range_tail_lineage_alias_reject_atomically":refusal_ok and alias_ok,"deterministic_containing_affine_receipt":deterministic,"controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi107":metadata.get("package_version")=="1.7.0"and metadata.get("robust_calibrated_axis_transform_abi_version")==107,"native_suite_110_of_110":suite.returncode==0 and count==110}
 report={"round":443,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":refusal_codes,"alias_code":alias_rc,"transform":"y=g*x+b, g>0","native_tests":f"{count}/110","execution_authorized":False,"project_complete":False};(R/"data/round-443-robust-calibrated-axis-transform.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())

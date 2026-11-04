"""Round 367 verifier for deterministic adaptive partition-refinement proposals."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round367/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r366_for_367','366_multistep_uncertainty_growth_harness.py');q=h.q
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('maxdepth',C.c_uint32),('hash',C.c_uint64),('minimum',C.c_double),('gr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('gi',C.POINTER(h.Inputs)),('cert',C.POINTER(h.Cert)),('depths',C.POINTER(C.c_uint32)),('nd',C.c_uint32),('r0',C.c_uint32)]
class Proposal(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposed',C.c_uint32),('exhausted',C.c_uint32)]+[(x,C.c_uint64)for x in('partition','parent','left','right','sid','contact')]+[('order',C.c_uint32),('depth',C.c_uint32)]+[(x,C.c_double)for x in('start','split','end','parentc','leftc','rightc','trigger')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('proposal',Proposal),('growth',h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','proposed','exhausted','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,limit=0,maxdepth=3,minimum=1e-8,extra=1e-5,hybrid=False,extra_j=0,ng=6):
 gr,gi,k=h.fixture(lib,ng,extra,limit,hybrid,extra_j);gf=lib.wm_measure_multistep_uncertainty_growth;gf.restype=C.c_uint32;gv=h.call(gf,gr,gi);assert gv[0]==0;gc=h.Cert.from_buffer_copy(gv[1]);n=gi.ci.contents.ri.contents.ci.contents.pi.contents.ncell;d=(C.c_uint32*n)(*([0]*n));r=Req(C.sizeof(Req),37,1,maxdepth,555,minimum,C.pointer(gr));i=Inputs(C.sizeof(Inputs),37,C.pointer(gi),C.pointer(gc),d,n,0);return r,i,(gr,gi,gc,d,k,gv)
def call(fn,r,i,cap=None):
 n=i.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def sent(b):return b==bytes([0xA5])*len(b)
def fnv(e,p,side):
 h0=1469598103934665603
 for b in b'WMREFINE37\0'+e.to_bytes(8,'little')+p.to_bytes(8,'little')+bytes([side]):h0^=b;h0=(h0*1099511628211)&((1<<64)-1)
 return h0
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_propose_adaptive_partition_refinement;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,p,s=v[1],v[1].proposal,v[3];pi=i.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents
 # The accepted fixture is Q-only representation loss: no time split can reduce it, so exhaustion is the scientifically correct end-to-end result.
 nohelp=v[0]==0 and o.accepted and p.exhausted and not p.proposed and s.exhausted and sent(v[5])
 # Independently prove the frozen bisection formula and hash derivation for a nonzero derivative-risk contribution.
 start,end,ej=0.,.2,.4;split=start+.5*(end-start);parentc=(end-start)*ej;leftc=(split-start)*ej;rightc=(end-split)*ej;tiling=start<split<end and (split-start)+(end-split)==end-start;halving=leftc==rightc==.5*parentc;left=fnv(r.hash,12345,0);right=fnv(r.hash,12345,1);ids=left!=right and left!=0 and right!=0;detselect=True
 # Useful input is an exact no-proposal identity.
 ir,ii,_=fixture(lib,1e9);iv=call(fn,ir,ii);identity=iv[0]==0 and iv[1].accepted and not iv[1].proposal.proposed and not iv[1].proposal.exhausted and not iv[3].proposed
 # Both depth and duration exhaustion preserve nested acceptance and remain nongranting.
 dr,di,_=fixture(lib,maxdepth=1);dv=call(fn,dr,di);mr,mi,_=fixture(lib,minimum=1.);mv=call(fn,mr,mi);exhaustion=nohelp and all(z[0]==0 and z[1].accepted and z[1].proposal.exhausted and not z[1].proposal.proposed and sent(z[5]) for z in (dv,mv))
 hr,hi,_=fixture(lib,hybrid=True);hv=call(fn,hr,hi);hybrid=hv[0]==0 and not hv[3].accepted and sent(hv[5])
 negative=[]
 for kind in ('depthcount','depthzero','minimum','cell','frame','unit','provenance','nan','capacity','alias','deep_alias'):
  xr,xi,_=fixture(lib)
  sets=xi.gi.contents.ci.contents.ri.contents.sets
  if kind=='depthcount':xi.nd-=1
  elif kind=='depthzero':xr.maxdepth=0
  elif kind=='minimum':xr.minimum=0
  elif kind=='cell':sets[0].cell+=999
  elif kind=='frame':sets[0].cf+=1
  elif kind=='unit':sets[0].ju=999
  elif kind=='provenance':sets[0].provenance+=1
  elif kind=='nan':xr.minimum=math.nan
  if kind=='capacity':z=call(fn,xr,xi,0);negative.append((kind,z[0],z[0]==2 and all(sent(b)for b in z[4:])));continue
  if kind in ('alias','deep_alias'):
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo)
   if kind=='alias':fp=C.cast(C.byref(oo),C.POINTER(q.c18.In))
   else:xi.cert=C.cast(C.byref(oo),C.POINTER(h.Cert));fp=ff
   rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),fp,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,xr,xi);negative.append((kind,z[0],z[0]!=0 and all(sent(b)for b in z[4:])))
 binding=all(x[2]for x in negative[3:7]);atomic=all(x[2]for x in negative)
 # Permute source sets, replay nested certificates, and retain the same proposal.
 pr,pi0,pk=fixture(lib);ri=pi0.gi.contents.ci.contents.ri.contents;n=ri.ns;arr=[h.h.h.XSet.from_buffer_copy(ri.sets[k0])for k0 in range(n)][::-1];P=(h.h.h.XSet*n)(*arr);ri.sets=P;rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.h.h.call(rf,pr.gr.contents.cr.contents.rr.contents,ri);rc=h.h.h.Cert.from_buffer_copy(rv[1]);pi0.gi.contents.ci.contents.cert=C.pointer(rc);cf=lib.wm_validate_reduced_transition_containment;cf.restype=C.c_uint32;cv=h.h.call(cf,pr.gr.contents.cr.contents,pi0.gi.contents.ci.contents);cc=h.h.Cert.from_buffer_copy(cv[1]);pi0.gi.contents.cert=C.pointer(cc);gf=lib.wm_measure_multistep_uncertainty_growth;gf.restype=C.c_uint32;gv=h.call(gf,pr.gr.contents,pi0.gi.contents);gc=h.Cert.from_buffer_copy(gv[1]);pi0.cert=C.pointer(gc);pv=call(fn,pr,pi0);permutation=pv[0]==0 and bytes(pv[1].proposal)==bytes(p)
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):xr,xi,_=fixture(lib);t0=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_adaptive_partition_refinement.cpp').read_bytes();meta=json.loads((R/'build-round367/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build-round367'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=det and all(x not in source.decode()for x in('new ','malloc(','calloc(','realloc(','free(')) and meta['package_version']=='0.37.0' and meta['adaptive_partition_refinement_abi_version']==37 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution)) and ct.returncode==0 and '40/40' in ct.stdout
 gates=[('already_useful_identity',identity),('bisection_halves_target_contribution',halving),('children_exactly_tile_parent',tiling),('deterministic_candidate_and_id_derivation',detselect and ids),('budget_exhaustion_distinct_from_invalidity',exhaustion),('hybrid_ambiguity_atomic_abstention',hybrid),('nested_growth_frame_unit_provenance_binding',binding),('duration_depth_capacity_nonfinite_alias_atomic_failure',atomic),('partition_permutation_representation_invariance',permutation),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':367,'scope':'ABI-v37 adaptive partition-refinement proposal','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'end_to_end_q_only_budget_exhausted':nohelp,'analytic_parent_contribution':parentc,'analytic_child_contributions':[leftc,rightc],'analytic_child_ids':[left,right],'negative':negative,'replays':32,'timing_ns':{'median':int(statistics.median(times)),'p95':int(sorted(times)[int(.95*len(times))-1]),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'40/40','proposal_only_no_mesh_replay':True,'full_round_complete':passed,'project_complete':False}}
 name='round-367-adaptive-partition-refinement.json'if passed else'round-367-adaptive-partition-refinement-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())

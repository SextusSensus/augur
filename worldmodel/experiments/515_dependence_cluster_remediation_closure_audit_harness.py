"""Focused ABI179 genuine cluster-remediation closure verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round515/Release/worldmodel_action_filter.dll";S=7;U=64;A=7;NEW=2**32-1;REPLACED=(7,11,15)
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m514=load("r514_for_515","514_dependence_cluster_remediation_manifest_harness.py");m512=m514.m512;m510=m512.m510
class Disposition(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","disposition","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("baseline_unit","post_unit","session","receipt")]
class Lineage(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","origin","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("post_unit","session","receipt")]
class Execution(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","baseline_units","post_units","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal")]+[("baseline",Disposition*U),("post",Lineage*U)]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_remediation","expected_remediation_summary","expected_baseline_manifest","expected_execution","expected_post","expected_post_summary","expected_post_manifest")]+[("remediation",C.POINTER(m514.Cert)),("remediation_summary",C.POINTER(m514.Summary)),("baseline_manifest",C.POINTER(m512.ClusterManifest)),("execution",C.POINTER(Execution)),("post_certificate",C.POINTER(m512.Cert)),("post_summary",C.POINTER(m512.Summary)),("post_manifest",C.POINTER(m512.ClusterManifest))]
class Result(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","required_mask","closed_mask","unresolved_mask","prescribed","removed","fresh_count","closure","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","strata","evaluated","baseline_units","post_units","prescribed","removed","retained_required","retained_verified","new_units","lineage_bound","closed_count","partial_count","unclosed_count","dispositions_satisfied","retained_bound","post_lineage_bound","fresh_verified","family_closed","valid_positive","valid_negative","persistence","independence","causal_sufficiency","training_causality","promotion","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution_authorized","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","remediation_identity","remediation_id","baseline_identity","baseline_id","execution_identity","execution_id","post_identity","post_id","post_manifest_identity","post_manifest_id","seal")]+[("failures",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","strata","evaluated","baseline_units","post_units","prescribed","removed","retained_required","retained_verified","new_units","lineage_bound","closed_count","partial_count","unclosed_count","dispositions_satisfied","retained_bound","post_lineage_bound","fresh_verified","family_closed","valid_positive","valid_negative","persistence","independence","causal_sufficiency","training_causality","promotion","arbitrary_generalization","robotics_competence","safety","execution_authorized")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("audit_id","remediation_id","baseline_id","execution_id","post_id","post_manifest_id")]
def clone(v):return type(v).from_buffer_copy(bytes(v))
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
BASE=None
def baseline(lib):
 global BASE
 if BASE is None:
  x=m514.invoke(lib);assert x[0]==0 and x[1].complete;BASE=(clone(x[1]),clone(x[2]),clone(x[7]),clone(x[8]))
 return tuple(clone(v) for v in BASE)
def post_cluster(lib,mode="replace",unavailable=False,details=False,cycle_tag=0,trajectory=None):
 def mutate(q,t,ts,tm,a,p):
  if mode in ("replace","partial"):
   for i in REPLACED:a.rows[i].unit=700000+i;a.rows[i].session=710000+i;a.rows[i].endpoint=720000+i;a.rows[i].receipt=730000+i
  elif mode=="add":
   a.units=19;q.expected_units=19
   for n,i in enumerate(range(16,19)):
    a.rows[i]=m510.Unit(i,3,3,a.rows[15].mask,7,1,0,0,a.rows[15].cycle_id,a.rows[15].time,800000+n,20003,810000+n,820000+n,830000+n,60003)
  q.audit_id+=cycle_tag;q.expected_manifest=ident(lib,a)
 x=m510.invoke(lib,replay=False,mutate=mutate,upstream_override=trajectory);assert x[0]==0;nc,ns,am,np=clone(x[1]),clone(x[2]),clone(x[8]),clone(x[9]);cm=m512.ClusterManifest(C.sizeof(m512.ClusterManifest),176,1,2,am.units,am.cycles,am.strata,0,51501+cycle_tag,51502+cycle_tag,51503+cycle_tag,51504+cycle_tag);cp=m512.Policy(C.sizeof(m512.Policy),176,1,1,am.strata,0,0,0,51205,51206,51207,51208)
 for s in range(am.strata):
  cp.rows[s].index=s;cp.rows[s].mask=nc.results[s].mask
  for a in range(A):cp.rows[s].minimum[a]=am.cycles;cp.rows[s].maximum[a]=1
 baseline_ids={10003,10103,10203,10303}
 for k in range(am.units):
  u=am.rows[k];base=200000+k*10;parent=base+5;generator=base+6
  if u.stratum==3 and u.unit in baseline_ids:parent=900001;generator=900002
  if u.stratum==3 and mode=="partial" and u.unit not in baseline_ids:generator=900002
  cm.rows[k]=m512.ClusterRow(k,u.cycle,u.stratum,u.mask,0 if unavailable and k==0 else 1,0,0,0,u.unit,base+1,base+2,base+3,base+4,parent,generator,base+7)
 q=m512.Req(C.sizeof(m512.Req),176,1,2,64,7,am.units,0,51505+cycle_tag,51506+cycle_tag,51507+cycle_tag,ident(lib,nc),ident(lib,ns),ident(lib,am),ident(lib,np),ident(lib,np.rows),ident(lib,cm),ident(lib,cp),ident(lib,cp.rows),C.pointer(nc),C.pointer(ns),C.pointer(am),C.pointer(np),C.pointer(cm),C.pointer(cp));cc,cs=m512.Cert(),m512.Summary();code=lib.wm_audit_cross_cycle_dependence_clusters(C.byref(q),C.byref(cc),C.byref(cs));assert code==0
 if details:return cc,cs,cm,am,nc,ns,np,clone(x[5]),clone(x[6])
 return cc,cs,cm,am
def execution_for(bm,pm,mode,cycle_tag=0):
 em=Execution(C.sizeof(Execution),179,1,1,bm.units,pm.units,0,0,51508+cycle_tag,51509+cycle_tag,51510+cycle_tag,51511+cycle_tag)
 for i in range(bm.units):
  if mode in ("replace","partial") and i in REPLACED:em.baseline[i]=Disposition(i,2,0,0,bm.rows[i].unit,700000+i,710000+i,730000+i)
  else:em.baseline[i]=Disposition(i,1,0,0,bm.rows[i].unit,bm.rows[i].unit,0,0)
 for k in range(pm.units):
  unit=pm.rows[k].unit;origin=NEW
  for i in range(bm.units):
   if em.baseline[i].post_unit==unit:origin=i;break
  em.post[k]=Lineage(k,origin,0,0,unit,900000+k,910000+k)
 return em
def invoke(lib,mode="replace",unavailable=False,capacity=7,mutate=None,cycle_tag=0,trajectory=None):
 rc,rs,bm,cp=baseline(lib);pc,ps,pm,am=post_cluster(lib,mode,unavailable,cycle_tag=cycle_tag,trajectory=trajectory);em=execution_for(bm,pm,mode,cycle_tag);q=Req(C.sizeof(Req),179,1,1,capacity,0,0,0,51512+cycle_tag,51513+cycle_tag,51514+cycle_tag,ident(lib,rc),ident(lib,rs),ident(lib,bm),ident(lib,em),ident(lib,pc),ident(lib,ps),ident(lib,pm),C.pointer(rc),C.pointer(rs),C.pointer(bm),C.pointer(em),C.pointer(pc),C.pointer(ps),C.pointer(pm));out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(q,rc,rs,bm,em,pc,ps,pm)
 code=lib.wm_audit_dependence_cluster_remediation_closure(C.byref(q),C.byref(out),C.byref(s));return code,out,s,before,q,rc,rs,bm,em,pc,ps,pm
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_audit_cross_cycle_dependence_clusters","wm_derive_dependence_cluster_remediation_manifest","wm_audit_dependence_cluster_remediation_closure"):getattr(lib,fn).restype=C.c_uint32
 good=invoke(lib);c=good[1];z=c.results[3];positive=good[0]==0 and c.complete and c.family_closed and c.valid_positive and c.prescribed==3 and c.removed==3 and c.retained_required==13 and c.retained_verified==13 and c.new_units==3 and c.lineage_bound==16 and z.required_mask==48 and z.closed_mask==48 and not z.unresolved_mask and z.fresh_count==6 and z.closure
 add=invoke(lib,mode="add");a=add[1];add_only=add[0]==0 and a.complete and not a.family_closed and a.valid_negative and not a.dispositions_satisfied and a.results[3].unresolved_mask==48 and not a.results[3].closure and a.post_units==19
 partial=invoke(lib,mode="partial");p=partial[1];part=p.complete and not p.family_closed and p.partial_count==1 and p.results[3].closed_mask==16 and p.results[3].unresolved_mask==32
 unavailable=invoke(lib,unavailable=True);capacity=invoke(lib,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 def reseal_e(f):
  def x(q,rc,rs,bm,em,pc,ps,pm):f(q,rc,rs,bm,em,pc,ps,pm);q.expected_execution=ident(lib,em)
  return x
 bad=[invoke(lib,mutate=lambda q,rc,rs,bm,em,pc,ps,pm:setattr(q,"expected_remediation",q.expected_remediation+1)),invoke(lib,mutate=reseal_e(lambda q,rc,rs,bm,em,pc,ps,pm:setattr(em.baseline[7],"baseline_unit",em.baseline[7].baseline_unit+1))),invoke(lib,mutate=reseal_e(lambda q,rc,rs,bm,em,pc,ps,pm:setattr(em.baseline[7],"receipt",0))),invoke(lib,mutate=reseal_e(lambda q,rc,rs,bm,em,pc,ps,pm:setattr(em.post[8],"origin",em.post[7].origin))),invoke(lib,mutate=lambda q,rc,rs,bm,em,pc,ps,pm:setattr(pc,"cluster_policy_identity",pc.cluster_policy_identity+1)),invoke(lib,mutate=lambda q,rc,rs,bm,em,pc,ps,pm:setattr(q,"reserved0",1))]
 buf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(buf);alias=lib.wm_audit_dependence_cluster_remediation_closure(C.byref(good[4]),C.cast(buf,C.POINTER(Cert)),C.cast(buf,C.POINTER(Summary)));refusal=all(rejected(v) for v in bad) and alias==7 and bytes(buf)==before
 deterministic=bytes(c)==bytes(invoke(lib)[1]);authority=not any(getattr(c,n) for n in ("persistence","independence","causal_sufficiency","training_causality","promotion","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution_authorized","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round515/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round515"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"genuine_replacement_closes_both_required_axes":positive,"add_only_collection_retains_multiplicity_and_fails_closure":add_only,"partial_parent_repair_preserves_generator_failure":part,"execution_manifest_binds_retained_replaced_and_new_unit_lineage":c.post_lineage_bound and c.retained_bound and c.dispositions_satisfied,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"relabel_receipt_origin_policy_identity_reserved_alias_reject":refusal,"byte_deterministic":deterministic,"persistence_independence_training_promotion_generalization_safety_execution_denied":authority,"package_metadata_abi179":metadata.get("package_version")=="1.79.0" and metadata.get("dependence_cluster_remediation_closure_audit_abi_version")==179,"native_suite_182_of_182":tests.returncode==0 and passed==182}
 report={"round":515,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"positive_closure":{"replaced_baseline_indices":[7,11,15],"new_unit_count":3,"closed_axis_mask":z.closed_mask,"fresh_unit_axis_pairs":z.fresh_count},"add_only_control":{"post_units":a.post_units,"unresolved_axis_mask":a.results[3].unresolved_mask},"partial_control":{"closed_axis_mask":p.results[3].closed_mask,"unresolved_axis_mask":p.results[3].unresolved_mask},"native_tests":f"{passed}/182","claim_boundary":"declared finite remediation lineage and cluster-policy closure only; no persistence, independence, causal learning, promotion, generalization, safety, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-515-dependence-cluster-remediation-closure-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

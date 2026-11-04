"""Focused ABI172 remediation closure, partial improvement, and regression verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round508/Release/worldmodel_action_filter.dll";S=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m507=load("r507_for_508","507_authenticated_novelty_evidence_remediation_manifest_harness.py");m506=m507.m506
class Req(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_baseline","expected_baseline_summary","expected_followup","expected_followup_summary","expected_baseline_promotion","expected_baseline_promotion_summary","expected_followup_promotion","expected_followup_promotion_summary")]+[("baseline",C.POINTER(m507.Cert)),("baseline_summary",C.POINTER(m507.Summary)),("followup",C.POINTER(m507.Cert)),("followup_summary",C.POINTER(m507.Summary)),("baseline_promotion",C.POINTER(m506.Cert)),("baseline_promotion_summary",C.POINTER(m506.Summary)),("followup_promotion",C.POINTER(m506.Cert)),("followup_promotion_summary",C.POINTER(m506.Summary))]
class Dim(C.Structure):_fields_=[(n,C.c_uint32) for n in ("baseline","followup","closed","regressed")]
class Row(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","baseline_blockers","followup_blockers")]+[("successes",Dim),("domains",Dim),("sessions",Dim),("receipts",Dim)]+[(n,C.c_uint32) for n in ("baseline_policy","followup_policy","policy_resolved","policy_regressed","fully_closed","partially_closed","regressed","unchanged","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","count","evaluated","fully_closed_count","partial_count","regressed_count","unchanged_count","policy_unchanged","plan_unchanged","novelty_unchanged","arithmetic_complete","family_closed","valid_positive","valid_negative","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","baseline_identity","baseline_id","followup_identity","followup_id","baseline_promotion_identity","baseline_promotion_id","followup_promotion_identity","followup_promotion_id","policy_identity","plan_identity","seal")]+[("nonclosed_indices",C.c_uint32*S),("rows",Row*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","count","evaluated","fully_closed_count","partial_count","regressed_count","unchanged_count","policy_unchanged","plan_unchanged","novelty_unchanged","arithmetic_complete","family_closed","valid_positive","valid_negative","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","baseline_id","followup_id","baseline_promotion_id","followup_promotion_id","policy_identity","plan_identity")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def clone(v):return type(v).from_buffer_copy(bytes(v))
def baseline(lib,unavailable=False):
 chain=m507.chain(lib,unavailable);rem=m507.invoke(lib,chain);assert rem[0]==0;return (rem[1],rem[2]),chain[3]
def followup(lib,base,regression=False):
 (br,brs),(bp,bps)=base;fr,frs,fp,fps=map(clone,(br,brs,bp,bps))
 if regression:
  fr.rows[0].blockers=4;fr.rows[0].promotable=0;fr.rows[0].authentication_deficit=1;fr.rows[0].any_deficit=1;fr.rows[0].authenticated_count=3
  fp.results[0].blockers=4;fp.results[0].authenticated=0;fp.results[0].promotable=0;fp.results[0].authenticated_count=3
  fr.zero_count=1;fr.deficit_count=3;fr.deficit_indices[0]=0;fr.deficit_indices[1]=2;fr.deficit_indices[2]=3
  fp.promoted_count=1;fp.blocked_count=3;fp.failure_indices[0]=0;fp.failure_indices[1]=2;fp.failure_indices[2]=3
 else:
  for name in ("success_deficit","domain_deficit","session_deficit","authentication_deficit","policy_unresolved","any_deficit"):setattr(fr.rows[2],name,0)
  fr.rows[2].blockers=0;fr.rows[2].promotable=1;fr.rows[2].successes=4;fr.rows[2].domains=4;fr.rows[2].sessions=4;fr.rows[2].authenticated_count=4
  fp.results[2].blockers=0;fp.results[2].stat_attained=1;fp.results[2].diversity_attained=1;fp.results[2].authenticated=1;fp.results[2].promotable=1;fp.results[2].authenticated_count=4
  fr.rows[3].success_deficit=1;fr.rows[3].domain_deficit=1;fr.rows[3].session_deficit=1;fr.rows[3].authentication_deficit=0;fr.rows[3].blockers=3;fr.rows[3].authenticated_count=4
  fp.results[3].blockers=3;fp.results[3].authenticated=1;fp.results[3].authenticated_count=4
  fr.zero_count=3;fr.deficit_count=1;C.memset(fr.deficit_indices,0,C.sizeof(fr.deficit_indices));fr.deficit_indices[0]=3
  fp.promoted_count=3;fp.blocked_count=1;C.memset(fp.failure_indices,0,C.sizeof(fp.failure_indices));fp.failure_indices[0]=3
 fp.family_promotable=0;fp.valid_positive=0;fp.valid_negative=1;fps.promoted_count=fp.promoted_count;fps.blocked_count=fp.blocked_count;fps.family_promotable=0;fps.valid_positive=0;fps.valid_negative=1
 fp.evaluation_id=50851;fps.evaluation_id=50851
 fr.promotion_identity=ident(lib,fp);fr.promotion_id=fp.evaluation_id;fr.evaluation_id=50861;fr.manifest_identity=ident(lib,fr.rows)
 frs.zero_count=fr.zero_count;frs.deficit_count=fr.deficit_count;frs.promotion_id=fr.promotion_id;frs.evaluation_id=fr.evaluation_id;frs.manifest_identity=fr.manifest_identity
 return (fr,frs),(fp,fps)
def invoke(lib,base,follow,capacity=7,mutate=None):
 br,brs=map(clone,base[0]);bp,bps=map(clone,base[1]);fr,frs=map(clone,follow[0]);fp,fps=map(clone,follow[1])
 req=Req(C.sizeof(Req),172,1,1,capacity,0,0,0,50801,50802,50803,ident(lib,br),ident(lib,brs),ident(lib,fr),ident(lib,frs),ident(lib,bp),ident(lib,bps),ident(lib,fp),ident(lib,fps),C.pointer(br),C.pointer(brs),C.pointer(fr),C.pointer(frs),C.pointer(bp),C.pointer(bps),C.pointer(fp),C.pointer(fps))
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(req,br,brs,fr,frs,bp,bps,fp,fps)
 code=lib.wm_audit_authenticated_evidence_remediation_closure(C.byref(req),C.byref(out),C.byref(s));return code,out,s,before,req,br,brs,fr,frs,bp,bps,fp,fps
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_evidence_remediation_closure"):getattr(lib,fn).restype=C.c_uint32
 base=baseline(lib);fu=followup(lib,base);good=invoke(lib,base,fu);c=good[1]
 exact=bool(good[0]==0 and c.complete and c.policy_unchanged and c.plan_unchanged and c.novelty_unchanged and c.arithmetic_complete and not c.family_closed and c.valid_negative and c.fully_closed_count==3 and c.partial_count==1 and c.regressed_count==0 and c.unchanged_count==2 and c.rows[2].fully_closed and c.rows[2].successes.closed==1 and c.rows[2].domains.closed==1 and c.rows[2].sessions.closed==1 and c.rows[2].receipts.closed==1 and c.rows[3].partially_closed and not c.rows[3].fully_closed and (c.rows[3].successes.followup,c.rows[3].domains.followup,c.rows[3].sessions.followup,c.rows[3].receipts.followup)==(1,1,1,0) and c.nonclosed_indices[0]==3)
 reg=invoke(lib,base,followup(lib,base,True));regression=reg[0]==0 and reg[1].regressed_count==1 and reg[1].rows[0].regressed and reg[1].rows[0].receipts.regressed==1
 unbase=baseline(lib,True);unavailable=invoke(lib,base,unbase);capacity=invoke(lib,base,fu,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(fp,"policy_identity",fp.policy_identity+1)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(f,"plan_identity",f.plan_identity+1)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(f.rows[2],"mask",7)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(f.rows[3],"success_deficit",0)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(f,"count",3)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(fp.results[3],"blockers",0)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(b,"promotion_identity",b.promotion_identity+1)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(q,"expected_followup",q.expected_followup+1)),
  invoke(lib,base,fu,mutate=lambda q,b,bs,f,fs,bp,bps,fp,fps:setattr(q,"reserved0",1))]
 refusal=all(rejected(x) for x in bad);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias_code=lib.wm_audit_authenticated_evidence_remediation_closure(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
 deterministic=bytes(c)==bytes(invoke(lib,base,fu)[1]);authority=not any(getattr(c,n) for n in ("training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round508/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round508"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"exact_closed_remaining_and_partial_vectors_under_unchanged_policies":exact,"new_deficit_in_zero_baseline_stratum_exposed_as_regression":regression,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"policy_plan_mask_fabrication_omission_cross_run_identity_reserved_alias_reject":refusal and alias_code==7 and bytes(shared)==before,"byte_deterministic":deterministic,"training_causality_persistence_generalization_safety_and_execution_denied":authority,"package_metadata_abi172":metadata.get("package_version")=="1.72.0" and metadata.get("authenticated_evidence_remediation_closure_audit_abi_version")==172,"native_suite_175_of_175":tests.returncode==0 and passed==175}
 report={"round":508,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"followup_deficits":{"task":[0,0,0,0],"regime":[0,0,0,0],"embodiment":[0,0,0,0],"composed":[1,1,1,0]},"fully_closed_strata":3,"partially_closed_strata":[7],"family_closed":False,"regression_fixture":{"mask":1,"authentication_regression":1},"abstention_diagnostics":[[unavailable[0],unavailable[1].reason],[capacity[0],capacity[1].reason]],"refusal_codes":[x[0] for x in bad]+[alias_code],"native_tests":f"{passed}/175","claim_boundary":"arithmetic closure under unchanged sealed policies only; training causality, persistence, generalization, safety, and execution remain unproven","execution_authorized":False,"project_complete":False}
 (R/"data/round-508-authenticated-evidence-remediation-closure-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

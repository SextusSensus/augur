from __future__ import annotations
import copy,hashlib,json,math,random,subprocess,sys,tempfile
from decimal import Decimal,getcontext
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.validated_interval_dependency_kernel import AffineForm,Interval,ValidatedIntervalKernelError,compile_validated_interval_dependency_kernel
G1=ROOT/"data/round-653-continuous-hybrid-reachability-contract-evidence.json";POLICY=ROOT/"specs/round653_gate2_validated_interval_dependency_kernel_policy.json"
def compile_kernel(policy=POLICY,gate1=G1):return compile_validated_interval_dependency_kernel(gate1,policy)
def main()->int:
 r=compile_kernel();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate1_identity_and_truth_boundary_bound",r["gate_1_evidence_identity"]=="fe992f84423ab503419096ebe56cf3b4c0fef0bd55959309e2be34eb8a970c47" and not r["continuous_containment_claimed"])
 a=Interval(-2.,3.);b=Interval(4.,5.)
 ck("outward_interval_add_subtract",a.add(b).contains(8.) and a.add(b).contains(2.) and a.sub(b).contains(-7.) and a.sub(b).contains(-1.))
 ck("outward_interval_multiply_square",a.mul(b).contains(-10.) and a.mul(b).contains(15.) and a.square().contains(0.) and a.square().contains(9.))
 ck("validated_reciprocal_division",b.reciprocal().contains(.2) and b.reciprocal().contains(.25) and b.div(Interval(2.,4.)).contains(1.) and b.div(Interval(2.,4.)).contains(2.5))
 ck("validated_sqrt_hull_intersection",b.sqrt().contains(2.) and b.sqrt().contains(math.sqrt(5.)) and a.hull(b).as_list()==[-2.,5.] and a.intersect(Interval(1.,7.)).as_list()==[1.,3.])
 x=AffineForm.symbol("x",-2.,3.);y=AffineForm.symbol("y",4.,5.);cancel=x.sub(x)
 ck("named_symbol_cancellation_preserved",cancel.interval().contains(0.) and cancel.interval().upper-cancel.interval().lower<1e-300 and not cancel.coefficients)
 forms={"multiply":x.mul(y),"square":x.square(),"divide":y.div(AffineForm.symbol("positive",2.,4.)),"sqrt":y.sqrt()};rng=random.Random(653);ok=True
 for _ in range(2000):
  ex=rng.uniform(-1.,1.);ey=rng.uniform(-1.,1.);ep=rng.uniform(-1.,1.);xv=.5+2.5*ex;yv=4.5+.5*ey;pv=3.+ep
  vals={"multiply":xv*yv,"square":xv*xv,"divide":yv/pv,"sqrt":math.sqrt(yv)}
  if any(not forms[k].interval().contains(v) for k,v in vals.items()):ok=False;break
 ck("deterministic_continuum_samples_enclosed",ok)
 getcontext().prec=80;da=Decimal("0.1");db=Decimal("0.2");decimal_sum=float(da+db);tiny=Interval(.1,.1).add(Interval(.2,.2));ck("high_precision_decimal_oracle_enclosed",tiny.contains(decimal_sum) and tiny.lower<=float(Decimal("0.3"))<=tiny.upper)
 ck("every_computed_bound_is_outward_expanded",tiny.lower<.1+.2<tiny.upper and a.mul(b).lower<-10. and a.mul(b).upper>15.)
 ck("nonlinear_remainder_is_explicit",all(f.remainder.lower<=f.remainder.upper and (f.remainder.lower!=0 or f.remainder.upper!=0) for f in forms.values()))
 left,right=x.split_symbol("x");parent=x.interval();union=left.interval().hull(right.interval());ck("symbol_split_union_covers_parent",union.lower<=parent.lower and union.upper>=parent.upper and dict(left.coefficients)["x"]==dict(right.coefficients)["x"])
 ck("symbol_names_are_canonical_and_preserved",all(tuple(sorted(f.coefficients))==f.coefficients for f in forms.values()) and {n for n,_ in forms["multiply"].coefficients}=={"x","y"})
 refused=[]
 for fn in (lambda:Interval(-1.,1.).reciprocal(),lambda:Interval(-1.,2.).sqrt(),lambda:Interval(float("nan"),1.),lambda:AffineForm.symbol("",0.,1.),lambda:x.split_symbol("missing")):
  try:fn();refused.append(False)
  except ValidatedIntervalKernelError:refused.append(True)
 ck("invalid_domains_and_nonfinite_values_refused",all(refused))
 ck("kernel_diagnostics_and_operations_complete",r["operation_count"]==10 and r["outward_rounding_executed"] and r["named_dependency_tracking_executed"] and len(r["diagnostics"]["preserved_symbols"])>=3)
 ck("deterministic_kernel_receipt",compile_kernel()["validated_interval_dependency_kernel_receipt_id"]==r["validated_interval_dependency_kernel_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm653-g2-") as t:
  td=Path(t);out=td/"nested/kernel.json";run=subprocess.run([sys.executable,str(ROOT/"build_validated_interval_dependency_kernel.py"),"--gate1",str(G1),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);base=json.loads(POLICY.read_text());attacks=[];muts=(lambda z:z.__setitem__("rounding","nearest"),lambda z:z.__setitem__("representation","plain_intervals"),lambda z:z["required_operations"].remove("split_symbol"),lambda z:z["domain_policy"].__setitem__("division_by_zero_interval","allow"),lambda z:z["dependency_policy"].__setitem__("same_symbol_cancellation_preserved",False),lambda z:z["modalities"].__setitem__("image_input",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:compile_kernel(p);attacks.append(False)
   except (ValidatedIntervalKernelError,ValueError,OSError):attacks.append(True)
  bad=json.loads(G1.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-g1.json";bp.write_bytes(canonical(bad))
  try:compile_kernel(POLICY,bp);attacks.append(False)
  except (ValidatedIntervalKernelError,ValueError,OSError):attacks.append(True)
  cli=json.loads(out.read_text()) if out.is_file() else {};ck("cli_and_rounding_representation_operation_domain_dependency_modality_authority_lineage_controls",run.returncode==0 and cli.get("validated_interval_dependency_kernel_receipt_id")==r["validated_interval_dependency_kernel_receipt_id"] and all(attacks) and not any(r[k] for k in ("continuous_reachability_executed","continuous_containment_claimed","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round653.validated-interval-dependency-kernel-evidence.v1","round":653,"gate":2,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate_1_evidence_identity":r["gate_1_evidence_identity"],"validated_interval_dependency_kernel_receipt_id":r["validated_interval_dependency_kernel_receipt_id"],"operation_count":r["operation_count"],"deterministic_sample_count":2000,"outward_rounding_executed":True,"named_dependency_tracking_executed":True,"continuous_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-653-validated-interval-dependency-kernel-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

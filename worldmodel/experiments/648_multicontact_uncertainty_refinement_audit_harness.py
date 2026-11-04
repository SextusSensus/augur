from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multicontact_uncertainty_refinement_audit import MulticontactUncertaintyRefinementAuditError,compile_multicontact_uncertainty_refinement_audit
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 data=ROOT/"data";base=ROOT/"examples/round648_coupled_multicontact";g={f"gate{i}":data/name for i,name in enumerate(["", "round-648-coupled-multicontact-scenario-contract-evidence.json","round-648-multicontact-event-order-certificate-evidence.json","round-648-stacked-multicontact-jacobian-evidence.json","round-648-coupled-multicontact-delassus-evidence.json","round-648-monolithic-two-contact-coulomb-evidence.json","round-648-event-driven-implicit-multicontact-transition-evidence.json","round-648-multicontact-lifecycle-no-zeno-audit-evidence.json"]) if i};inputs={"predecessor":data/"round-647-packaging-regression-seal-evidence.json","mesh":ROOT/"examples/round647_nonlocal_self_contact/nonlocal-tetrahedral-chain.json","scenario":base/"two-contact-scenario.json","event_query":base/"event-order-certificate-query.json","jacobian_query":base/"stacked-contact-jacobian-query.json","delassus_query":base/"coupled-delassus-query.json","solve_query":base/"monolithic-two-contact-coulomb-query.json","transition_query":base/"event-driven-implicit-transition-query.json","lifecycle_query":base/"contact-lifecycle-audit-query.json"};query=base/"uncertainty-refinement-query.json"
 def compile_paths(q=query,gates=g):return compile_multicontact_uncertainty_refinement_audit(gates,inputs,q)
 r=compile_paths();errors=[x["absolute_self_gap_drift_m"] for x in r["refinement_runs"]]
 check("gate7_lineage_and_lifecycle_replay_bound",r["gate7_evidence_identity"]=="8e2e5d2b254724df7b10fbc88edf099e208b0c555c08f660bc4d0d8cbc5873c5");check("uncertainty_contract_verified",r["schema"]=="worldmodel.multicontact-uncertainty-refinement-audit.v1" and r["status"]=="friction_active_set_timing_refinement_convergence_verified");check("all_friction_corners_evaluated",r["friction_corner_count"]==4);check("active_set_stable_across_corners",r["stable_active_set"]==["sticking","sliding"] and all(x["selected_regimes"]==r["stable_active_set"] for x in r["friction_corner_results"]));check("positive_normal_impulses_across_corners",min(min(x["normal_impulses_n_s"]) for x in r["friction_corner_results"])>1000);check("friction_dissipative_across_corners",max(x["friction_work_j"] for x in r["friction_corner_results"])<0);check("timing_interval_ordered",r["event_time_interval_s"][0]<.0090272059936781<r["event_time_interval_s"][1]);check("timing_interval_width_verified",abs(r["event_interval_width_s"]-4e-5)<3e-18);check("four_refinement_levels",[x["substep_count"] for x in r["refinement_runs"]]==[32,64,128,256]);check("gap_error_strictly_decreases",all(errors[i+1]<errors[i] for i in range(3)));check("first_order_or_better_convergence",min(r["observed_gap_convergence_rates"])>1.0);check("finest_gap_bound_verified",abs(r["finest_self_gap_drift_m"])<1.4e-5);check("fixture_uncertainty_scope_honest",r["repository_fixture_only"] and r["simulation_step_computed"] and not r["physical_dynamics_executed"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"]);check("deterministic_receipt",compile_paths()["multicontact_uncertainty_receipt_id"]==r["multicontact_uncertainty_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm648-g8-") as temporary:
  root=Path(temporary);out=root/"deep/out.json";cmd=[sys.executable,str(ROOT/"build_multicontact_uncertainty_refinement_audit.py")]
  for n,p in g.items():cmd.extend(["--"+n,str(p)])
  for n,p in inputs.items():cmd.extend(["--"+n.replace("_","-"),str(p)])
  cmd.extend(["--query",str(query),"--output",str(out)]);run=subprocess.run(cmd,cwd=root,capture_output=True,text=True);base_query=json.loads(query.read_text(encoding="utf-8"));attacks=[]
  for key,value in (("event_time_offset_interval_s",[0,0]),("implicit_substep_counts",[128]),("active_set_angular_grid_count",16),("minimum_observed_gap_convergence_rate",0.),("maximum_finest_self_gap_drift_m",1.)):
   a=copy.deepcopy(base_query);a[key]=value;attacks.append(a)
  a=copy.deepcopy(base_query);a["friction_intervals"]["self:n0--n4-n5-n6"]=[0,1];attacks.append(a);a=copy.deepcopy(base_query);a["authority"]["physical_execution_authorized"]=True;attacks.append(a)
  def rejected(value):
   p=root/(hashlib.sha256(canonical(value)).hexdigest()+".json");p.write_bytes(canonical(value))
   try:compile_paths(q=p)
   except (MulticontactUncertaintyRefinementAuditError,OSError,ValueError):return True
   return False
  badg=dict(g);bad=json.loads(g["gate7"].read_text());bad["evidence_identity"]="0"*64;bp=root/"gate7.json";bp.write_bytes(canonical(bad));badg["gate7"]=bp
  try:compile_paths(gates=badg);lineage=False
  except (MulticontactUncertaintyRefinementAuditError,OSError,ValueError):lineage=True
  check("cli_relocation_verified",run.returncode==0 and json.loads(out.read_text())["multicontact_uncertainty_receipt_id"]==r["multicontact_uncertainty_receipt_id"]);check("interval_schedule_threshold_authority_lineage_attacks",all(rejected(x) for x in attacks) and lineage)
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round648.multicontact-uncertainty-refinement-audit-evidence.v1","round":648,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"multicontact_uncertainty_receipt_id":r["multicontact_uncertainty_receipt_id"],"gate7_evidence_identity":r["gate7_evidence_identity"],"friction_corner_count":r["friction_corner_count"],"stable_active_set":r["stable_active_set"],"event_time_interval_s":r["event_time_interval_s"],"minimum_observed_gap_convergence_rate":r["minimum_observed_gap_convergence_rate"],"finest_self_gap_drift_m":r["finest_self_gap_drift_m"],"repository_fixture_only":True,"simulation_step_computed":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(data/"round-648-multicontact-uncertainty-refinement-audit-evidence.json").write_bytes(canonical(e))
 if passed!=16:raise AssertionError(json.dumps(e,indent=2))
 return 0
if __name__=="__main__":raise SystemExit(main())

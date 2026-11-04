from __future__ import annotations
import copy,hashlib,json,math,random,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.dynamic_continuous_reachability_provider import DynamicContinuousReachabilityProviderError,compile_dynamic_continuous_reachability
from src.nonlocal_tetrahedral_chain_contract import canonical
G8=ROOT/"data/round-653-multidepth-continuous-reachable-set-evidence.json";REQUEST=ROOT/"specs/round653_gate9_dynamic_reachability_request.json";SOURCE=ROOT/"src/dynamic_continuous_reachability_provider.py"
def run(request=REQUEST,gate8=G8):return compile_dynamic_continuous_reachability(gate8,request)
def write(td,name,value):
 p=td/name
 try:p.write_bytes(canonical(value))
 except ValueError:p.write_text(json.dumps(value,sort_keys=True,allow_nan=True))
 return p
def contains(i,x):return i[0]<=x<=i[1]
def main()->int:
 base=json.loads(REQUEST.read_text());r=run();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate8_identity_and_bounded_truth_boundary",r["gate_8_evidence_identity"]=="6e7bb6d047319cd144ab9cec2d767bc3c4c9033d2a435670c56740994127ca74" and r["status"]=="certified" and r["bounded_fixture_continuous_hybrid_reachability_executed"] and not r["continuous_containment_claimed"])
 ck("default_request_recomputes_expected_partition_and_paths",r["created_cell_count"]==353 and r["leaf_count"]==177 and r["reachable_path_count"]==242 and r["horizon_steps"]==3 and r["terminal_constraints_certified"])
 ck("every_default_path_has_complete_finite_states",all(len(x["states"])==3 and all(all(math.isfinite(v) for key in ("gap_interval_m","velocity_interval_m_s","slip_interval_m","energy_interval_j") for v in s[key]) for s in x["states"]) for x in r["reachable_paths"]))
 ck("provider_is_nonvisual_confined_and_zero_code",r["zero_code_request_executed"] and r["dynamic_partition_executed"] and r["dynamic_reachability_executed"] and not any(r[k] for k in ("visual_processing_performed","network_access_performed","callback_or_user_code_executed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 before=hashlib.sha256(SOURCE.read_bytes()).hexdigest()
 with tempfile.TemporaryDirectory(prefix="wm653-g9-cases-") as t:
  td=Path(t);narrow=copy.deepcopy(base);narrow["request_id"]="narrow-slide-two-step";narrow["uncertainty_axes"]["actuator_gain"]=[.99,1.01];narrow["uncertainty_axes"]["rigid_normal_velocity_offset_m_s"]=[-1e-4,1e-4];narrow["horizon_steps"]=2;narrow["kinetic_friction_deceleration_m_s2"]=1.5;nr=run(write(td,"narrow.json",narrow));ck("changed_narrow_request_recomputes_without_source_edits",nr["status"]=="certified" and nr["horizon_steps"]==2 and nr["reachable_path_count"]==1 and nr["request_identity"]!=r["request_identity"])
  stick=copy.deepcopy(base);stick["request_id"]="stick-only-one-step";stick["uncertainty_axes"]["actuator_gain"]=[.98,.981];stick["horizon_steps"]=1;sr=run(write(td,"stick.json",stick));ck("changed_stick_only_request_recomputes_one_path",sr["status"]=="certified" and sr["reachable_path_count"]==1 and sr["reachable_paths"][0]["mode"]=="stick" and sr["reachable_paths"][0]["states"][-1]["velocity_interval_m_s"]==[0.,0.])
  outside=copy.deepcopy(base);outside["request_id"]="outside";outside["uncertainty_axes"]["actuator_gain"]=[.97,1.02];outr=run(write(td,"outside.json",outside));ck("outside_certified_domain_abstains",outr["status"]=="abstain" and outr["abstention_reason"]=="request_outside_certified_uncertainty_domain")
  budget=copy.deepcopy(base);budget["request_id"]="budget";budget["maximum_cell_count"]=1;br=run(write(td,"budget.json",budget));ck("subdivision_budget_exhaustion_abstains",br["status"]=="abstain" and br["abstention_reason"]=="subdivision_budget_exhausted")
  tight=copy.deepcopy(base);tight["request_id"]="tight";tight["terminal_constraints"]["absolute_slip_distance_max_m"]=.001;tr=run(write(td,"tight.json",tight));ck("failed_dynamic_terminal_constraint_abstains",tr["status"]=="abstain" and tr["abstention_reason"]=="terminal_constraint_not_certified")
  weak=copy.deepcopy(base);weak["request_id"]="weak";weak["terminal_constraints"]["absolute_slip_distance_max_m"]=.2;wr=run(write(td,"weak.json",weak));ck("weakened_certified_constraint_abstains",wr["status"]=="abstain" and wr["abstention_reason"]=="request_weakens_certified_terminal_constraints")
  extras=[]
  for field in ("user_code","callback","network_url"):
   z=copy.deepcopy(base);z[field]="forbidden";p=write(td,f"{field}.json",z)
   try:run(p);extras.append(False)
   except DynamicContinuousReachabilityProviderError:extras.append(True)
  ck("code_callback_and_network_fields_are_rejected",all(extras))
  ck("dynamic_requests_leave_provider_source_immutable",before==hashlib.sha256(SOURCE.read_bytes()).hexdigest())
 rng=random.Random(65309);oracle=True;paths=r["reachable_paths"]
 for _ in range(4096):
  gain=rng.uniform(.98,1.02);dv=rng.uniform(-2e-4,2e-4);mode="stick" if gain<=.9824227496641291*(1+dv) else "slide_contact_0";candidates=[x for x in paths if x["source_bounds"]["actuator_gain"][0]<=gain<=x["source_bounds"]["actuator_gain"][1] and x["source_bounds"]["rigid_normal_velocity_offset_m_s"][0]<=dv<=x["source_bounds"]["rigid_normal_velocity_offset_m_s"][1] and x["mode"]==mode];oracle &= bool(candidates)
  if candidates:
   s=candidates[0]["states"][-1];v=0 if mode=="stick" else .44*gain-.06;oracle &= contains(s["velocity_interval_m_s"],v)
 ck("4096_changed_pointwise_mode_oracles_are_covered",oracle)
 ck("deterministic_dynamic_provider_receipt",run()["dynamic_continuous_reachability_receipt_id"]==r["dynamic_continuous_reachability_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm653-g9-") as t:
  td=Path(t);out=td/"nested/out.json";cli=subprocess.run([sys.executable,str(ROOT/"run_dynamic_continuous_reachability_provider.py"),"--gate8",str(G8),"--request",str(REQUEST),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cv=json.loads(out.read_text()) if out.is_file() else {};ck("zero_code_cli_matches_direct_provider",cli.returncode==0 and cv.get("dynamic_continuous_reachability_receipt_id")==r["dynamic_continuous_reachability_receipt_id"])
  attacks=[];muts=(lambda z:z.__setitem__("gate_8_evidence_identity","0"*64),lambda z:z.__setitem__("step_duration_s",float("nan")),lambda z:z["modalities"].__setitem__("image_input",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True),lambda z:z.__setitem__("request_id",""))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=write(td,f"attack-{i}.json",z)
   try:run(p);attacks.append(False)
   except (DynamicContinuousReachabilityProviderError,ValueError,OSError):attacks.append(True)
  bad=json.loads(G8.read_text());bad["evidence_identity"]="0"*64;bp=write(td,"bad-g8.json",bad)
  try:run(REQUEST,bp);attacks.append(False)
  except (DynamicContinuousReachabilityProviderError,ValueError,OSError):attacks.append(True)
  ck("lineage_nonfinite_modality_authority_identity_controls",all(attacks))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round653.dynamic-continuous-reachability-provider-evidence.v1","round":653,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate_8_evidence_identity":r["gate_8_evidence_identity"],"dynamic_continuous_reachability_receipt_id":r["dynamic_continuous_reachability_receipt_id"],"default_created_cell_count":r["created_cell_count"],"default_leaf_count":r["leaf_count"],"default_reachable_path_count":r["reachable_path_count"],"changed_certified_request_count":2,"abstention_case_count":3,"deterministic_continuum_sample_count":4096,"zero_code_request_executed":True,"dynamic_partition_executed":True,"dynamic_reachability_executed":True,"mandatory_abstention_executed":True,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"network_access_performed":False,"callback_or_user_code_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-653-dynamic-continuous-reachability-provider-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

from __future__ import annotations
import copy,hashlib,json,math,random,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import src.multidepth_continuous_reachable_set as module
from src.multidepth_continuous_reachable_set import MultidepthContinuousReachableSetError,compile_multidepth_continuous_reachable_set
from src.nonlocal_tetrahedral_chain_contract import canonical
G7=ROOT/"data/round-653-adaptive-hybrid-cell-subdivision-evidence.json";PART=ROOT/"data/round-653-adaptive-hybrid-cell-subdivision-certificate.json";POLICY=ROOT/"specs/round653_gate8_multidepth_reachable_set_policy.json"
def compile_set(policy=POLICY,gate7=G7,partition=PART):return compile_multidepth_continuous_reachable_set(gate7,partition,policy)
def contains(i,x):return i[0]<=x<=i[1]
def point_in(p,b):return all(b[n][0]<=p[n]<=b[n][1] for n in b)
def main()->int:
 r=compile_set();q=json.loads(POLICY.read_text());part=json.loads(PART.read_text());paths=r["reachable_paths"];checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate7_identity_partition_and_truth_boundary",r["gate_7_evidence_identity"]=="0b4a4c9ab55d7038b13b13abe23d5a364e1f88c626df37e36ad7f87018315eb1" and r["gate_7_partition_receipt_id"]==part["adaptive_hybrid_cell_subdivision_receipt_id"] and r["bounded_fixture_continuous_hybrid_reachability_executed"] and not r["continuous_hybrid_reachability_executed"] and not r["continuous_containment_claimed"])
 ck("source_leaf_and_path_accounting_exact",r["source_leaf_count"]==177 and r["expected_reachable_path_count"]==242 and r["reachable_path_count"]==242 and r["reachable_path_count"]==sum(len(x["admissible_modes"]) for x in part["terminal_cells"]))
 ck("every_leaf_mode_pair_has_exactly_one_path",r["every_source_cell_mode_has_path"] and len({x["path_id"] for x in paths})==len(paths) and {(x["source_cell_id"],x["mode"]) for x in paths}=={(c["cell_id"],m) for c in part["terminal_cells"] for m in c["admissible_modes"]})
 leaf_by_id={x["cell_id"]:x for x in part["terminal_cells"]}
 ck("every_path_preserves_its_complete_source_cell",all(x["source_bounds"]==leaf_by_id[x["source_cell_id"]]["bounds"] and x["source_depth"]==leaf_by_id[x["source_cell_id"]]["depth"] for x in paths))
 ck("every_path_has_all_three_depths",r["horizon_steps"]==3 and r["every_path_has_complete_depth"] and all([s["depth"] for s in x["states"]]==[1,2,3] for x in paths) and sum(len(x["states"]) for x in paths)==726)
 ordered=True
 for x in paths:
  for s in x["states"]:
   for key in ("contact_gap_interval_m","tangential_velocity_interval_m_s","slip_distance_interval_m","kinetic_energy_interval_j","cumulative_dissipated_energy_interval_j"):
    ordered &= len(s[key])==2 and all(math.isfinite(v) for v in s[key]) and s[key][0]<=s[key][1]
 ck("all_state_intervals_are_finite_and_ordered",ordered)
 stick=[x for x in paths if x["mode"]=="stick"];slide=[x for x in paths if x["mode"]=="slide_contact_0"]
 ck("stick_paths_project_and_persist_on_contact",len(stick)==138 and all(all(s["contact_gap_interval_m"]==[0.,0.] and s["tangential_velocity_interval_m_s"]==[0.,0.] and s["kinetic_energy_interval_j"][0]==0 for s in x["states"]) for x in stick))
 slide_formula=True
 for x in slide:
  g=x["source_bounds"]["actuator_gain"]
  for d,s in enumerate(x["states"],1):
   for endpoint in (0,1):
    v=.44*g[endpoint]-.02*d;slip=.01*d*(.44*g[endpoint])-.0001*d*d
    slide_formula &= contains(s["tangential_velocity_interval_m_s"],v) and contains(s["slip_distance_interval_m"],slip)
 ck("slide_paths_enclose_exact_constant_deceleration_flow",slide_formula and len(slide)==104)
 ck("all_terminal_constraints_are_certified",r["terminal_constraints_certified"] and not r["abstention_required"] and all(x["terminal_constraints_satisfied"] for x in paths))
 energy_ok=True
 for x in paths:
  previous=float("inf")
  for s in x["states"]:energy_ok &= s["kinetic_energy_interval_j"][0]>=0 and s["kinetic_energy_interval_j"][1]<=previous+1e-15 and s["cumulative_dissipated_energy_interval_j"][0]>=-1e-14;previous=s["kinetic_energy_interval_j"][1]
 ck("kinetic_energy_is_nonnegative_and_nonincreasing",energy_ok)
 rng=random.Random(65308);oracle=True
 for _ in range(8192):
  p={n:rng.uniform(*v) for n,v in part["root_bounds"].items()};cells=[c for c in part["terminal_cells"] if point_in(p,c["bounds"])];mode="stick" if p["actuator_gain"]<=.9824227496641291*(1+p["rigid_normal_velocity_offset_m_s"]) else "slide_contact_0";candidate=[x for x in paths if x["source_cell_id"] in {c["cell_id"] for c in cells} and x["mode"]==mode];oracle &= bool(candidate)
  if candidate:
   terminal=candidate[0]["states"][-1];v=0 if mode=="stick" else .44*p["actuator_gain"]-.06;slip=0 if mode=="stick" else .03*.44*p["actuator_gain"]-.0009;oracle &= contains(terminal["tangential_velocity_interval_m_s"],v) and contains(terminal["slip_distance_interval_m"],slip)
 ck("8192_pointwise_three_step_oracles_are_enclosed",oracle)
 ck("terminal_gap_velocity_slip_and_energy_bounds_hold",all(abs(x["states"][-1]["contact_gap_interval_m"][0])<=1e-12 and max(abs(v) for v in x["states"][-1]["slip_distance_interval_m"])<=.02 and x["states"][-1]["kinetic_energy_interval_j"][0]>=0 for x in paths))
 ck("bounded_fixture_claim_does_not_promote_general_authority",r["multi_depth_reachable_set_propagation_executed"] and r["bounded_fixture_continuous_hybrid_reachability_executed"] and not any(r[k] for k in ("continuous_hybrid_reachability_executed","continuous_containment_claimed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm653-g8-tight-") as t:
  td=Path(t);tight=copy.deepcopy(q);tight["terminal_constraints"]["absolute_slip_distance_max_m"]=.001;tp=td/"tight.json";tp.write_bytes(canonical(tight))
  with patch.object(module,"_expected",return_value=tight):control=compile_multidepth_continuous_reachable_set(G7,PART,tp)
  ck("failed_terminal_constraint_forces_abstention",control["status"]=="abstain" and control["abstention_required"] and not control["terminal_constraints_certified"])
 ck("deterministic_multidepth_receipt",compile_set()["multidepth_continuous_reachable_set_receipt_id"]==r["multidepth_continuous_reachable_set_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm653-g8-") as t:
  td=Path(t);out=td/"nested/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_multidepth_continuous_reachable_set.py"),"--gate7",str(G7),"--partition",str(PART),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cli=json.loads(out.read_text()) if out.is_file() else {};attacks=[];muts=(lambda z:z.__setitem__("horizon_steps",1),lambda z:z.__setitem__("kinetic_friction_deceleration_m_s2",0.),lambda z:z["terminal_constraints"].__setitem__("absolute_slip_distance_max_m",1.),lambda z:z.__setitem__("branch_policy","one_mode_only"),lambda z:z.__setitem__("unresolved_or_missing_path","ignore"),lambda z:z["modalities"].__setitem__("video_input",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(q);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:compile_set(p);attacks.append(False)
   except (MultidepthContinuousReachableSetError,ValueError,OSError):attacks.append(True)
  bad=json.loads(G7.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-g7.json";bp.write_bytes(canonical(bad))
  try:compile_set(POLICY,bp);attacks.append(False)
  except (MultidepthContinuousReachableSetError,ValueError,OSError):attacks.append(True)
  badp=copy.deepcopy(part);badp["adaptive_hybrid_cell_subdivision_receipt_id"]="0"*64;bpp=td/"bad-part.json";bpp.write_bytes(canonical(badp))
  try:compile_set(POLICY,G7,bpp);attacks.append(False)
  except (MultidepthContinuousReachableSetError,ValueError,OSError):attacks.append(True)
  ck("cli_policy_evidence_partition_modality_authority_claim_controls",run.returncode==0 and cli.get("multidepth_continuous_reachable_set_receipt_id")==r["multidepth_continuous_reachable_set_receipt_id"] and all(attacks))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round653.multidepth-continuous-reachable-set-evidence.v1","round":653,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate_7_evidence_identity":r["gate_7_evidence_identity"],"gate_7_partition_receipt_id":r["gate_7_partition_receipt_id"],"multidepth_continuous_reachable_set_receipt_id":r["multidepth_continuous_reachable_set_receipt_id"],"source_leaf_count":177,"reachable_path_count":242,"horizon_steps":3,"propagated_state_count":726,"deterministic_continuum_sample_count":8192,"every_source_cell_mode_has_path":True,"terminal_constraints_certified":True,"failed_terminal_constraint_forces_abstention":True,"multi_depth_reachable_set_propagation_executed":True,"bounded_fixture_continuous_hybrid_reachability_executed":True,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-653-multidepth-continuous-reachable-set-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

from __future__ import annotations
import copy,hashlib,json,random,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import src.adaptive_hybrid_cell_subdivision as module
from src.adaptive_hybrid_cell_subdivision import AdaptiveHybridCellSubdivisionError,compile_adaptive_hybrid_cell_subdivision
from src.nonlocal_tetrahedral_chain_contract import canonical
G6=ROOT/"data/round-653-coupled-friction-mode-subdivision-evidence.json";POLICY=ROOT/"specs/round653_gate7_adaptive_cell_subdivision_policy.json"
def compile_partition(policy=POLICY,gate6=G6):return compile_adaptive_hybrid_cell_subdivision(gate6,policy)
def inside(point,bounds):return all(bounds[n][0]<=point[n]<=bounds[n][1] for n in bounds)
def main()->int:
 r=compile_partition();q=json.loads(POLICY.read_text());leaves=r["terminal_cells"];splits=r["split_certificates"];checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate6_identity_and_bounded_truth_boundary",r["gate_6_evidence_identity"]=="860056bf23ed3f977be333a4073df1005fc6ad663c91704c5635e44315759913" and r["adaptive_subdivision_executed"] and not r["full_multidepth_reachability_executed"] and not r["continuous_containment_claimed"])
 ck("five_dimensional_root_and_symbol_lineage",r["uncertainty_dimension"]==5 and r["named_symbols_preserved"]==sorted(q["uncertainty_axes"]) and r["root_bounds"]==q["uncertainty_axes"])
 ck("finite_tree_accounting_is_exact",r["created_cell_count"]==353 and r["split_count"]==176 and r["leaf_count"]==177 and r["created_cell_count"]==2*r["split_count"]+1 and r["leaf_count"]==r["split_count"]+1)
 ck("depth_and_cell_budgets_are_respected",r["maximum_observed_depth"]==12 and r["maximum_observed_depth"]<=q["maximum_subdivision_depth"] and r["created_cell_count"]<=q["maximum_cell_count"] and r["finite_budget_termination_proven"])
 ck("every_structural_split_has_closed_parent_cover",r["every_split_child_union_covers_parent"] and all(x["closed_boundary_shared"] and x["child_union_covers_parent"] for x in splits))
 ids={"root"};structure=True
 for s in splits:
  structure &= s["parent_cell_id"] in ids and s["left_child_id"] not in ids and s["right_child_id"] not in ids;ids|={s["left_child_id"],s["right_child_id"]}
 ck("tree_identifiers_are_acyclic_and_reachable",structure and len(ids)==r["created_cell_count"] and all(x["cell_id"] in ids for x in leaves))
 spectator=True
 for x in leaves:
  for n in ("rigid_center_x_offset_m","rigid_center_y_offset_m","rigid_center_z_offset_m"):spectator &= x["bounds"][n]==q["uncertainty_axes"][n]
 ck("unsplit_spectator_axes_remain_complete",spectator)
 counts=r["terminal_classification_counts"]
 ck("terminal_classification_accounting_complete",sum(counts.values())==r["leaf_count"] and counts=={"stick_certified":73,"slide_certified":39,"boundary_both_modes_certified":65,"budget_exhausted":0})
 ck("all_boundary_cells_retain_both_modes",r["boundary_cells_retain_all_admissible_modes"] and all(x["admissible_modes"]==["stick","slide_contact_0"] for x in leaves if x["classification"]=="boundary_both_modes_certified"))
 ck("every_terminal_cell_is_certified_without_abstention",r["every_terminal_cell_certified"] and not r["abstention_required"] and all(x["certified"] and not x["abstain"] for x in leaves))
 rng=random.Random(65307);coverage=mode_ok=True;t=q["stick_slide_threshold_nominal_gain"]
 for _ in range(8192):
  point={n:rng.uniform(*v) for n,v in q["uncertainty_axes"].items()};covered=[x for x in leaves if inside(point,x["bounds"])];coverage &= bool(covered);mode="stick" if point["actuator_gain"]<=t*(1+point["rigid_normal_velocity_offset_m_s"]) else "slide_contact_0";mode_ok &= any(mode in x["admissible_modes"] for x in covered)
 ck("8192_continuum_points_are_covered",coverage)
 ck("8192_pointwise_physical_modes_are_retained",mode_ok)
 boundary_ok=True
 for s in splits:
  p={n:(v[0]+v[1])/2 for n,v in q["uncertainty_axes"].items()};p[s["split_axis"]]=s["split_value"];boundary_ok &= any(inside(p,x["bounds"]) for x in leaves)
 ck("every_split_boundary_remains_covered",boundary_ok)
 with tempfile.TemporaryDirectory(prefix="wm653-g7-budget-") as tdir:
  td=Path(tdir);forced=copy.deepcopy(q);forced["maximum_cell_count"]=1;fp=td/"forced.json";fp.write_bytes(canonical(forced))
  with patch.object(module,"_expected",return_value=forced):control=compile_adaptive_hybrid_cell_subdivision(G6,fp)
  ck("forced_budget_exhaustion_abstains_fail_closed",control["status"]=="abstain" and control["abstention_required"] and not control["every_terminal_cell_certified"] and control["terminal_classification_counts"]["budget_exhausted"]==1)
 ck("deterministic_partition_receipt",compile_partition()["adaptive_hybrid_cell_subdivision_receipt_id"]==r["adaptive_hybrid_cell_subdivision_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm653-g7-") as tdir:
  td=Path(tdir);out=td/"nested/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_adaptive_hybrid_cell_subdivision.py"),"--gate6",str(G6),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cli=json.loads(out.read_text()) if out.is_file() else {};attacks=[];muts=(lambda z:z.__setitem__("maximum_subdivision_depth",2),lambda z:z.__setitem__("maximum_cell_count",10),lambda z:z.__setitem__("split_rule","first_axis"),lambda z:z["terminal_modes"].__setitem__("threshold_intersection_at_limit",["stick"]),lambda z:z.__setitem__("unresolved_or_budget_exhausted","continue"),lambda z:z["modalities"].__setitem__("video_output",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(q);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:compile_partition(p);attacks.append(False)
   except (AdaptiveHybridCellSubdivisionError,ValueError,OSError):attacks.append(True)
  bad=json.loads(G6.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-g6.json";bp.write_bytes(canonical(bad))
  try:compile_partition(POLICY,bp);attacks.append(False)
  except (AdaptiveHybridCellSubdivisionError,ValueError,OSError):attacks.append(True)
  ck("cli_budget_mode_policy_lineage_modality_authority_claim_controls",run.returncode==0 and cli.get("adaptive_hybrid_cell_subdivision_receipt_id")==r["adaptive_hybrid_cell_subdivision_receipt_id"] and all(attacks) and not any(r[k] for k in ("full_multidepth_reachability_executed","continuous_hybrid_reachability_executed","continuous_containment_claimed","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round653.adaptive-hybrid-cell-subdivision-evidence.v1","round":653,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate_6_evidence_identity":r["gate_6_evidence_identity"],"adaptive_hybrid_cell_subdivision_receipt_id":r["adaptive_hybrid_cell_subdivision_receipt_id"],"uncertainty_dimension":5,"created_cell_count":r["created_cell_count"],"split_count":r["split_count"],"leaf_count":r["leaf_count"],"maximum_observed_depth":r["maximum_observed_depth"],"deterministic_continuum_sample_count":8192,"every_split_child_union_covers_parent":True,"every_terminal_cell_certified":True,"boundary_cells_retain_all_admissible_modes":True,"forced_budget_exhaustion_abstains":True,"adaptive_subdivision_executed":True,"full_multidepth_reachability_executed":False,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-653-adaptive-hybrid-cell-subdivision-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

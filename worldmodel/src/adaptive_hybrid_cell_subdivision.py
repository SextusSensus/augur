from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
GATE6_IDENTITY="860056bf23ed3f977be333a4073df1005fc6ad663c91704c5635e44315759913"
class AdaptiveHybridCellSubdivisionError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise AdaptiveHybridCellSubdivisionError("JSON root differs")
 return v
def _verified_gate6(p:Path):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round653.coupled-friction-mode-subdivision-evidence.v1" or v.get("gate")!=6 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=GATE6_IDENTITY or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("continuous_containment_claimed") is not False or v.get("physical_execution_authorized") is not False:raise AdaptiveHybridCellSubdivisionError("Gate 6 evidence differs")
def _expected():return {"schema":"worldmodel.adaptive-cell-subdivision-policy.v1","policy_id":"round653-five-axis-friction-boundary-adaptive-partition","gate_6_evidence_identity":GATE6_IDENTITY,"uncertainty_axes":{"rigid_center_x_offset_m":[-2e-7,2e-7],"rigid_center_y_offset_m":[-2e-7,2e-7],"rigid_center_z_offset_m":[-5e-9,5e-9],"rigid_normal_velocity_offset_m_s":[-2e-4,2e-4],"actuator_gain":[.98,1.02]},"stick_slide_threshold_nominal_gain":.9824227496641291,"maximum_subdivision_depth":12,"maximum_cell_count":4096,"minimum_axis_width_fraction":.000244140625,"split_rule":"largest_normalized_threshold_influence_between_gain_and_normal_velocity","terminal_modes":{"below_threshold":["stick"],"above_threshold":["slide_contact_0"],"threshold_intersection_at_limit":["stick","slide_contact_0"]},"coverage_policy":"closed_children_share_split_boundary_and_union_equals_parent","unresolved_or_budget_exhausted":"abstain","modalities":{"image_input":False,"image_output":False,"video_input":False,"video_output":False},"authority":AUTHORITY}
def _classify(cell,t):
 dv=cell["rigid_normal_velocity_offset_m_s"];g=cell["actuator_gain"];lo=t*(1+dv[0]);hi=t*(1+dv[1])
 if g[1]<=lo:return "stick_certified",["stick"],[lo,hi]
 if g[0]>=hi:return "slide_certified",["slide_contact_0"],[lo,hi]
 return "threshold_intersection",["stick","slide_contact_0"],[lo,hi]
def compile_adaptive_hybrid_cell_subdivision(gate6_path:Path,policy_path:Path)->dict[str,Any]:
 _verified_gate6(gate6_path);q=_load(policy_path)
 if q!=_expected():raise AdaptiveHybridCellSubdivisionError("adaptive subdivision policy differs")
 root={n:list(v) for n,v in q["uncertainty_axes"].items()};root_width={n:v[1]-v[0] for n,v in root.items()};t=q["stick_slide_threshold_nominal_gain"];stack=[("root",0,root)];leaves=[];splits=[];created=1;abstain=False
 while stack:
  node,depth,cell=stack.pop();kind,modes,threshold=_classify(cell,t)
  if kind!="threshold_intersection":leaves.append({"cell_id":node,"depth":depth,"bounds":cell,"classification":kind,"admissible_modes":modes,"threshold_interval":threshold,"certified":True,"abstain":False});continue
  dg=cell["actuator_gain"][1]-cell["actuator_gain"][0];dv=cell["rigid_normal_velocity_offset_m_s"][1]-cell["rigid_normal_velocity_offset_m_s"][0];axis="actuator_gain" if dg/root_width["actuator_gain"]>=t*dv/(t*root_width["rigid_normal_velocity_offset_m_s"]) else "rigid_normal_velocity_offset_m_s"
  width=cell[axis][1]-cell[axis][0]
  if depth>=q["maximum_subdivision_depth"] or width<=root_width[axis]*q["minimum_axis_width_fraction"]:
   leaves.append({"cell_id":node,"depth":depth,"bounds":cell,"classification":"boundary_both_modes_certified","admissible_modes":modes,"threshold_interval":threshold,"certified":True,"abstain":False});continue
  if created+2>q["maximum_cell_count"]:
   leaves.append({"cell_id":node,"depth":depth,"bounds":cell,"classification":"budget_exhausted","admissible_modes":[],"threshold_interval":threshold,"certified":False,"abstain":True});abstain=True;continue
  mid=(cell[axis][0]+cell[axis][1])/2;left={n:list(v) for n,v in cell.items()};right={n:list(v) for n,v in cell.items()};left[axis][1]=mid;right[axis][0]=mid;l=node+"L";r=node+"R";splits.append({"parent_cell_id":node,"depth":depth,"split_axis":axis,"split_value":mid,"left_child_id":l,"right_child_id":r,"closed_boundary_shared":left[axis][1]==right[axis][0],"child_union_covers_parent":left[axis][0]==cell[axis][0] and right[axis][1]==cell[axis][1] and left[axis][1]==right[axis][0]});created+=2;stack.append((r,depth+1,right));stack.append((l,depth+1,left))
 all_cert=all(x["certified"] for x in leaves);counts={k:sum(x["classification"]==k for x in leaves) for k in ("stick_certified","slide_certified","boundary_both_modes_certified","budget_exhausted")};result={"schema":"worldmodel.adaptive-hybrid-cell-subdivision-certificate.v1","status":"finite_partition_certified" if all_cert else "abstain","gate_6_evidence_identity":GATE6_IDENTITY,"policy_id":q["policy_id"],"uncertainty_dimension":5,"named_symbols_preserved":sorted(root),"root_bounds":root,"created_cell_count":created,"split_count":len(splits),"leaf_count":len(leaves),"maximum_observed_depth":max(x["depth"] for x in leaves),"split_certificates":splits,"terminal_cells":leaves,"terminal_classification_counts":counts,"every_split_child_union_covers_parent":all(x["child_union_covers_parent"] and x["closed_boundary_shared"] for x in splits),"every_terminal_cell_certified":all_cert,"boundary_cells_retain_all_admissible_modes":all(x["admissible_modes"]==["stick","slide_contact_0"] for x in leaves if x["classification"]=="boundary_both_modes_certified"),"finite_budget_termination_proven":created<=q["maximum_cell_count"] and max(x["depth"] for x in leaves)<=q["maximum_subdivision_depth"],"unresolved_cells_force_abstention":True,"abstention_required":abstain,"adaptive_subdivision_executed":True,"full_multidepth_reachability_executed":False,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["adaptive_hybrid_cell_subdivision_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

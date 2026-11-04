from __future__ import annotations
import copy,hashlib,json,math,random,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.coupled_friction_mode_subdivision import CoupledFrictionModeSubdivisionError,compile_coupled_friction_mode_subdivision
from src.nonlocal_tetrahedral_chain_contract import canonical
G5=ROOT/"data/round-653-interbody-contact-guard-reset-evidence.json";POLICY=ROOT/"specs/round653_gate6_coupled_friction_mode_subdivision_policy.json"
def compile_modes(policy=POLICY,gate5=G5):return compile_coupled_friction_mode_subdivision(gate5,policy)
def inside(x,b):return b[0]<=x<=b[1]
def main()->int:
 r=compile_modes();q=json.loads(POLICY.read_text());checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate5_identity_and_bounded_truth_boundary",r["gate_5_evidence_identity"]=="00205fabb74d43bf99fa8ee291e003e336266cb09f3c3a8ee3bc9a976db7fc91" and r["coupled_contact_mode_subdivision_executed"] and not r["continuous_hybrid_reachability_executed"] and not r["continuous_containment_claimed"])
 ck("five_dimensional_uncertainty_lineage_preserved",r["uncertainty_dimension"]==5 and r["named_symbols_preserved"]==sorted(q["uncertainty_axes"]))
 ck("both_contact_operators_are_positive_and_coupled",r["normal_operator_determinant"]>0 and r["tangential_operator_determinant"]>0 and r["cross_contact_coupling_present"] and q["normal_delassus"][0][1]!=0 and q["tangential_delassus"][0][1]!=0)
 ck("normal_impulses_are_strictly_positive",all(x[0]>0 for x in r["normal_impulse_intervals_n_s"]))
 base_n0=(1.2-.16)/1.16;base_n1=(-.2+.8)/1.16;c0=(.9*.44-.3*.088)/.81;c1=(-.3*.44+.088)/.81;threshold=.5*base_n0/c0
 ck("analytical_stick_slide_threshold_matches",math.isclose(r["stick_slide_threshold_nominal_gain"],threshold,rel_tol=0,abs_tol=1e-15) and math.isclose(r["stick_slide_threshold_gain_interval"][0],threshold*.9998,rel_tol=0,abs_tol=1e-15) and math.isclose(r["stick_slide_threshold_gain_interval"][1],threshold*1.0002,rel_tol=0,abs_tol=1e-15))
 b=r["subdivision_branches"]
 ck("three_expected_closed_subdivision_branches",r["branch_count"]==3 and [x["branch_id"] for x in b]==["guaranteed-stick","boundary-ambiguous","guaranteed-slide"] and all(x["actuator_gain_interval"][0]<=x["actuator_gain_interval"][1] for x in b))
 ck("child_union_covers_parent_without_gap",r["child_union_covers_parent"] and r["closed_boundary_overlap"] and b[0]["actuator_gain_interval"][0]==.98 and b[2]["actuator_gain_interval"][1]==1.02 and b[0]["actuator_gain_interval"][1]==b[1]["actuator_gain_interval"][0] and b[1]["actuator_gain_interval"][1]==b[2]["actuator_gain_interval"][0])
 ck("ambiguous_band_retains_both_modes",r["ambiguous_cells_retain_all_admissible_modes"] and b[1]["admissible_modes"]==["stick","slide_contact_0"])
 rng=random.Random(65306);normal_ok=stick_ok=slide_ok=slide_solution_ok=classification_ok=True
 for _ in range(4096):
  dv=rng.uniform(-2e-4,2e-4);gain=rng.uniform(.98,1.02);alpha=1+dv;ln0=base_n0*alpha;ln1=base_n1*alpha;lt0=-c0*gain;lt1=-c1*gain;normal_ok &= inside(ln0,r["normal_impulse_intervals_n_s"][0]) and inside(ln1,r["normal_impulse_intervals_n_s"][1])
  point_threshold=threshold*alpha;mode="stick" if gain<=point_threshold else "slide_contact_0";branch=next(x for x in b if inside(gain,x["actuator_gain_interval"]) and (x["branch_id"]!="boundary-ambiguous" or True));classification_ok &= any(inside(gain,x["actuator_gain_interval"]) and mode in x["admissible_modes"] for x in b)
  if gain<=b[0]["actuator_gain_interval"][1]:stick_ok &= abs(lt0)<=.5*ln0+1e-15 and abs(lt1)<=.5*ln1+1e-15
  if gain>=b[2]["actuator_gain_interval"][0]:
   slide_ok &= abs(lt0)>=.5*ln0-1e-15;sl0=-.5*ln0;sl1=-(.088*gain+.3*sl0)/.9;res=.44*gain+sl0+.3*sl1;slide_solution_ok &= abs(sl1)<=.5*ln1+1e-15 and res>=-1e-14 and abs(.088*gain+.3*sl0+.9*sl1)<=1e-14
 ck("4096_normal_impulse_oracles_enclosed",normal_ok)
 ck("guaranteed_stick_branch_satisfies_both_cones",stick_ok)
 ck("guaranteed_slide_branch_exceeds_contact0_stick_limit",slide_ok)
 ck("slide_candidate_saturates_contact0_and_sticks_contact1",slide_solution_ok and r["slide_contact_0_candidate"]["contact_1_friction_limit_satisfied"] and r["slide_contact_0_candidate"]["contact_0_residual_tangent_velocity_interval_m_s"][0]>=-1e-14)
 ck("every_continuum_sample_has_an_admissible_branch",classification_ok)
 grid_ok=True
 for i in range(10001):
  g=.98+.04*i/10000;grid_ok &= any(inside(g,x["actuator_gain_interval"]) for x in b)
 ck("dense_parent_grid_has_no_subdivision_gap",grid_ok)
 ck("deterministic_coupled_mode_receipt",compile_modes()["coupled_friction_mode_subdivision_receipt_id"]==r["coupled_friction_mode_subdivision_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm653-g6-") as t:
  td=Path(t);out=td/"nested/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_coupled_friction_mode_subdivision.py"),"--gate5",str(G5),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);cli=json.loads(out.read_text()) if out.is_file() else {};attacks=[];muts=(lambda z:z["normal_delassus"][0].__setitem__(1,0.),lambda z:z["tangential_delassus"][0].__setitem__(1,0.),lambda z:z["friction_coefficients"].__setitem__(0,.9),lambda z:z.__setitem__("boundary_policy","choose_one"),lambda z:z["uncertainty_axes"].__setitem__("actuator_gain",[1.,1.]),lambda z:z["modalities"].__setitem__("image_input",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(q);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:compile_modes(p);attacks.append(False)
   except (CoupledFrictionModeSubdivisionError,ValueError,OSError):attacks.append(True)
  bad=json.loads(G5.read_text());bad["evidence_identity"]="0"*64;bp=td/"bad-g5.json";bp.write_bytes(canonical(bad))
  try:compile_modes(POLICY,bp);attacks.append(False)
  except (CoupledFrictionModeSubdivisionError,ValueError,OSError):attacks.append(True)
  ck("cli_operator_policy_lineage_modality_authority_and_claim_controls",run.returncode==0 and cli.get("coupled_friction_mode_subdivision_receipt_id")==r["coupled_friction_mode_subdivision_receipt_id"] and all(attacks) and not any(r[k] for k in ("full_multidepth_reachability_executed","continuous_hybrid_reachability_executed","continuous_containment_claimed","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round653.coupled-friction-mode-subdivision-evidence.v1","round":653,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate_5_evidence_identity":r["gate_5_evidence_identity"],"coupled_friction_mode_subdivision_receipt_id":r["coupled_friction_mode_subdivision_receipt_id"],"uncertainty_dimension":5,"deterministic_continuum_sample_count":4096,"branch_count":3,"stick_slide_threshold_gain_interval":r["stick_slide_threshold_gain_interval"],"child_union_covers_parent":True,"ambiguous_cells_retain_all_admissible_modes":True,"coupled_contact_mode_subdivision_executed":True,"full_multidepth_reachability_executed":False,"continuous_hybrid_reachability_executed":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-653-coupled-friction-mode-subdivision-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

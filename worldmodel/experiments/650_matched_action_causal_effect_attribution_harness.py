from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.matched_action_causal_effect_attribution import MatchedActionCausalEffectError,compile_matched_action_causal_effects
from src.nonlocal_tetrahedral_chain_contract import canonical
def main()->int:
 checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 g3=ROOT/"data/round-650-action-conditioned-coupled-transition-evidence.json";g2=ROOT/"data/round-650-action-conditioned-multibody-event-timing-evidence.json";g1=ROOT/"data/round-650-multibody-actuator-action-injection-evidence.json";request=ROOT/"examples/round649_multibody_contact_graph/unified-multibody-reasoning-request.json";examples=ROOT/"examples";evidence=ROOT/"data";action=ROOT/"examples/round650_embodied_action_planning/actuator-action.json";eq=ROOT/"examples/round650_embodied_action_planning/action-conditioned-event-query.json";tq=ROOT/"examples/round650_embodied_action_planning/action-conditioned-coupled-transition-query.json";aq=ROOT/"examples/round650_embodied_action_planning/causal-effect-attribution-query.json";query=json.loads(aq.read_text());r=compile_matched_action_causal_effects(g3,g2,g1,request,examples,evidence,action,eq,tq,aq);c=r["outcome_channels"]
 def compile_value(v=query,g3p=g3,ap=action,tqp=tq):
  with tempfile.TemporaryDirectory(prefix="wm650-g4-") as td:
   p=Path(td)/"q.json";p.write_bytes(canonical(v));return compile_matched_action_causal_effects(g3p,g2,g1,request,examples,evidence,ap,eq,tqp,p)
 def rejected(v=query,g3p=g3,ap=action,tqp=tq):
  try:compile_value(v,g3p,ap,tqp)
  except (MatchedActionCausalEffectError,OSError,ValueError):return True
  return False
 check("gate3_lineage_and_receipt_bound",r["gate_3_evidence_identity"]=="5a5227f12c3c83f9449a311a22ce1d979b62c423f2b1aa16b1fafb310c0bc6c7" and r["action_conditioned_transition_receipt_id"]=="9f7194fbcafe804e4281b392085579c918152a0ff7b4ce153c90400d12c5316b")
 check("matched_structural_intervention_contract",r["confounding_control"]=="exact_matched_initial_state_solver_horizon_and_parameters" and len(r["matched_initial_state_sha256"])==64)
 check("treatment_assignments_exact",r["treatment_assignments"]=={"reverse":-1.0,"hold":0.0,"forward":1.0})
 check("all_eight_outcome_channels_attributed",set(c)=={"rigid_center_m","rigid_linear_velocity_m_s","rigid_angular_velocity_rad_s","deformable_position_m","deformable_velocity_m_s","redetected_interbody_event_time_s","environment_impulse_n_s","coupled_impulse_n_s"})
 check("odd_even_decomposition_closes",r["maximum_algebraic_decomposition_residual"]<1e-12 and all(x["decomposition_residual"]<1e-12 for x in c.values()))
 check("rigid_position_action_effect_nonzero",c["rigid_center_m"]["odd_effect_norm"]>1.9e-4)
 check("rigid_velocity_and_rotation_effects_nonzero",c["rigid_linear_velocity_m_s"]["odd_effect_norm"]>.03 and c["rigid_angular_velocity_rad_s"]["odd_effect_norm"]>.4)
 check("deformable_state_effects_nonzero",c["deformable_position_m"]["odd_effect_norm"]>3e-6 and c["deformable_velocity_m_s"]["odd_effect_norm"]>6e-4)
 check("event_time_effect_nonzero",c["redetected_interbody_event_time_s"]["odd_effect_norm"]>9e-7)
 check("environment_and_coupled_impulse_effects_nonzero",c["environment_impulse_n_s"]["odd_effect_norm"]>.03 and c["coupled_impulse_n_s"]["odd_effect_norm"]>.03)
 check("contact_mediation_nonzero",r["contact_mediation_nonzero"] and r["rigid_position_contact_mediated_effect_norm_m"]>1.2e-4)
 check("nonlinear_interactions_disclosed",c["rigid_center_m"]["nonlinear_interaction_norm"]>2e-6 and c["coupled_impulse_n_s"]["nonlinear_interaction_norm"]>7e-3)
 check("causal_scope_bounded",r["causal_claim_scope"]=="deterministic_structural_interventions_on_one_repository_fixture" and r["baseline_replay_count"]==1)
 check("nonexecuting_truth_boundary",not any(r[k] for k in ("physical_dynamics_executed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 check("deterministic_receipt",compile_matched_action_causal_effects(g3,g2,g1,request,examples,evidence,action,eq,tq,aq)["matched_action_causal_effect_receipt_id"]==r["matched_action_causal_effect_receipt_id"])
 with tempfile.TemporaryDirectory(prefix="wm650-g4-cli-") as td:
  out=Path(td)/"deep/out.json";run=subprocess.run([sys.executable,str(ROOT/"build_matched_action_causal_effects.py"),"--gate3",str(g3),"--gate2",str(g2),"--gate1",str(g1),"--request",str(request),"--examples-root",str(examples),"--evidence-root",str(evidence),"--action",str(action),"--event-query",str(eq),"--transition-query",str(tq),"--attribution-query",str(aq),"--output",str(out)],cwd=td,capture_output=True,text=True,timeout=120);baseline=copy.deepcopy(query);baseline["baseline_branch_id"]="forward";channel=copy.deepcopy(query);channel["outcome_channels"].pop();threshold=copy.deepcopy(query);threshold["minimum_event_time_effect_s"]=1e-3;auth=copy.deepcopy(query);auth["authority"]["physical_execution_authorized"]=True;gv=json.loads(g3.read_text());gv["evidence_identity"]="0"*64;badg=Path(td)/"g3.json";badg.write_bytes(canonical(gv));tv=json.loads(tq.read_text());tv["contact_solver"]="sequential";badt=Path(td)/"t.json";badt.write_bytes(canonical(tv));check("cli_and_baseline_channel_threshold_authority_transition_lineage_controls",run.returncode==0 and json.loads(out.read_text())["matched_action_causal_effect_receipt_id"]==r["matched_action_causal_effect_receipt_id"] and all((rejected(baseline),rejected(channel),rejected(threshold),rejected(auth),rejected(g3p=badg),rejected(tqp=badt))))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round650.matched-action-causal-effect-attribution-evidence.v1","round":650,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"matched_action_causal_effect_receipt_id":r["matched_action_causal_effect_receipt_id"],"gate_3_evidence_identity":r["gate_3_evidence_identity"],"outcome_channel_count":len(c),"maximum_algebraic_decomposition_residual":r["maximum_algebraic_decomposition_residual"],"rigid_position_odd_effect_norm_m":c["rigid_center_m"]["odd_effect_norm"],"rigid_angular_velocity_odd_effect_norm_rad_s":c["rigid_angular_velocity_rad_s"]["odd_effect_norm"],"deformable_position_odd_effect_norm_m":c["deformable_position_m"]["odd_effect_norm"],"event_time_odd_effect_s":c["redetected_interbody_event_time_s"]["odd_effect_norm"],"coupled_impulse_odd_effect_norm_n_s":c["coupled_impulse_n_s"]["odd_effect_norm"],"rigid_position_contact_mediated_effect_norm_m":r["rigid_position_contact_mediated_effect_norm_m"],"causal_claim_scope":r["causal_claim_scope"],"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-650-matched-action-causal-effect-attribution-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);return 0
if __name__=="__main__":raise SystemExit(main())

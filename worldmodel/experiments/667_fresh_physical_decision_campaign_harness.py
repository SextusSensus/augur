from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_physical_decision_campaign import FreshPhysicalDecisionCampaignError,compile_fresh_physical_decision_campaign
from src.variable_scene_reasoning_contract import canonical
SEAL=ROOT/"data/round-666-completion-seal-evidence.json";BLIND=ROOT/"data/round-666-fresh-panda-blind-evaluation-evidence.json";POLICY=ROOT/"specs/round667_gate1_new_campaign_hypothesis_policy.json";OUTPUT=ROOT/"data/round-667-fresh-physical-decision-campaign.json";POLICY_SHA="863f38ca38c71d861858d5568d4000341e9f14a6c6936022c1856d470fa9505e";RECEIPT="118ca789a96cc7fb46e1ec7fab2304d63c4e630c6046362a8ed76a17d0518b37"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(policy=POLICY):return compile_fresh_physical_decision_campaign(SEAL,BLIND,policy)
def refused(fn):
 try:fn();return False
 except (FreshPhysicalDecisionCampaignError,ValueError,OSError,KeyError):return True
def main():
 inputs=(SEAL,BLIND,POLICY,OUTPUT);before={str(p):sha(p) for p in inputs};r=build();checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("round666_seal_is_exact",r["round666_seal_evidence_identity"]=="c4a179c0f120769269dd8731448b9510397b27ef5df8a477d53cbfa91bda2d55")
 check("frozen_hypothesis_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("round666_negative_result_is_preserved",r["round666_negative_result_preserved"])
 check("fresh_campaign_receipt_is_exact",r["fresh_campaign_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("fresh_campaign_receipt_id");check("complete_campaign_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("bounded_gate_and_multihorizon_hypothesis_is_explicit","bounded learned residual gating" in r["hypothesis"] and "multihorizon loss" in r["hypothesis"])
 check("eight_model_and_ablation_families_are_frozen",len(r["required_model_families"])==8 and "bounded_gated_hybrid" in r["required_model_families"] and "action_permutation" in r["required_model_families"])
 check("five_fresh_roles_total_400",r["fresh_roles"]=={"train":192,"calibration":48,"prediction_heldout":64,"decision_heldout":64,"stress":32} and r["fresh_episode_total"]==400)
 check("fresh_seed_namespace_is_exact",r["seed_namespace"]=={"first":667000,"last":667399,"unique":True})
 check("prediction_horizons_are_one_five_ten",r["prediction_horizons"]==[1,5,10])
 check("decision_task_uses_postselection_simulator_oracle",r["decision_task"]["selection_fixed_before_simulator_outcome_calls"] and r["decision_task"]["candidate_sequences_frozen_before_evaluation"])
 check("decision_metrics_measure_quality_safety_and_regret",r["decision_task"]["metrics"]==["realized_goal_distance","success_rate","constraint_violation_rate","regret_to_oracle"])
 check("six_required_properties_are_conjunctive",len(r["required_properties"])==6 and r["all_acceptance_criteria_required"])
 check("no_data_training_or_target_access_occurred",not r["round667_data_collected"] and not r["round667_training_executed"] and not r["round667_protected_targets_opened"])
 check("no_learned_hardware_or_deployment_authority_exists",not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g1-") as temp:
  root=Path(temp);out=root/"campaign.json";run=subprocess.run([sys.executable,str(ROOT/"compile_fresh_physical_decision_campaign.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mut=root/"policy.json";v=json.loads(POLICY.read_text());v["retroactive_round666_acceptance_forbidden"]=False;mut.write_bytes(canonical(v));check("cli_is_deterministic_inputs_immutable_and_retroactive_acceptance_refused",run.returncode==0 and out.read_bytes()==OUTPUT.read_bytes() and json.loads(out.read_text())==r and before=={str(p):sha(p) for p in inputs} and refused(lambda:build(mut)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.fresh-physical-decision-campaign-evidence.v1","round":667,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"fresh_campaign_receipt_id":RECEIPT,"round667_data_collected":False,"round667_training_executed":False,"round667_protected_targets_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-fresh-physical-decision-campaign-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

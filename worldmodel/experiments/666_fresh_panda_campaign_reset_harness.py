from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_panda_campaign_reset import FreshPandaCampaignResetError,verify_fresh_panda_campaign_reset
from src.variable_scene_reasoning_contract import canonical
PRED=ROOT/"data/round-665-panda-push-training-protocol-failure-evidence.json";CONTRACT=ROOT/"specs/round666_gate1_fresh_campaign_reset_contract.json";TRAINER=ROOT/"src/panda_push_hybrid_training.py";DATASET=ROOT/"data/round-665-panda-push-trajectories.npz";ROLES=ROOT/"data/round-665-panda-push-episode-role-commitment.json";PRED_ID="c496a737311f9eb9d0afb99c918f2ad2772fc0a99bb36904ce4e37557c8d9b4c";CONTRACT_SHA="444ff5af667332fcf121f7604ad89f01d11c020f7c3ba881a34e3695d85718fb"
def build(contract=CONTRACT):return verify_fresh_panda_campaign_reset(PRED,contract,TRAINER,DATASET,ROLES)
def refused(fn):
 try:fn();return False
 except (FreshPandaCampaignResetError,ValueError,OSError,KeyError):return True
def main()->int:
 inputs=(PRED,CONTRACT,TRAINER,DATASET,ROLES);before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("round665_failure_evidence_is_exact",r["predecessor_evidence_identity"]==PRED_ID)
 check("fresh_campaign_contract_is_frozen_and_exact",r["contract_sha256"]==CONTRACT_SHA)
 check("corrected_trainer_source_is_exact_and_unexecuted",r["corrected_trainer_sha256"]=="02a7ab587a9084f251bb296eac568e5f958c896583df8344f5fd64e62e25feee" and not r["corrected_training_executed"])
 check("runtime_optimizer_step_counter_is_mandatory",r["runtime_optimizer_step_counter_required"])
 check("retained_dataset_is_exact",r["retained_dataset_sha256"]=="4dca483f44a54bb46c93e9c3ff2ed14ab6876ea905915fe573c0c0027bad7c8c")
 check("original_train_role_is_retained",r["train_role_id_sha256"]=="d9c23c67e75f44d14c9dba56b66190b5ac05c86f13b550ddf56fbc1b860cb13e")
 check("unopened_heldout_is_committed_as_fresh_calibration",r["calibration_role_id_sha256"]=="cfde4bb4183f9d70b0aecb9a6c9d16e886a497a33e7f51a9757e7adb1b147c8d")
 check("unopened_stress_role_is_retained",r["stress_role_id_sha256"]=="fcce9f710029ab08f995423a254afe9ba9b04accca9d06a466e595143f0b9147")
 check("contaminated_calibration_is_exactly_excluded",r["excluded_contaminated_role"]["episode_count"]==48 and r["excluded_contaminated_role"]["may_not_be_used"])
 check("fresh_heldout_seed_range_is_precommitted",r["fresh_heldout_collection"]["episodes"]==48 and r["fresh_heldout_collection"]["base_seed"]==666000 and r["fresh_heldout_collection"]["last_seed"]==666047)
 check("qualified_simulator_and_corrected_controller_are_bound",r["fresh_heldout_collection"]["simulator_contract_sha256"]=="d344091e062685f313e695f6f92f921a8fc22753cb30520f4c1e653f327eba0f" and "safe-pose" in r["fresh_heldout_collection"]["collection_controller"])
 check("new_role_counts_are_exact",r["new_role_counts"]=={"train":192,"calibration":48,"heldout":48,"stress":32})
 check("experiment_policy_is_reused_without_metric_tuning",r["experiment_policy_sha256"]=="5a99ac106715cfa4abea1315b55094032bef570496fc96adbbf5b5a86e22788e")
 check("fresh_heldout_collection_is_authorized",r["fresh_heldout_collection_authorized"])
 unsigned=dict(r);receipt=unsigned.pop("fresh_campaign_reset_receipt_id");check("complete_campaign_reset_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm666-g1-") as temporary:
  root=Path(temporary);out=root/"reset.json";run=subprocess.run([sys.executable,str(ROOT/"verify_fresh_panda_campaign_reset.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mutated=root/"contract.json";value=json.loads(CONTRACT.read_text());value["corrected_trainer"]["executed"]=True;mutated.write_bytes(canonical(value));check("cli_is_deterministic_inputs_immutable_mutations_fail_and_targets_remain_closed",run.returncode==0 and json.loads(out.read_text())==r==build() and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs} and refused(lambda:build(contract=mutated)) and not r["calibration_targets_opened"] and not r["heldout_targets_opened"] and not r["stress_targets_opened"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round666.fresh-panda-campaign-reset-evidence.v1","round":666,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"predecessor_evidence_identity":PRED_ID,"fresh_campaign_reset_receipt_id":receipt,"fresh_heldout_collection_authorized":True,"calibration_targets_opened":False,"heldout_targets_opened":False,"stress_targets_opened":False,"corrected_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-666-fresh-panda-campaign-reset-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

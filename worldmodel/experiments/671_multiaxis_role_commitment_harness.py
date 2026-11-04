from __future__ import annotations
import copy,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from src.multitask_role_commitment import MultitaskRoleCommitmentError,materialize
from src.variable_scene_reasoning_contract import canonical
GATE3=ROOT/"data/round-671-native-shared-representation-evidence.json"; POLICY=ROOT/"specs/round671_gate4_multiaxis_role_commitment_policy.json"
def main():
    gate3=json.loads(GATE3.read_text()); policy=json.loads(POLICY.read_text()); cert=materialize(ROOT,gate3,policy); checks=[]
    def check(name,value): checks.append({"name":name,"passed":bool(value)})
    def rejected(fn):
        try: fn()
        except (MultitaskRoleCommitmentError,KeyError,ValueError): return True
        return False
    check("five_sources_are_bound",cert["source_count"]==5)
    check("all_622_episodes_are_assigned_once",cert["episode_count"]==622 and sum(x["episode_count"] for x in cert["role_summaries"].values())==622)
    check("raw_and_horizon_eligible_counts_are_distinguished",cert["raw_transition_count"]==99880 and cert["eligible_supervised_example_count"]==99676 and sum(x["transition_count"] for x in cert["role_summaries"].values())==99676)
    check("role_episode_counts_are_exact",{k:v["episode_count"] for k,v in cert["role_summaries"].items()}==policy["expected"]["role_episode_counts"])
    check("role_eligible_example_counts_are_exact",{k:v["transition_count"] for k,v in cert["role_summaries"].items()}==policy["expected"]["role_eligible_supervised_example_counts"])
    check("insertion_is_whole_task_holdout",cert["whole_task_holdout_source"]=="aloha-insertion" and {p["source_id"] for p in cert["roles"]["whole_task_holdout"]}=={"aloha-insertion"})
    check("xarm_is_whole_embodiment_holdout",cert["whole_embodiment_holdout_source"]=="xarm-pick-place" and {p["source_id"] for p in cert["roles"]["whole_embodiment_holdout"]}=={"xarm-pick-place"})
    check("input_and_target_lineage_are_separate",all(v["input_lineage_commitment_sha256"]!=v["target_lineage_commitment_sha256"] for v in cert["role_summaries"].values()))
    check("historical_exposure_is_disclosed",not cert["historically_unseen"] and not cert["cryptographically_blind"] and cert["procedurally_protected_public_data"])
    check("fresh_external_evaluation_is_required",cert["strong_generalization_claim_requires_fresh_external_evaluation"])
    check("no_raw_values_or_targets_are_opened",not cert["raw_values_read"] and not cert["targets_opened"])
    check("no_training_or_physical_authority_occurs",not cert["training_executed"] and not cert["hardware_dispatch_performed"] and not cert["deployment_approved"] and not cert["physical_execution_authorized"])
    changed=copy.deepcopy(policy); changed["claim_boundary"]["historically_unseen"]=True; check("false_unseen_claim_is_rejected",rejected(lambda:materialize(ROOT,gate3,changed)))
    changed=copy.deepcopy(policy); changed["expected"]["episode_count"]=621; check("population_mutation_is_rejected",rejected(lambda:materialize(ROOT,gate3,changed)))
    changed=copy.deepcopy(policy); changed["sources"][0]["mappings"]["test"]="development_train"; check("role_total_mutation_is_rejected",rejected(lambda:materialize(ROOT,gate3,changed)))
    changed=copy.deepcopy(gate3); changed["checks_passed"]=0; check("stale_gate3_is_rejected",rejected(lambda:materialize(ROOT,changed,policy)))
    passed=sum(x["passed"] for x in checks); evidence={"schema":"worldmodel.round671.multiaxis-role-commitment-evidence.v1","round":671,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate3_evidence_identity":gate3["evidence_identity"],"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"certificate_receipt_id":cert["multiaxis_role_commitment_receipt_id"],"implementation_sha256":hashlib.sha256((ROOT/"src/multitask_role_commitment.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"build_round671_multiaxis_role_commitment.py").read_bytes()).hexdigest(),"historically_unseen":False,"cryptographically_blind":False,"raw_values_read":False,"targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}; evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest(); (ROOT/"data/round-671-multiaxis-role-commitment.json").write_bytes(canonical(cert)); (ROOT/"data/round-671-multiaxis-role-commitment-evidence.json").write_bytes(canonical(evidence)); assert passed==len(checks)==16,json.dumps(evidence,indent=2); print(json.dumps(evidence,indent=2)); return 0
if __name__=="__main__": raise SystemExit(main())

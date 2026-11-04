"""Round 189 adversarial recalibration lifecycle Gauntlet."""
import copy,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.recalibration_promotion import activate,promote,propose,validate_proposal
from src.sealed_evaluation import canonical
from src.sequential_shift_governance import apply_delayed_audit,initialize
def reject(fn):
 try:fn();return False
 except (ContractValidationError,ValueError,TypeError,KeyError):return True
def main():
 active=initialize("a"*16,"b"*16);suspended=apply_delayed_audit(active,"c"*16,"abstain_calibration_shift",.6);proposer={"entity_id":"team-fit","role":"recalibration_proposer"};validator={"entity_id":"team-audit","role":"independent_recalibration_validator"};promoter={"entity_id":"team-release","role":"calibration_promoter"};h=lambda x:hashlib.sha256(x.encode()).hexdigest();proposal=propose(suspended,"d"*16,h("fit"),h("validation"),proposer);metrics={"candidate_calibrator_id":"d"*16,"validation_dataset_sha256":h("validation"),"maximum_ece":.012,"joint_label_retention":1,"maximum_bound_weakened":False,"brier_not_worse":True};validation=validate_proposal(proposal,metrics,validator);promotion=promote(proposal,validation,promoter);g=[]
 g.append(("suspended_state_required",proposal["suspended_state_id"]==suspended["state_id"] and reject(lambda:propose(active,"d"*16,h("fit"),h("validation"),proposer))))
 g.append(("exact_candidate_and_data_binding",proposal["candidate_calibrator_id"]==metrics["candidate_calibrator_id"] and proposal["validation_dataset_sha256"]==metrics["validation_dataset_sha256"]))
 g.append(("three_distinct_authority_entities",len({proposer["entity_id"],validator["entity_id"],promoter["entity_id"]})==3))
 g.append(("conjunctive_validation_accepts",validation["accepted"] and validation["blockers"]==[]))
 gate_rejections=[]
 for key,value in (("maximum_ece",.2),("joint_label_retention",.9),("maximum_bound_weakened",True),("brier_not_worse",False)):
  bad=dict(metrics);bad[key]=value;gate_rejections.append(validate_proposal(proposal,bad,validator)["accepted"] is False)
 invalid_numerics=[]
 for value in (True,float("nan"),float("inf"),-.01):
  bad=dict(metrics);bad["maximum_ece"]=value;invalid_numerics.append(validate_proposal(proposal,bad,validator)["accepted"] is False)
 g.append(("each_validation_gate_is_non_substitutable",all(gate_rejections) and all(invalid_numerics)))
 g.append(("shadow_promotion_not_activation",promotion["status"]=="shadow_candidate" and promotion["authority"]["promoted_to_shadow"] and not promotion["authority"]["runtime_active"]))
 g.append(("activation_unimplemented_and_refused",reject(lambda:activate(promotion))))
 attacks=[reject(lambda:validate_proposal(proposal,metrics,{"entity_id":"team-fit","role":"independent_recalibration_validator"})),reject(lambda:promote(proposal,validation,{"entity_id":"team-audit","role":"calibration_promoter"}))];tampered=copy.deepcopy(validation);tampered["accepted"]=False;attacks.append(reject(lambda:promote(proposal,tampered,promoter)));wrong=dict(metrics);wrong["candidate_calibrator_id"]="e"*16;attacks.append(reject(lambda:validate_proposal(proposal,wrong,validator)));g.append(("self_approval_tamper_and_misbinding_refused",all(attacks)))
 g.append(("deterministic_content_identities",propose(suspended,"d"*16,h("fit"),h("validation"),proposer)==proposal and validate_proposal(proposal,metrics,validator)==validation and promote(proposal,validation,promoter)==promotion))
 g.append(("nongranting_promotion_authority",not promotion["authority"]["command_executed"] and not promotion["authority"]["simulation_eligible"] and not promotion["authority"]["hardware_approved"]))
 ev={"round":189,"title":"Authorized recalibration promotion","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"proposal_id":proposal["proposal_id"],"validation_id":validation["validation_id"],"promotion_id":promotion["promotion_id"],"distinct_authority_entities":3,"candidate_status":promotion["status"],"runtime_active":False,"command_executed":False,"training_calls":0,"project_complete":False},"claims":{"demonstrated":"Suspension-bound proposal, exact lineage, three-entity separation, conjunctive independent validation, shadow promotion, and activation refusal.","not_demonstrated":"Externally governed identities, production signatures, runtime activation, rollback trials, physical validity, or deployment authority."}}
 (ROOT/"data"/"round-189-authorized-recalibration-promotion.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

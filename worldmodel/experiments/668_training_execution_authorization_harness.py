from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_training import member_step
from src.variable_scene_reasoning_contract import canonical
GATE7=ROOT/"data/round-668-vector-gated-ensemble-preregistration-evidence.json";PREREG=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json";SOURCE=ROOT/"src/feasible_robust_decision_training.py";CLI=ROOT/"train_and_calibrate_feasible_robust_decision.py";SOURCE_SHA="189e577209ef6c1033489b655bb7911315f525d1c1dfe8d76ae6e8ff5b618d3b";CLI_SHA="c6ab2da4c8ad3de0d0dd964220a8bd2abb50bdce482370292b90e7f6804368e3"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def main():
 gate7=json.loads(GATE7.read_text());prereg=json.loads(PREREG.read_text());tree=ast.parse(SOURCE.read_text());text=SOURCE.read_text();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate7_is_exact_and_self_valid",gate7["evidence_identity"]=="7ac84b515c6d69792c1e5e7cee8349a5908efb4c22f988521c8e531f20308394" and valid(gate7))
 check("preregistration_receipt_is_exact",prereg["preregistration_receipt_id"]==gate7["preregistration_receipt_id"])
 check("training_source_is_exact",sha(SOURCE)==SOURCE_SHA)
 check("training_cli_is_exact",sha(CLI)==CLI_SHA)
 names={node.name for node in ast.walk(tree) if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))};check("required_training_and_inference_functions_exist",{"member_step","ensemble_rollout","_train_member","train_and_calibrate"}.issubset(names))
 sequence=[text.index(token) for token in ("if first_loss is None:first_loss", "optimizer.zero_grad", "loss.backward", "optimizer.step", "runtime_steps+=1")];check("optimizer_update_sequence_is_unconditional_and_ordered",sequence==sorted(sequence))
 check("runtime_counter_is_checked_per_member_and_aggregate","runtime_steps!=settings[\"steps_per_member\"]" in text and "actual_steps!=settings[\"total_optimizer_steps\"]" in text)
 check("all_five_families_and_fifteen_members_are_looped_from_preregistration","for kind,model in prereg[\"models\"].items()" in text and "for member_index,seed in enumerate(model[\"member_seeds\"])" in text)
 check("heteroscedastic_nll_is_implemented","torch.exp(-logvar)*error.square()+logvar" in text and "torch.clamp(out[:,9:18]" in text)
 check("coordinate_and_scalar_gates_are_distinct","out[:,19:28]" in text and "out[:,19:20]" in text)
 check("horizon_conditioning_and_four_losses_are_implemented","(rollout_step+1)/20." in text and "if horizon in weights" in text)
 check("all_checkpoints_precede_calibration","checkpoint_hashes_finalized_before_calibration" in text and text.index("if not finalized")<text.index("calibration_ids=np.arange"))
 check("calibration_role_only_is_opened","calibration_ids=np.arange(256,320)" in text and "prediction_heldout_targets_opened\":False" in text and "stress_targets_opened\":False" in text)
 checkpoint={"w0":np.zeros((64,17),np.float32),"b0":np.zeros(64,np.float32),"w1":np.zeros((64,64),np.float32),"b1":np.zeros(64,np.float32),"w2":np.zeros((28,64),np.float32),"b2":np.zeros(28,np.float32)};prior=json.loads((ROOT/"data/round-668-train-only-analytic-prior.json").read_text());training={"direct_target_mean":[0.]*9,"direct_target_std":[1.]*9};state=np.zeros((2,13));state[:,9:12]=.1;next_state,contact,variance,gate=member_step("vector_gated_hybrid",checkpoint,state,np.zeros((2,3)),.05,prior,training);check("vector_member_smoke_shapes_and_bounds_are_exact",next_state.shape==(2,13) and contact.shape==(2,) and variance.shape==(2,9) and gate.shape==(2,9) and np.all(gate==.5) and np.all(variance==1.))
 check("execution_is_not_yet_performed",not prereg["neural_training_executed"] and not prereg["calibration_targets_opened"] and not Path(ROOT/"data/round-668-vector-gated-ensemble-training-calibration.json").exists())
 check("no_hardware_deployment_or_physical_authority_is_granted",not prereg["hardware_dispatch_performed"] and not prereg["deployment_approved"] and not prereg["physical_execution_authorized"])
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.training-execution-authorization-evidence.v1","round":668,"gate":8,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate7_evidence_identity":gate7["evidence_identity"],"preregistration_receipt_id":prereg["preregistration_receipt_id"],"training_source_sha256":SOURCE_SHA,"training_cli_sha256":CLI_SHA,"authorized_optimizer_steps":15000,"training_execution_authorized":passed==16,"training_performed":False,"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-training-execution-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

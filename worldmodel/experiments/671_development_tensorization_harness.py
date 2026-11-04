from __future__ import annotations
import copy,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multitask_development_tensorization import MultitaskDevelopmentTensorizationError,_descriptor_arrays,materialize
from src.panda_push_analytic_prior import analytic_predict
from src.variable_scene_reasoning_contract import canonical
GATE5=ROOT/"data/round-671-multitask-architecture-preregistration-evidence.json";POLICY=ROOT/"specs/round671_gate6_development_tensorization_policy.json";REP=ROOT/"specs/round671_gate3_native_shared_representation.json";PRIOR=ROOT/"data/round-665-panda-push-analytic-prior.json";BUNDLE=ROOT/"data/round671-development-tensors"
def main():
 gate5=json.loads(GATE5.read_text());policy=json.loads(POLICY.read_text());rep=json.loads(REP.read_text());prior=json.loads(PRIOR.read_text());manifest=json.loads((BUNDLE/"manifest.json").read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 def rejected(fn):
  try:fn()
  except (MultitaskDevelopmentTensorizationError,ValueError,KeyError,OSError):return True
  return False
 check("three_development_tasks_only",manifest["task_count"]==3 and {x["task_id"] for x in manifest["tasks"]}=={"aloha-transfer-cube","droid-instruction-conditioned","panda-contact-push"})
 check("all_36084_development_examples_are_bound",manifest["example_count"]==36084 and [x["example_count"] for x in manifest["tasks"]]==[13965,9831,12288])
 check("all_39_artifacts_match_hash_shape_dtype",manifest["artifact_count"]==39 and all((BUNDLE/name).is_file() and hashlib.sha256((BUNDLE/name).read_bytes()).hexdigest()==row["sha256"] and list(np.load(BUNDLE/name,mmap_mode="r").shape)==row["shape"] and str(np.load(BUNDLE/name,mmap_mode="r").dtype)==row["dtype"] for name,row in manifest["artifacts"].items()))
 check("valid_and_action_counts_are_exact",[(x["valid_input_count"],x["action_input_count"]) for x in manifest["tasks"]]==[(28,14),(14,7),(16,3)])
 check("target_types_are_exact",[(x["continuous_target_count"],x["discrete_target_count"]) for x in manifest["tasks"]]==[(14,0),(7,0),(9,1)])
 ac,_,_=_descriptor_arrays(rep,"aloha-transfer-cube","aloha-sim-native-motors");ic,_,_=_descriptor_arrays(rep,"aloha-insertion","aloha-sim-native-motors")
 check("global_descriptor_vocabulary_preserves_shared_semantics",np.array_equal(ac[:,:7],ic[:,:7]) and np.any(ac[:,7]!=ic[:,7]))
 check("task_and_body_codes_are_not_dropped",all(np.any(np.load(BUNDLE/f"{x['task_id'].replace('-','_')}-descriptor_codes.npy")[:,6:8]!=0) for x in manifest["tasks"]))
 p=np.load(ROOT/"data/round665-panda-push-typed/train_transitions.npz");target=np.load(BUNDLE/"panda_contact_push-target.npy");base,_=analytic_predict(p["state"][:3],p["action"][:3],np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"])
 check("panda_residual_and_contact_targets_are_exact",np.allclose(target[:3,:9],p["next_continuous_state"][:3,:9]-base[:3,:9],rtol=0,atol=2e-7) and np.array_equal(target[:,12],p["next_contact"].astype(np.float32)))
 check("panda_goal_and_padding_targets_have_zero_loss",np.array_equal(np.load(BUNDLE/"panda_contact_push-continuous_target_mask.npy"),np.array([True]*9+[False]*5)) and np.count_nonzero(target[:,9:12])==0)
 check("normalization_is_finite_and_development_only",manifest["normalization_fitted_from_development_train_only"] and all(np.isfinite(np.load(BUNDLE/name)).all() for name in manifest["artifacts"] if "mean.npy" in name or "scale.npy" in name))
 check("forbidden_roles_targets_and_training_are_absent",manifest["forbidden_roles_absent"] and manifest["source_roles"]==["development_train"] and not manifest["calibration_targets_opened"] and not manifest["protected_targets_opened"] and not manifest["training_executed"])
 check("no_physical_authority_occurs",not manifest["hardware_dispatch_performed"] and not manifest["deployment_approved"] and not manifest["physical_execution_authorized"])
 changed=copy.deepcopy(policy);changed["sources"][0]["input_sha256"]="0"*64
 with tempfile.TemporaryDirectory(dir=ROOT/"data") as td:check("source_byte_mutation_is_rejected",rejected(lambda:materialize(ROOT,gate5,changed,rep,prior,Path(td)/"out")))
 changed=copy.deepcopy(policy);changed["sources"][0]["task_id"]="aloha-insertion"
 with tempfile.TemporaryDirectory(dir=ROOT/"data") as td:check("protected_task_promotion_is_rejected",rejected(lambda:materialize(ROOT,gate5,changed,rep,prior,Path(td)/"out")))
 changed=copy.deepcopy(gate5);changed["checks_passed"]=0
 with tempfile.TemporaryDirectory(dir=ROOT/"data") as td:check("stale_gate5_is_rejected",rejected(lambda:materialize(ROOT,changed,policy,rep,prior,Path(td)/"out")))
 changed=copy.deepcopy(prior);changed["analytic_prior_receipt_id"]="0"*64
 with tempfile.TemporaryDirectory(dir=ROOT/"data") as td:check("analytic_prior_substitution_is_rejected",rejected(lambda:materialize(ROOT,gate5,policy,rep,changed,Path(td)/"out")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round671.development-tensorization-evidence.v1","round":671,"gate":6,"stage":"development_tensorization","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate5_evidence_identity":gate5["evidence_identity"],"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"implementation_sha256":hashlib.sha256((ROOT/"src/multitask_development_tensorization.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"build_round671_development_tensors.py").read_bytes()).hexdigest(),"development_tensor_bundle_receipt_id":manifest["development_tensor_bundle_receipt_id"],"example_count":36084,"artifact_count":39,"calibration_targets_opened":False,"protected_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-671-development-tensorization-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())

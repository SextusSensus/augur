"""Round 173 adversarial Gauntlet for trainable structured dynamics."""
import copy,hashlib,json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.runtime_abi import derive_decision,validate_request
from src.sealed_evaluation import canonical
from src.trainable_dynamics_plugin import infer,train,validate_checkpoint,validate_dataset
EX=ROOT/"examples"/"round173_trainable_dynamics_plugin";R172=ROOT/"examples"/"round172_runtime_abi"
def load(p):return json.loads(p.read_text(encoding="utf-8"))
def reject(fn):
    try:fn();return False
    except (ContractValidationError,ValueError,TypeError,KeyError,OSError):return True
def main():
    subprocess.run([sys.executable,str(ROOT/"experiments"/"materialize_round173_trainable_plugin_fixture.py")],check=True,capture_output=True)
    dataset=load(EX/"dataset.json");checkpoint=load(EX/"checkpoint.json");pr=load(R172/"physical_request.json");vr=load(R172/"virtual_request.json")
    ps=load(EX/"physical_response.json");pd=load(EX/"physical_decision"/"decision.json");vd=load(EX/"virtual_decision"/"decision.json");g=[]
    g.append(("structured_dataset_and_disjoint_roles",len(validate_dataset(dataset)["rows"])==240 and checkpoint["training"]["train_rows"]==200 and checkpoint["training"]["calibration_rows"]==40 and checkpoint["training"]["split_roles_disjoint"] is True))
    with tempfile.TemporaryDirectory() as td:
        replica=Path(td)/"checkpoint.json";train(EX/"dataset.json",replica);deterministic=replica.read_bytes()==(EX/"checkpoint.json").read_bytes()
    g.append(("deterministic_training_and_lineage",deterministic and checkpoint["dataset_sha256"]==hashlib.sha256((EX/"dataset.json").read_bytes()).hexdigest()))
    zero=next(x for x in ps["predictions"] if x["action_id"]=="idle");positive=next(x for x in ps["predictions"] if x["action_id"]=="push_positive_x");negative=next(x for x in ps["predictions"] if x["action_id"]=="push_negative_x")
    g.append(("learned_action_conditioning",positive["rollout"][0]["object_velocity_m_s"][0]>zero["rollout"][0]["object_velocity_m_s"][0]>negative["rollout"][0]["object_velocity_m_s"][0]))
    g.append(("frozen_abi_physical_virtual_parity",derive_decision(pr,ps)==pd and pd["selected_action_id"]==vd["selected_action_id"]=="push_positive_x" and ps["adapter"]["checkpoint_sha256"]==checkpoint["checkpoint_sha256"]))
    outside=copy.deepcopy(pr);outside["observation"]["object_velocity_m_s"]=[.9,0.0];outside["request_id"]="";from src.runtime_abi import _identity;outside["request_id"]=_identity(outside,"request_id");response=infer(outside,checkpoint)
    g.append(("out_of_support_abstains_at_decision",all(not x["support"] for x in response["predictions"]) and derive_decision(outside,response)["status"]=="abstained_no_admissible_action"))
    bad_cases=[]
    for kind in ("weight_nan","hash","run_hash","authority","feature"):
        bad=copy.deepcopy(checkpoint)
        if kind=="weight_nan":bad["weights"][0][0]=float("nan")
        elif kind=="hash":bad["checkpoint_sha256"]="0"*64
        elif kind=="run_hash":
            bad["training_run_sha256"]="0"*64;expected=dict(bad);expected.pop("checkpoint_sha256");bad["checkpoint_sha256"]=hashlib.sha256(canonical(expected)).hexdigest()
        elif kind=="authority":bad["authority"]["hardware_approved"]=True
        else:bad["feature_order"][0]="mystery"
        bad_cases.append(reject(lambda b=bad:validate_checkpoint(b)))
    g.append(("malformed_checkpoint_refusal",all(bad_cases)))
    tampered=copy.deepcopy(dataset);tampered["rows"][0]["next_object_velocity_m_s"][0]+=1
    with tempfile.TemporaryDirectory() as td:
        dp=Path(td)/"data.json";cp=Path(td)/"checkpoint.json";dp.write_bytes(canonical(tampered));trained=train(dp,cp)
    g.append(("source_change_changes_checkpoint",trained["checkpoint_sha256"]!=checkpoint["checkpoint_sha256"] and trained["dataset_sha256"]!=checkpoint["dataset_sha256"]))
    max_std=max(s["position_std_m"] for p in ps["predictions"] for s in p["rollout"])
    g.append(("calibrated_finite_recursive_rollout",len(ps["predictions"])==3 and all(len(x["rollout"])==9 for x in ps["predictions"]) and max_std<=pr["runtime_policy"]["maximum_position_std_m"]))
    auth=checkpoint["authority"];decision_auth=pd["authority"]
    g.append(("synthetic_scope_and_zero_command_authority",auth=={"synthetic_smoke_test_only":True,"simulation_eligible":False,"hardware_approved":False} and decision_auth["command_executed"] is False and decision_auth["hardware_approved"] is False))
    ev={"round":173,"title":"Trainable structured dynamics plugin","result":"PASS" if all(v for _,v in g) else "FAIL","gates":[{"name":n,"pass":v} for n,v in g],"summary":{"gates_passed":sum(v for _,v in g),"gates_total":len(g),"dataset_rows":240,"fit_rows":200,"calibration_rows":40,"parameters":sum(len(x) for x in checkpoint["weights"]),"calibration_velocity_rmse_m_s":checkpoint["calibration_rmse"][:2],"physical_selected_action":pd["selected_action_id"],"virtual_selected_action":vd["selected_action_id"],"fixture_training_calls":1,"harness_replication_training_calls":2,"command_executions":0,"project_complete":False},"claims":{"demonstrated":"Deterministic structured training, safe checkpoint export, learned action conditioning, ABI inference, support abstention, and physical/virtual interface parity.","not_demonstrated":"Physical validity, broad dynamics, nonlinear contacts, raw perception, simulation eligibility, hardware safety, or command execution."}}
    (ROOT/"data"/"round-173-trainable-dynamics-plugin.json").write_bytes(canonical(ev));print(json.dumps(ev,indent=2,sort_keys=True));return 0 if ev["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

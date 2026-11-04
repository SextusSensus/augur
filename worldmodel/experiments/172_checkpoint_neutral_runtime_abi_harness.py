"""Round 172 adversarial Gauntlet for the checkpoint-neutral runtime ABI."""
import copy,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.runtime_abi import _identity,derive_decision,inspect,validate_request
from src.sealed_evaluation import canonical
from runtime_reference_adapter import generate

EX=ROOT/"examples"/"round172_runtime_abi"
def load(path):return json.loads(path.read_text(encoding="utf-8"))
def rejected(fn):
    try:fn();return False
    except (ContractValidationError,ValueError,TypeError,KeyError,AttributeError):return True
def ident(r):r["response_id"]=_identity(r,"response_id");return r
def main():
    subprocess.run([sys.executable,str(ROOT/"experiments"/"materialize_round172_runtime_fixture.py")],check=True,capture_output=True)
    pr=load(EX/"physical_request.json");vr=load(EX/"virtual_request.json");ps=load(EX/"physical_response.json");vs=load(EX/"virtual_response.json")
    pd=load(EX/"physical_decision"/"decision.json");vd=load(EX/"virtual_decision"/"decision.json")
    gates=[]
    gates.append(("strict_request_and_checkpoint_neutrality",validate_request(pr)==pr and "framework" not in pr and "checkpoint" not in json.dumps(pr)))
    pnorm=copy.deepcopy(pr);vnorm=copy.deepcopy(vr)
    for x in (pnorm,vnorm):x["request_id"]="same";x["observation"]["observation_id"]="same";x["observation"]["environment_kind"]="same"
    gates.append(("shared_physical_virtual_semantics",pnorm==vnorm and pd["selected_action_id"]==vd["selected_action_id"]=="push_positive_x"))
    gates.append(("complete_bound_rollouts",all(len(x["rollout"])==9 for x in ps["predictions"]) and {x["action_id"] for x in ps["predictions"]}=={x["action_id"] for x in pr["candidate_actions"]}))
    gates.append(("deterministic_physics_ranking",derive_decision(pr,ps)==pd and pd["ranking"][0]["action_id"]=="push_positive_x"))
    unsupported=copy.deepcopy(ps)
    for x in unsupported["predictions"]:x["support"]=False
    ident(unsupported);g5=derive_decision(pr,unsupported)["status"]=="abstained_no_admissible_action"
    gates.append(("fail_closed_support_and_uncertainty",g5))
    abst=copy.deepcopy(ps);abst["status"]="abstain";abst["predictions"]=[];abst["abstention_reasons"]=["out_of_distribution"];ident(abst)
    gates.append(("adapter_abstention_propagates",derive_decision(pr,abst)["status"]=="abstained_adapter"))
    attacks=[]
    for mutate in ("missing","wrong_binding","nan","residual","contact","bad_hash","non_object"):
        bad=copy.deepcopy(ps)
        if mutate=="missing":bad["predictions"].pop()
        elif mutate=="wrong_binding":bad["request_id"]="wrong"
        elif mutate=="nan":bad["predictions"][0]["rollout"][0]["position_std_m"]=math.nan
        elif mutate=="residual":bad["predictions"][0]["rollout"][0]["object_position_m"][0]+=1
        elif mutate=="contact":bad["predictions"][0]["rollout"][0].update(contact_probability=0.1,normal_impulse_n_s=1)
        elif mutate=="bad_hash":bad["adapter"]["checkpoint_sha256"]="g"*64
        else:bad["predictions"][0]="not-an-object"
        ident(bad);attacks.append(rejected(lambda b=bad:derive_decision(pr,b)))
    gates.append(("malformed_responses_rejected",all(attacks)))
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/"package";import shutil;shutil.copytree(EX/"physical_decision",target)
        relocation=inspect(target)==inspect(EX/"physical_decision")
        stored=load(target/"decision.json");stored["authority"]["hardware_approved"]=True;stored["decision_id"]=_identity(stored,"decision_id");(target/"decision.json").write_bytes(canonical(stored))
        manifest=load(target/"artifact_manifest.json");import hashlib;manifest["files"]["decision.json"]=hashlib.sha256((target/"decision.json").read_bytes()).hexdigest();(target/"artifact_manifest.json").write_bytes(canonical(manifest))
        promoted=rejected(lambda:inspect(target))
    gates.append(("relocatable_integrity_and_promotion_refusal",relocation and promoted))
    runtime=(ROOT/"runtime.py").read_text();authority=pd["authority"]
    gates.append(("zero_training_zero_execution_authority",all(authority[k] is False for k in ("command_executed","training_started","simulation_eligible","hardware_approved")) and "add_parser(\"train\")" not in runtime and "add_parser(\"execute\")" not in runtime))
    evidence={"round":172,"title":"Checkpoint-neutral runtime ABI","result":"PASS" if all(x[1] for x in gates) else "FAIL","gates":[{"name":n,"pass":v} for n,v in gates],"summary":{"gates_passed":sum(v for _,v in gates),"gates_total":len(gates),"physical_selected_action":pd["selected_action_id"],"virtual_selected_action":vd["selected_action_id"],"training_calls":0,"commands_executed":0,"project_complete":False},"claims":{"demonstrated":"Framework-neutral file ABI, shared physical/virtual semantics, deterministic validation and fail-closed proposal generation.","not_demonstrated":"A trained model, perception, robot command execution, simulation authority, hardware safety, or physical-world validity."}}
    (ROOT/"data"/"round-172-checkpoint-neutral-runtime-abi.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())

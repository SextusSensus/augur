"""Deterministic ABI demonstrator; this is not a trained world model."""
import argparse,json,hashlib,sys
from pathlib import Path
from src.contracts import ContractValidationError
from src.runtime_abi import RESPONSE_SCHEMA,_identity,validate_request
from src.sealed_evaluation import canonical

def generate(request):
    request=validate_request(request)
    predictions=[]
    for action in request["candidate_actions"]:
        aid=action["action_id"]; velocity=[0.35*x for x in action["velocity_m_s"]]
        position=list(request["observation"]["object_position_m"]); rollout=[]
        interacting=any(abs(x)>1e-12 for x in velocity)
        for depth in range(1,10):
            position=[position[i]+0.2*velocity[i] for i in range(2)]
            rollout.append({"depth":depth,"object_position_m":position,"object_velocity_m_s":velocity,
                "contact_probability":0.9 if interacting else 0.1,
                "normal_impulse_n_s":0.08 if interacting else 0.0,"position_std_m":0.01+0.002*depth})
        predictions.append({"action_id":aid,"model_confidence":0.95,"support":True,
            "hard_constraint_violations":[],"rollout":rollout})
    marker=hashlib.sha256(b"round172-analytical-reference-no-training").hexdigest()
    response={"schema_version":RESPONSE_SCHEMA,"request_id":request["request_id"],"adapter":{
        "adapter_id":"round172-analytical-reference","adapter_version":"1.0.0",
        "framework":"analytical-reference","checkpoint_sha256":marker,"training_run_sha256":marker},
        "status":"predictions_ready","predictions":predictions,"abstention_reasons":[]}
    response["response_id"]=_identity(response,"response_id")
    return response

def main():
    p=argparse.ArgumentParser();p.add_argument("--request",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    try:
        if a.output.exists(): raise ContractValidationError("response output exists; overwrite disabled")
        response=generate(json.loads(a.request.read_text(encoding="utf-8")));a.output.write_bytes(canonical(response))
    except (OSError,ValueError,TypeError,KeyError,ContractValidationError) as exc:
        print(json.dumps({"ok":False,"error":str(exc)},sort_keys=True),file=sys.stderr);return 2
    print(json.dumps({"ok":True,"response_id":response["response_id"],"training_started":False},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())

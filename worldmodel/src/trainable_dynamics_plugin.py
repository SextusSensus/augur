"""Small, dependency-free learned dynamics plugin for the frozen runtime ABI."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Mapping
from .contracts import ContractValidationError
from .runtime_abi import RESPONSE_SCHEMA,_identity,validate_request
from .sealed_evaluation import canonical

DATA_SCHEMA="worldmodel-structured-transition-dataset/1.0"
CHECKPOINT_SCHEMA="worldmodel-linear-dynamics-checkpoint/1.0"
FEATURES=["bias","object_velocity_x_m_s","object_velocity_y_m_s","action_velocity_x_m_s","action_velocity_y_m_s","relative_x_m","relative_y_m"]
TARGETS=["next_object_velocity_x_m_s","next_object_velocity_y_m_s","contact_probability","normal_impulse_n_s"]

def _finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def _sha_bytes(data):return hashlib.sha256(data).hexdigest()
def _solve(a,b):
    n=len(b);m=[list(map(float,a[i]))+[float(b[i])] for i in range(n)]
    for col in range(n):
        pivot=max(range(col,n),key=lambda r:abs(m[r][col]))
        if abs(m[pivot][col])<1e-12:raise ContractValidationError("singular training system")
        m[col],m[pivot]=m[pivot],m[col];d=m[col][col];m[col]=[x/d for x in m[col]]
        for row in range(n):
            if row!=col:
                d=m[row][col];m[row]=[m[row][j]-d*m[col][j] for j in range(n+1)]
    return [m[i][-1] for i in range(n)]
def _feature(row):
    return [1.0,row["object_velocity_m_s"][0],row["object_velocity_m_s"][1],row["action_velocity_m_s"][0],row["action_velocity_m_s"][1],row["object_position_m"][0]-row["robot_position_m"][0],row["object_position_m"][1]-row["robot_position_m"][1]]
def _target(row):return [*row["next_object_velocity_m_s"],1.0 if row["contact_occurred"] else 0.0,row["normal_impulse_n_s"]]
def validate_dataset(data):
    if not isinstance(data,Mapping) or set(data)!={"schema_version","units","rows"} or data["schema_version"]!=DATA_SCHEMA or data["units"]!={"position":"m","velocity":"m/s","impulse":"N*s","time":"s"}:raise ContractValidationError("dataset contract differs")
    rows=data["rows"]
    if not isinstance(rows,list) or len(rows)<20:raise ContractValidationError("dataset needs at least 20 rows")
    ids=set();splits=set()
    for r in rows:
        fields={"row_id","split","environment_kind","robot_position_m","object_position_m","object_velocity_m_s","action_velocity_m_s","next_object_velocity_m_s","contact_occurred","normal_impulse_n_s"}
        if not isinstance(r,Mapping) or set(r)!=fields or r["row_id"] in ids or r["split"] not in ("train","calibration") or r["environment_kind"] not in ("physical","virtual"):raise ContractValidationError("dataset row contract differs")
        vectors=(r["robot_position_m"],r["object_position_m"],r["object_velocity_m_s"],r["action_velocity_m_s"],r["next_object_velocity_m_s"])
        if not isinstance(r["row_id"],str) or not all(isinstance(v,list) and len(v)==2 and all(_finite(x) for x in v) for v in vectors) or not isinstance(r["contact_occurred"],bool) or not _finite(r["normal_impulse_n_s"]) or r["normal_impulse_n_s"]<0:raise ContractValidationError("dataset row values are invalid")
        ids.add(r["row_id"]);splits.add(r["split"])
    if splits!={"train","calibration"}:raise ContractValidationError("train/calibration splits required")
    return json.loads(json.dumps(data))
def _predict(weights,x):return [sum(w*v for w,v in zip(head,x)) for head in weights]
def train(dataset_path:Path,output:Path,ridge=1e-6):
    if output.exists():raise ContractValidationError("checkpoint output exists; overwrite disabled")
    raw=dataset_path.read_bytes();data=validate_dataset(json.loads(raw));train_rows=[r for r in data["rows"] if r["split"]=="train"];cal=[r for r in data["rows"] if r["split"]=="calibration"]
    if {r["row_id"] for r in train_rows}&{r["row_id"] for r in cal}:raise ContractValidationError("split leakage")
    xs=[_feature(r) for r in train_rows];ys=[_target(r) for r in train_rows];n=len(FEATURES)
    gram=[[sum(x[i]*x[j] for x in xs)+(ridge if i==j else 0.0) for j in range(n)] for i in range(n)]
    weights=[_solve(gram,[sum(x[i]*y[t] for x,y in zip(xs,ys)) for i in range(n)]) for t in range(len(TARGETS))]
    errors=[[_predict(weights,_feature(r))[i]-_target(r)[i] for i in range(4)] for r in cal]
    rmse=[math.sqrt(sum(e[i]**2 for e in errors)/len(errors)) for i in range(4)]
    feature_values=list(zip(*[_feature(r) for r in train_rows]));envelope={FEATURES[i]:[min(v),max(v)] for i,v in enumerate(feature_values) if i>0}
    scientific={"schema_version":CHECKPOINT_SCHEMA,"model_family":"ridge-linear-state-action-transition","feature_order":FEATURES,"target_order":TARGETS,"weights":weights,"calibration_rmse":rmse,"support_envelope":envelope,"dataset_sha256":_sha_bytes(raw),"training":{"ridge":ridge,"train_rows":len(train_rows),"calibration_rows":len(cal),"split_roles_disjoint":True,"optimizer":"closed-form-normal-equations"},"authority":{"synthetic_smoke_test_only":True,"simulation_eligible":False,"hardware_approved":False}}
    scientific["training_run_sha256"]=_sha_bytes(canonical(scientific));scientific["checkpoint_sha256"]=_sha_bytes(canonical(scientific));output.write_bytes(canonical(scientific));return scientific
def validate_checkpoint(c):
    required={"schema_version","model_family","feature_order","target_order","weights","calibration_rmse","support_envelope","dataset_sha256","training","authority","training_run_sha256","checkpoint_sha256"}
    if not isinstance(c,Mapping) or set(c)!=required or c["schema_version"]!=CHECKPOINT_SCHEMA or c["feature_order"]!=FEATURES or c["target_order"]!=TARGETS:raise ContractValidationError("checkpoint contract differs")
    if not isinstance(c["weights"],list) or len(c["weights"])!=4 or any(not isinstance(h,list) or len(h)!=len(FEATURES) or not all(_finite(x) for x in h) for h in c["weights"]):raise ContractValidationError("checkpoint weights invalid")
    if not isinstance(c["calibration_rmse"],list) or len(c["calibration_rmse"])!=4 or not all(_finite(x) and x>=0 for x in c["calibration_rmse"]):raise ContractValidationError("checkpoint calibration invalid")
    if any(not isinstance(c[k],str) or len(c[k])!=64 or any(x not in "0123456789abcdef" for x in c[k]) for k in ("dataset_sha256","training_run_sha256","checkpoint_sha256")):raise ContractValidationError("checkpoint hashes invalid")
    expected=dict(c);stored=expected.pop("checkpoint_sha256")
    if stored!=_sha_bytes(canonical(expected)):raise ContractValidationError("checkpoint integrity failure")
    run_payload=dict(c);run_stored=run_payload.pop("training_run_sha256");run_payload.pop("checkpoint_sha256")
    if run_stored!=_sha_bytes(canonical(run_payload)):raise ContractValidationError("training run identity failure")
    if c["authority"]!={"synthetic_smoke_test_only":True,"simulation_eligible":False,"hardware_approved":False}:raise ContractValidationError("checkpoint authority differs")
    return json.loads(json.dumps(c))
def infer(request,checkpoint):
    request=validate_request(request);c=validate_checkpoint(checkpoint);predictions=[]
    for action in request["candidate_actions"]:
        state={"robot_position_m":request["observation"]["robot_position_m"],"object_position_m":list(request["observation"]["object_position_m"]),"object_velocity_m_s":list(request["observation"]["object_velocity_m_s"]),"action_velocity_m_s":action["velocity_m_s"]}
        x=_feature(state);support=all(c["support_envelope"][FEATURES[i]][0]-1e-12<=x[i]<=c["support_envelope"][FEATURES[i]][1]+1e-12 for i in range(1,len(FEATURES)))
        rollout=[]
        for depth in range(1,10):
            y=_predict(c["weights"],_feature(state));velocity=y[:2];state["object_position_m"]=[state["object_position_m"][i]+.2*velocity[i] for i in range(2)];state["object_velocity_m_s"]=velocity
            probability=min(1.0,max(0.0,y[2]));impulse=max(0.0,y[3]) if probability>=.5 else 0.0;std=min(.2,max(.001,c["calibration_rmse"][0],c["calibration_rmse"][1])*(depth**.5)+.001)
            rollout.append({"depth":depth,"object_position_m":list(state["object_position_m"]),"object_velocity_m_s":velocity,"contact_probability":probability,"normal_impulse_n_s":impulse,"position_std_m":std})
        predictions.append({"action_id":action["action_id"],"model_confidence":max(0.0,1.0-max(c["calibration_rmse"][:2])),"support":support,"hard_constraint_violations":[],"rollout":rollout})
    response={"schema_version":RESPONSE_SCHEMA,"request_id":request["request_id"],"adapter":{"adapter_id":"structured-linear-dynamics","adapter_version":"1.0.0","framework":"safe-json-stdlib","checkpoint_sha256":c["checkpoint_sha256"],"training_run_sha256":c["training_run_sha256"]},"status":"predictions_ready","predictions":predictions,"abstention_reasons":[]};response["response_id"]=_identity(response,"response_id");return response
__all__=["CHECKPOINT_SCHEMA","DATA_SCHEMA","infer","train","validate_checkpoint","validate_dataset"]

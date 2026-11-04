from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from src.round680_decision_head import canonical_id,sha256,task_utility_normalization,tensor_tree_hash
from src.round683_repair_training import train_member

def main()->None:
    root=Path(__file__).resolve().parent; fd=root/"data/round683-aggregated-decision-features"; out=root/"build-round683-repaired-head-training"; out.mkdir(parents=True,exist_ok=True)
    m=json.loads((fd/"manifest.json").read_text(encoding="utf-8")); v=json.loads((fd/"verification.json").read_text(encoding="utf-8")); tp=fd/"features.npz"
    if v.get("status")!="passed" or m.get("tensor_sha256")!=sha256(tp): raise SystemExit("verified feature prerequisite differs")
    with np.load(tp,allow_pickle=False) as s: features=s["normalized_features"].copy(); utilities=s["utility_target"].copy(); tasks=s["task_index"].copy(); roles=s["role"].copy()
    train=roles=="train"; means,scales=task_utility_normalization(utilities,tasks,train); device=torch.device("cuda" if torch.cuda.is_available() else "cpu")
    xf=torch.from_numpy(features[train]).to(device); yu=torch.from_numpy(utilities[train]).to(device); tt=torch.from_numpy(tasks[train]).long().to(device); mt=torch.from_numpy(means).to(device); st=torch.from_numpy(scales).to(device)
    runs=[]
    for seed in (68301,68302,68303):
        model,trace,resource=train_member(xf,yu,tt,mt,st,seed,3000,device)
        checkpoint={"schema":"worldmodel.round683.repaired-shared-head-checkpoint.v1","round":683,"seed":seed,"optimizer_steps":3000,"feature_manifest_id":m["manifest_id"],"feature_tensor_sha256":m["tensor_sha256"],"utility_mean":torch.from_numpy(means),"utility_scale":torch.from_numpy(scales),"model_state_dict":model.state_dict(),"calibration_access_count":0,"development_test_access_count":0,"round682_data_access_count":0,"round684_access_count":0}
        cp=out/f"member-{seed}-terminal.pt"; torch.save(checkpoint,cp); tr=out/f"member-{seed}-trace.json"; tr.write_text(json.dumps(trace,indent=2)+"\n",encoding="utf-8")
        runs.append({**resource,"checkpoint_path":str(cp.relative_to(root)).replace("\\","/"),"checkpoint_sha256":sha256(cp),"parameter_hash":tensor_tree_hash(model.state_dict()),"trace_path":str(tr.relative_to(root)).replace("\\","/"),"trace_sha256":sha256(tr),"terminal_metrics":trace[-1]})
    result={"schema":"worldmodel.round683.repaired-head-training-result.v1","round":683,"status":"fixed_terminal_training_complete_development_roles_unopened","feature_manifest_id":m["manifest_id"],"feature_verification_evidence_id":v["evidence_id"],"training_objective_sha256":sha256(root/"specs/round683_training_objective_freeze.json"),"utility_mean_by_task":means.astype(float).tolist(),"utility_scale_by_task":scales.astype(float).tolist(),"member_count":3,"total_optimizer_steps":9000,"runs":runs,"calibration_access_count":0,"development_test_access_count":0,"round682_data_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0}; result["result_id"]=canonical_id(result)
    (out/"training-result.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8"); print(json.dumps({"status":result["status"],"runs":runs,"result_id":result["result_id"]},indent=2))
if __name__=="__main__": main()
